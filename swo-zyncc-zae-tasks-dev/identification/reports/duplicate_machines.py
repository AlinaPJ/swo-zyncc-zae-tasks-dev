# %%
from itertools import groupby
from operator import attrgetter
from typing import Any

from zae_data_models import (
    infrastructure,
)
from zae_data_models.base_models import RawDataRecord
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import IgnoredMode, db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from discovery.catalog import EVIDENCE_SETS_CATALOG
from identification.utils import create_machine_type_map
from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_duplicate_machines.xlsx', 'duplicate_machines_report_data']

# %%

# TODO: find a way to use enums or something here, rather than strings, which can be prone to typos.

# Define trusted evidence types as (evidence_set_type, evidence_file_type) pairs.
# The wildcard '*' can be used to indicate any evidence_file_type is valid for the given evidence_set_type.
# These pairs are used to determine if a raw data record should be ignored based on its associated evidence set(s) and evidence file(s).
# Ensure that all pairs are valid according to the EVIDENCE_SETS_CATALOG in discovery/catalog.py.
TRUSTED_EVIDENCE_TYPES: tuple[tuple[str, str], ...] = (
    ('review_lite', '*'),
    ('oracle_lms', '*'),
    ('middleware', '*'),
    ('provided', '*'),
)


def valid_evidence_set_evidence_file_pair(evidence_set_type: str, evidence_file_type: str) -> bool:
    """Check if the evidence_file_type is valid for the given evidence_set_type."""
    evidence_set: dict[str, Any] = EVIDENCE_SETS_CATALOG.get(evidence_set_type, {})
    if not evidence_set:
        return False

    if evidence_file_type == '*':
        return True

    evidence_file_types = evidence_set.get('evidence_files', {}).keys()

    return evidence_file_type in evidence_file_types


def is_raw_data_record_from_trusted_evidence_type(raw_data_record: type[RawDataRecord]) -> bool:
    """This function exists to be called from taskrunner/handlers/reports.py to determine if a raw data model should be skipped from being ignored."""
    for trusted_evidence_type in TRUSTED_EVIDENCE_TYPES:
        combinations = set()
        for evidence_file in raw_data_record._related.get(paths.RawDataRecord.to_evidence_files, []):
            combinations.add(
                (
                    evidence_file.identified_evidence_set_type,
                    evidence_file.identified_type,
                ),
            )
            # Add the wildcard entry for each evidence set type
            combinations.add((evidence_file.identified_evidence_set_type, '*'))

        if len(combinations) == 0:
            raise ValueError(
                f'RawDataRecord {raw_data_record._id} has no evidence files. '
                'Did you forget to `select_related` before calling this function?',
            )

        if trusted_evidence_type in combinations:
            return True

    return False


# %%
path_to_software_component = paths.ConsolidatedAbstractMachine.to_software_component
path_to_virtual_configuration = paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual
path_to_cloud_service_provider = paths.ConsolidatedAbstractMachine.to_fnms_cloud_service_provider
path_to_inventory_device = paths.ConsolidatedAbstractMachine.to_fnms_inventory_device
path_to_virtual_devices_and_clusters = paths.ConsolidatedAbstractMachine.to_fnms_virtual_devices_and_clusters
path_to_vgs_computer_system = paths.ConsolidatedAbstractMachine.to_sccm_vgs_computer_system
path_to_vr_system = paths.ConsolidatedAbstractMachine.to_sccm_vr_system
path_to_all_computers = paths.ConsolidatedAbstractMachine.to_snow_all_computers
path_to_all_virtual_servers = paths.ConsolidatedAbstractMachine.to_snow_all_virtual_servers
path_to_physical_and_virtual_servers_per_datacenter = (
    paths.ConsolidatedAbstractMachine.to_snow_physical_and_virtual_servers_per_datacenter
)
path_to_mgmt_fu_statistics = paths.ConsolidatedAbstractMachine.to_oracle_mgmt_fu_statistics
path_to_dba_feature_usage_statistics = paths.ConsolidatedAbstractMachine.to_oracle_dba_feature_usage_statistics
path_to_dual = paths.ConsolidatedAbstractMachine.to_oracle_dual
path_to_unix_date = paths.ConsolidatedAbstractMachine.to_unix_date
path_to_evidence_files = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA
path_to_processed_metadata = paths.ConsolidatedAbstractMachine.to_processed_metadata


def group_model_values(models, field):
    """Concatenate all values from a specific field from a model into a single string, separated by a semicolon.

    Args:
        models (list): list of models.
        field (str): the name of the relevant field.

    Returns:
        str: The concatenated string with all values for the field.

    """
    return '; '.join(str(getattr(model, field, None)) for model in models)


