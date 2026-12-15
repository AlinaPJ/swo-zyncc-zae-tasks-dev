# %%
"""Remove false positive EBS detections.

This script identifies databases where EBS users/components were created
but the database doesn't actually run E-Business Suite (no GREPEBS data
in oraproducts.csv).

The issue: Transformations process each raw data line individually (per EBS user),
so checking oraproducts per line causes severe performance degradation.

Solution: Let transformations create potential false positives, then this script:
1. Groups by database instance (not per user)
2. Checks once per database if GREPEBS exists in oraproducts.csv
3. If no GREPEBS found, deletes the EBS software components with Uses relations

Logic from has_grepebs_in_oraproducts:
- If oraproducts.csv doesn't exist → Cannot validate, keep EBS (allow)
- If oraproducts.csv exists WITH DbaObjects → GREPEBS exists, keep EBS (valid)
- If oraproducts.csv exists WITHOUT DbaObjects → No GREPEBS, delete EBS (false positive)
"""

# %%
import logging

from pathlib import Path

from zae_data_models import files, infrastructure

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db

from shared import consolidated_paths as paths
from shared import raw_paths

logger = logging.getLogger('zae')


# %%
def has_grepebs_in_evidence_set(evidence_set_id):
    """Check if GREPEBS data exists in oraproducts.csv for a given evidence set.

    Args:
        evidence_set_id: The evidence set ID to check

    Returns:
        bool or None:
            - True: GREPEBS data exists (valid EBS)
            - False: oraproducts exists but no GREPEBS (false positive)
            - None: oraproducts doesn't exist (cannot validate, keep as-is)
    """
    # Find oraproducts file in this evidence set
    path_to_oraproducts = raw_paths.EvidenceSet.to_evidence_files

    # Get evidence set by ID
    evidence_sets = db.filter(files.EvidenceSet, _id=evidence_set_id)
    if not evidence_sets:
        logger.warning(f'Evidence set {evidence_set_id} not found')
        return None

    evidence_set = evidence_sets[0]
    oraproducts_files = db.get_related(
        evidence_set,
        path_to_oraproducts,
        identified_type='oraproducts',
    )

    # If oraproducts doesn't exist, we cannot validate - keep EBS
    if not oraproducts_files:
        return None

    # Check for ORA-01652 error in the raw file
    try:
        file_content = Path(oraproducts_files[0].path).read_text(errors='replace')
        if 'ORA-01652' in file_content:
            logger.info(f'Evidence set {evidence_set_id}: ORA-01652 found - EBS present but temp segment error')
            return True  # Temp segment error = EBS is being used
    except Exception as e:
        logger.warning(f'Could not read oraproducts file: {e}')

    # Check if DbaObjects exist from this oraproducts file (GREPEBS section)
    path_from_oraproducts_to_dba_objects = raw_paths.EvidenceFile.to_dba_objects

    try:
        db.get_one_related(
            oraproducts_files[0],
            path_from_oraproducts_to_dba_objects,
        )
        return True  # GREPEBS data exists
    except MultipleObjectsReturned:
        return True  # Multiple DbaObjects found, GREPEBS definitely exists
    except ObjectDoesNotExist:
        return False  # No DbaObjects = no GREPEBS = false positive


# %%
def get_ebs_software_components_by_evidence_set():
    """Get all EBS software components grouped by evidence set.

    Returns:
        dict: {evidence_set_id: [infrastructure_component_ids]}
    """
    # EBS components are created from dba_users.csv with Uses -> Database relation
    # Get consolidated components, then get their infrastructure.SoftwareComponent objects
    path_to_raw_data = paths.TO_RAW_DATA
    path_to_infrastructure_software_components = paths.ConsolidatedSoftwareComponent.to_unconsolidated

    consolidated_ebs_software_components = db.filter(
        infrastructure.ConsolidatedSoftwareComponent,
        name='e-business suite',
    )

    logger.info(f'Found {len(consolidated_ebs_software_components)} consolidated EBS components')

    # Group infrastructure components by evidence set
    # IMPORTANT: Each infrastructure component should only be checked against its OWN evidence set
    components_by_evidence_set = {}
    for consolidated_ebs_software_component in consolidated_ebs_software_components:
        # Get infrastructure components from this consolidated component
        infrastructure_software_components = db.get_related(
            consolidated_ebs_software_component,
            path_to_infrastructure_software_components,
        )

        # For each infrastructure component, get its evidence set directly from its raw data source
        for infrastructure_software_component in infrastructure_software_components:
            # Each infrastructure component was created from raw data, get that evidence set
            infrastructure_raw_software_components = db.get_related_iter(
                infrastructure_software_component,
                path_to_raw_data,
            )

            for infrastructure_raw_software_component in infrastructure_raw_software_components:
                if hasattr(infrastructure_raw_software_component, '_evidence_set_id'):
                    evidence_set_id = infrastructure_raw_software_component._evidence_set_id
                    if evidence_set_id not in components_by_evidence_set:
                        components_by_evidence_set[evidence_set_id] = []
                    # Only add this component to ITS evidence set
                    if infrastructure_software_component._id not in components_by_evidence_set[evidence_set_id]:
                        components_by_evidence_set[evidence_set_id].append(infrastructure_software_component._id)
                    break  # Only use the first raw data's evidence set

    return components_by_evidence_set