def get_machine_columns(machine):
    machine_type = create_machine_type_map()

    columns = ReportField('Machine Type Mapping', value=machine_type[machine])

    return columns


def get_virtual_config_columns(machine):
    virtual_configurations = machine._related[path_to_virtual_configuration]

    columns = ReportGroup(
        'ConsolidatedVirtualConfiguration',
        ReportField(
            'datacenter_name',
            value=group_model_values(virtual_configurations, 'datacenter_name'),
        ),
        ReportField(
            'cluster_name',
            value=group_model_values(virtual_configurations, 'cluster_name'),
        ),
        ReportField(
            'standalone_host',
            value=group_model_values(virtual_configurations, 'standalone_host'),
        ),
    )

    return columns


def get_fnms_columns(machine):
    cloud_service_providers = machine._related[path_to_cloud_service_provider]
    inventory_devices = machine._related[path_to_inventory_device]
    virtual_devices_and_clusters = machine._related[path_to_virtual_devices_and_clusters]

    columns = ReportGroup(
        'FNMS',
        ReportGroup(
            'CloudServiceProvider',
            ReportField(
                'inventory_date',
                value=group_model_values(cloud_service_providers, 'inventory_date'),
            ),
        ),
        ReportGroup(
            'InventoryDevice',
            ReportField('status', value=group_model_values(inventory_devices, 'status')),
            ReportField(
                'last_inventory_date',
                value=group_model_values(inventory_devices, 'last_inventory_date'),
            ),
        ),
        ReportGroup(
            'VirtualDevicesAndClusters',
            ReportField(
                'last_inventory_date',
                value=group_model_values(virtual_devices_and_clusters, 'last_inventory_date'),
            ),
        ),
    )

    return columns


def get_sccm_columns(machine):
    vgs_computer_systems = machine._related[path_to_vgs_computer_system]
    vr_systems = machine._related[path_to_vr_system]

    columns = ReportGroup(
        'SCCM',
        ReportGroup(
            'VGsComputerSystem',
            ReportField('status', value=group_model_values(vgs_computer_systems, 'status')),
            ReportField('time_stamp', value=group_model_values(vgs_computer_systems, 'time_stamp')),
        ),
        ReportGroup(
            'VRSystem',
            ReportField('obsolete', value=group_model_values(vr_systems, 'obsolete')),
            ReportField('decommissioned', value=group_model_values(vr_systems, 'decommissioned')),
        ),
    )

    return columns


def get_snow_columns(machine):
    all_computers = machine._related[path_to_all_computers]
    all_virtual_servers = machine._related[path_to_all_virtual_servers]
    physical_and_virtual_servers_per_datacenter = machine._related[path_to_physical_and_virtual_servers_per_datacenter]

    columns = ReportGroup(
        'Snow',
        ReportGroup(
            'AllComputers',
            ReportField('status', value=group_model_values(all_computers, 'status')),
            ReportField('last_scanned', value=group_model_values(all_computers, 'last_scanned')),
        ),
        ReportGroup(
            'AllVirtualServers',
            ReportField('status', value=group_model_values(all_virtual_servers, 'status')),
            ReportField('last_scanned', value=group_model_values(all_virtual_servers, 'last_scanned')),
        ),
        ReportGroup(
            'PhysicalAndVirtualServersPerDatacenter',
            ReportField('status', value=group_model_values(physical_and_virtual_servers_per_datacenter, 'status')),
            ReportField(
                'last_scanned',
                value=group_model_values(physical_and_virtual_servers_per_datacenter, 'last_scanned'),
            ),
        ),
    )

    return columns


def get_oracle_columns(machine):
    mgmt_fu_statistics = machine._related[path_to_mgmt_fu_statistics]
    dba_feature_usage_statistics = machine._related[path_to_dba_feature_usage_statistics]
    dual = machine._related[path_to_dual]
    processed_metadata = machine._related[path_to_processed_metadata]

    columns = ReportGroup(
        'Oracle DB',
        ReportGroup(
            'MgmtFuStatistics',
            ReportField('last_sample_date', value=group_model_values(mgmt_fu_statistics, 'last_sample_date')),
        ),
        ReportGroup(
            'DbaFeatureUsageStatistics',
            ReportField('last_sample_date', value=group_model_values(dba_feature_usage_statistics, 'last_sample_date')),
        ),
        ReportGroup(
            'Dual',
            ReportField('sysdate', value=group_model_values(dual, 'sysdate')),
        ),
        ReportGroup(
            'ProcessedMetadata',
            ReportField('date', value=group_model_values(processed_metadata, 'date')),
        ),
    )

    return columns


def get_cpu_queries_columns(machine):
    unix_date = machine._related[path_to_unix_date]

    columns = ReportGroup(
        'CPU Queries',
        ReportGroup(
            'unix.Date',
            ReportField('date', value=group_model_values(unix_date, 'date')),
        ),
    )

    return columns


def get_evidence_file_columns(evidence_files):
    columns = ReportGroup(
        'Evidence Files',
        ReportField(
            'identified_type',
            value=group_model_values(evidence_files, 'identified_type'),
        ),
        ReportField(
            'identified_evidence_set_type',
            value=group_model_values(evidence_files, 'identified_evidence_set_type'),
        ),
        ReportField('path', value=group_model_values(evidence_files, 'path')),
        ReportField('name', value=group_model_values(evidence_files, 'name')),
    )

    return columns


def get_software_counts(machines) -> dict[str, int]:
    """Get Oracle, Microsoft, and SAP software counts for a list of abstract machines.

    Args:
        machines (list): list of consolidated abstract machines.

    Returns:
        Dictionary of software publishers (oracle, microsoft, sap) as keys and the count of their occurrences as values.
    """
    software_counts = {'oracle': 0, 'microsoft': 0, 'sap': 0}

    for machine in machines:
        software_components = machine._related[path_to_software_component]

        for component in software_components:
            if component.publisher in software_counts:
                software_counts[component.publisher] += 1

    return software_counts


def get_duplicate_machine_groups(
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
) -> dict[str, set[infrastructure.ConsolidatedAbstractMachine]]:
    """Get potential duplicate machines, i.e. abstract machines with the same name.

    Find duplicates machines by grouping on their name, each group of duplicates (at least two machines)
    needs to have at least one machines with a non-OS/other SoftwareComponent from Microsoft or SAP, or
    an non-OS/other/application SoftwareComponent from Oracle.

    Args:
        ignored_mode: Mode determining how to deal with ignored models in the database queries.

    Returns:
        Dictionary of machines with the machine name as the key and set of
        ConsolidatedAbstractMachine sharing said name as value.

    """
    machine_names = {
        machine.name
        for machine in db.filter_iter(
            infrastructure.ConsolidatedAbstractMachine,
            **{
                path_to_software_component: {
                    'type__notin': (
                        SoftwareComponentType.OPERATING_SYSTEM,
                        SoftwareComponentType.OTHER,
                    ),
                    'publisher__in': ('microsoft', 'sap'),
                },
            },
            name__ne=None,
            ignored_mode=ignored_mode,
        )
    }

    # Filter out machines with Oracle software with type application as those are
    # associated with individuals rather than hardware.
    machine_names.update(
        {
            machine.name
            for machine in db.filter_iter(
                infrastructure.ConsolidatedAbstractMachine,
                **{
                    path_to_software_component: {
                        'type__notin': (
                            SoftwareComponentType.OPERATING_SYSTEM,
                            SoftwareComponentType.APPLICATION,
                            SoftwareComponentType.OTHER,
                        ),
                        'publisher': 'oracle',
                    },
                },
                name__ne=None,
                ignored_mode=ignored_mode,
            )
        },
    )

    machines = db.filter_iter(
        infrastructure.ConsolidatedAbstractMachine,
        name__in=machine_names,
        ignored_mode=ignored_mode,
    )

    grouped_machines = {
        name: set(machine_group)
        for name, machine_group in groupby(sorted(machines, key=attrgetter('name')), key=attrgetter('name'))
    }
    grouped_duplicate_machines = {
        name: machine_group for name, machine_group in grouped_machines.items() if len(machine_group) > 1
    }

    return grouped_duplicate_machines