# %%
def delete_false_positive_ebs_components(dry_run=True):
    """Delete EBS software components that are false positives.

    Args:
        dry_run: If True, only report what would be deleted without actually deleting
    """
    components_by_evidence_set = get_ebs_software_components_by_evidence_set()

    total_components = sum(len(components) for components in components_by_evidence_set.values())
    logger.info(f'Found {len(components_by_evidence_set)} evidence sets with {total_components} EBS components')

    false_positives = []
    valid_ebs = []
    cannot_validate = []

    for evidence_set_id, component_ids in components_by_evidence_set.items():
        has_grepebs = has_grepebs_in_evidence_set(evidence_set_id)

        if has_grepebs is True:
            valid_ebs.extend(component_ids)
            logger.debug(f'Evidence set {evidence_set_id}: Valid EBS (GREPEBS found)')
        elif has_grepebs is False:
            false_positives.extend(component_ids)
            logger.info(f'Evidence set {evidence_set_id}: FALSE POSITIVE (oraproducts exists, no GREPEBS)')
        else:  # None
            cannot_validate.extend(component_ids)
            logger.debug(f'Evidence set {evidence_set_id}: Cannot validate (no oraproducts)')

    # Summary
    logger.warning('=' * 80)
    logger.warning('SUMMARY:')
    logger.warning(f'  Valid EBS (has GREPEBS): {len(valid_ebs)} components')
    logger.warning(f'  Cannot validate (no oraproducts): {len(cannot_validate)} components')
    logger.warning(f'  FALSE POSITIVES (no GREPEBS): {len(false_positives)} components')
    logger.warning('=' * 80)

    if false_positives:
        if dry_run:
            logger.warning('DRY RUN: Would delete the following false positive EBS components:')

            # Path to get raw data with evidence set information
            path_to_raw_data = paths.TO_RAW_DATA

            for component_id in false_positives:
                # Get the component
                components = db.filter(infrastructure.SoftwareComponent, _id=component_id)
                if not components:
                    logger.warning(f'  - {component_id} (component not found)')
                    continue

                component = components[0]

                # Get evidence set ID from the raw data that created this component
                evidence_set_id = None
                raw_data_list = db.get_related(component, path_to_raw_data)
                for raw_data in raw_data_list:
                    if hasattr(raw_data, '_evidence_set_id') and raw_data._evidence_set_id:
                        evidence_set_id = raw_data._evidence_set_id
                        break

                if evidence_set_id:
                    # Get the actual evidence set object to read its name
                    evidence_sets = db.filter(files.EvidenceSet, _id=evidence_set_id)
                    if evidence_sets and hasattr(evidence_sets[0], 'name'):
                        evidence_set_name = evidence_sets[0].name
                        # Parse hostname and database instance from evidence set name
                        # Format: hostname.domain.etc_dbinstance~container
                        # Example: vchgmrzdb1p.na.int.grp_apsnewc1~CDB_ROOT
                        if '_' in evidence_set_name:
                            parts = evidence_set_name.split('_', 1)  # Split on first underscore
                            hostname = parts[0].split('.')[0]  # Get just hostname without domain
                            db_instance = parts[1] if len(parts) > 1 else 'unknown'
                            logger.warning(f'  - {hostname}_{db_instance} (component: {component_id})')
                        else:
                            logger.warning(f'  - {evidence_set_name} (component: {component_id})')
                    else:
                        logger.warning(
                            f'  - unknown_host_unknown_db (component: {component_id}, evidence_set: {evidence_set_id})',
                        )
                else:
                    logger.warning(f'  - unknown_evidence_set (component: {component_id})')
        else:
            logger.warning(f'DELETING {len(false_positives)} false positive EBS components...')
            # Delete the software components
            # This will cascade and remove their relations automatically
            db.bulk_delete(false_positives)
            logger.warning('Deletion complete! Please run from Clear in Consolidations to update reports.')

    return {
        'valid_ebs': valid_ebs,
        'cannot_validate': cannot_validate,
        'false_positives': false_positives,
    }


# %%
if __name__ == '__main__':
    # Set to False to actually delete the false positives
    DRY_RUN = True

    logger.warning('Starting false positive EBS cleanup...')
    logger.warning(f'Mode: {"DRY RUN (no changes)" if DRY_RUN else "LIVE (will delete)"}')

    result = delete_false_positive_ebs_components(dry_run=DRY_RUN)

    logger.warning('Cleanup complete!')