def get_potential_duplicates_overview(ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED):
    lines = []

    related_models = [
        path_to_software_component,
        path_to_virtual_configuration,
        path_to_cloud_service_provider,
        path_to_inventory_device,
        path_to_virtual_devices_and_clusters,
        path_to_vgs_computer_system,
        path_to_vr_system,
        path_to_all_computers,
        path_to_all_virtual_servers,
        path_to_physical_and_virtual_servers_per_datacenter,
        path_to_mgmt_fu_statistics,
        path_to_dba_feature_usage_statistics,
        path_to_dual,
        path_to_processed_metadata,
        path_to_unix_date,
        path_to_evidence_files,
    ]

    grouped_duplicate_machines = get_duplicate_machine_groups(ignored_mode)

    for machine_name, machine_group in grouped_duplicate_machines.items():
        machines = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__in=[machine._id for machine in machine_group],
            select_related=related_models,
            ignored_mode=ignored_mode,
        )

        group_counts = get_software_counts(machines)
        group_software = [software for software, count in group_counts.items() if count > 0]

        sub_lines = []

        for machine in machines:
            machine_counts = get_software_counts([machine])
            machine_software = [software for software, count in machine_counts.items() if count > 0]

            sub_lines.append(
                {
                    'data': [
                        # ignored field added for use in duplicate machines interface
                        ReportField('Domain Name', machine, 'domain_name'),
                        ReportField('Ignored', machine, '_ignored'),
                        ReportField('Software Publishers on Machine', value=machine_software),
                        get_machine_columns(machine),
                        get_virtual_config_columns(machine),
                        get_fnms_columns(machine),
                        get_sccm_columns(machine),
                        get_snow_columns(machine),
                        get_oracle_columns(machine),
                        get_cpu_queries_columns(machine),
                        get_evidence_file_columns(machine._related[path_to_evidence_files]),
                    ],
                },
            )

        lines.append(
            {
                'data': [
                    ReportField('Machine Name', value=machine_name),
                    ReportField('Software Publishers in Group', value=group_software),
                ],
                'children': sub_lines,
            },
        )

    header = [
        ReportField('Machine Name'),
        ReportField('Domain Name'),
        ReportField(
            'Software Publishers in Group',
            comment=(
                'Names of the software publishers belonging to the software components to the '
                'group of abstract machines with identical names.'
            ),
        ),
        ReportField('Ignored', excluded=True),
        ReportField(
            'Software Publishers on Machine',
            comment='Names of the software publishers related to the abstract machine.',
        ),
        ReportField('Machine Type Mapping'),
        ReportGroup(
            'ConsolidatedVirtualConfiguration',
            ReportField('datacenter_name'),
            ReportField('cluster_name'),
            ReportField('standalone_host'),
        ),
        ReportGroup(
            'FNMS',
            ReportGroup(
                'CloudServiceProvider',
                ReportField('inventory_date'),
            ),
            ReportGroup(
                'InventoryDevice',
                ReportField('status'),
                ReportField('last_inventory_date'),
            ),
            ReportGroup(
                'VirtualDevicesAndClusters',
                ReportField('last_inventory_date'),
            ),
        ),
        ReportGroup(
            'SCCM',
            ReportGroup(
                'VGsComputerSystem',
                ReportField('status'),
                ReportField('time_stamp'),
            ),
            ReportGroup(
                'VRSystem',
                ReportField('obsolete'),
                ReportField('decommissioned'),
            ),
        ),
        ReportGroup(
            'Snow',
            ReportGroup(
                'AllComputers',
                ReportField('status'),
                ReportField('last_scanned'),
            ),
            ReportGroup(
                'AllVirtualServers',
                ReportField('status'),
                ReportField('last_scanned'),
            ),
            ReportGroup(
                'PhysicalAndVirtualServersPerDatacenter',
                ReportField('status'),
                ReportField('last_scanned'),
            ),
        ),
        ReportGroup(
            'Oracle DB',
            ReportGroup(
                'MgmtFuStatistics',
                ReportField('last_sample_date'),
            ),
            ReportGroup(
                'DbaFeatureUsageStatistics',
                ReportField('last_sample_date'),
            ),
            ReportGroup(
                'Dual',
                ReportField('sysdate'),
            ),
            ReportGroup(
                'ProcessedMetadata',
                ReportField('date'),
            ),
        ),
        ReportGroup(
            'CPU Queries',
            ReportGroup(
                'unix.Date',
                ReportField('date'),
            ),
        ),
        ReportGroup(
            'Evidence Files',
            ReportField('identified_type'),
            ReportField('identified_evidence_set_type'),
            ReportField('path'),
            ReportField('name'),
        ),
    ]

    descriptions = [
        'This overview shows groups of machines with duplicate names and the software publishers available on them.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


def generate_duplicate_machines_report():
    reportdata = get_potential_duplicates_overview()
    with ExcelReport('5_duplicate_machines.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **reportdata,
            name='Duplicate Machines Overview',
        )
    return reportdata


# %%
def run(*args):
    # check that the TRUSTED_EVIDENCE_TYPES are valid
    for evidence_type in TRUSTED_EVIDENCE_TYPES:
        if not valid_evidence_set_evidence_file_pair(*evidence_type):
            raise ValueError(
                f'Invalid evidence type combination "{evidence_type}" in TRUSTED_EVIDENCE_TYPES. '
                'Ensure all pairs are correct in `identification/reports/duplicate_machines.py`. '
                'All entries must match what exists in the discovery catalog.',
            )

    reportdata = generate_duplicate_machines_report()
    return {'file~5_duplicate_machines.xlsx': True, 'duplicate_machines_report_data': reportdata}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
