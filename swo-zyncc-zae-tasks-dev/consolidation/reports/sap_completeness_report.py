# %% [markdown]
# # SAP Data Completeness report
#
# Generate an Excel report containing all the files correctly identified and loaded for SAP

# %%
from zae_data_models import files, infrastructure, sap

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from raw_data_loading import utils
from shared import consolidated_paths as paths
from shared import raw_paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~1_sap_completeness_report.xlsx']


# %%
def first_and_any(statuses):
    """Status requirement specifically for ussm.

    This requires 'usmm_measurement' and either
    'usmm_user_classification_tsv' or 'usmm_user_classification_xlsx'

    """
    first_status = next(statuses)
    return first_status and any(statuses)


# %%
def get_sap_completeness_stats():
    lines = []
    system_data = {}

    system_data_fields = {
        'System ID': 'system_id',
        'System Name': 'system_name',
        'System Number': 'system_number',
        'System Role': 'system_role',
        'Installation Name': 'installation_name',
        'Installation Number': 'installation_number',
    }
    sap_evidence_sets = db.filter_iter(files.EvidenceSet, type='sap')
    sap_file_types = {
        'USMM': {
            'file_types': (
                'usmm_measurement',
                'usmm_user_classification_tsv',
                'usmm_user_classification_xlsx',
            ),
            'presence': first_and_any,
        },
        'USR02': {
            'file_types': (
                'usr02_tsv',
                'usr02_xlsx',
            ),
        },
        'USR41_MLD': {
            'file_types': (
                'usr41_mld_tsv',
                'usr41_mld_xlsx',
            ),
        },
        'TADIR': {
            'file_types': ('tadir',),
        },
        'E070': {
            'file_types': (
                'e070_tsv',
                'e070_xlsx',
            ),
        },
        'SUIM': {
            'file_types': ('suim',),
        },
        'DEVACCESS': {
            'file_types': (
                'devaccess_tsv',
                'devaccess_xlsx',
            ),
        },
        'AGR_1251': {
            'file_types': (
                'agr_1251_tsv',
                'agr_1251_xlsx',
            ),
        },
        'AGR_USERS': {
            'file_types': (
                'agr_users_tsv',
                'agr_users_xlsx',
            ),
        },
    }

    system_data = prepare_system_data()

    # Attempt to match all non-cloud system data fields to different evidence sets
    matched_system_data_sets, unmatched_system_data_sets = match_system_data(
        [
            dict(zip(system_data_fields.values(), system_data_set, strict=True))
            for system_data_set in zip(*system_data.values(), strict=True)
        ],
        sap_evidence_sets,
    )

    # Report on each evidence set with a matching row in system data
    for evidence_files, system_data_set in matched_system_data_sets.values():
        valid_status_of_found_files = {
            evidence_file.identified_type: evidence_file.valid for evidence_file in evidence_files
        }

        lines.append(
            {
                'data': [
                    *[
                        ReportField(
                            system_data_field,
                            value=system_data_set.get(system_data_value, ''),
                        )
                        for system_data_field, system_data_value in system_data_fields.items()
                    ],
                    *[
                        ReportField(
                            sap_file_type_name,
                            value=(
                                'INVALID'
                                if not all(
                                    valid_status_of_found_files.get(sap_file, True)
                                    for sap_file in sap_file_type['file_types']
                                )
                                else sap_file_type.get('presence', any)(
                                    valid_status_of_found_files.get(sap_file, False)
                                    for sap_file in sap_file_type['file_types']
                                )
                            ),
                        )
                        for sap_file_type_name, sap_file_type in sap_file_types.items()
                    ],
                    ReportField('Comments', value=''),
                ],
            },
        )

    # Report on missing evidence sets for each system data row
    lines.extend(
        {
            'data': [
                *[
                    ReportField(
                        system_data_field,
                        value=unmatched_system_data_set.get(system_data_value, ''),
                    )
                    for system_data_field, system_data_value in system_data_fields.items()
                ],
                *[
                    ReportField(
                        sap_file_type_name,
                        value=False if len(sap_file_type['file_types']) > 0 else None,
                    )
                    for sap_file_type_name, sap_file_type in sap_file_types.items()
                ],
                ReportField('Comments', value=''),
            ],
        }
        for unmatched_system_data_set in unmatched_system_data_sets
    )

    header = [
        *[ReportField(system_data_field) for system_data_field in system_data_fields],
        *[ReportField(sap_file_type) for sap_file_type in sap_file_types],
        ReportField('Comments'),
    ]

    return {'header': header, 'data': lines}


# %%
def prepare_system_data():
    """Get system data fields from all consolidated sap systems and their respective installations."""
    system_data = {
        'system_id': [],
        'system_name': [],
        'system_number': [],
        'system_role': [],
        'installation_name': [],
        'installation_number': [],
    }
    path_to_installation = paths.ConsolidatedSapSystem.to_installation
    sap_systems = db.all_iter(infrastructure.ConsolidatedSapSystem, select_related=[path_to_installation])
    for system in sap_systems:
        installations = system._related[path_to_installation]
        if not installations:
            # Skip buggy/dirty SapSystems without an installation for now ?
            continue
        installation = installations[0]
        system_data['installation_name'].append(installation.name)
        system_data['installation_number'].append(str(installation.number))
        system_data['system_id'].append(system.id)
        system_data['system_name'].append(system.name)
        system_data['system_number'].append(str(system.number))
        system_data['system_role'].append(system.role)

    return system_data


# %%
def match_system_data(system_data_sets, evidence_sets):
    unmatched_system_data = [*system_data_sets]
    matched_system_data = {}

    for system_data_set in system_data_sets:
        for evidence_set in evidence_sets:
            evidence_files = db.get_related(evidence_set, raw_paths.EvidenceSet.to_evidence_files)
            system_fields_to_match = utils.find_facts_found_in_evidence_set(
                sap.SystemConfiguration,
                ['system_number'],
                evidence_set,
                return_as_set=False,
            )

            if (
                system_fields_to_match['system_number']
                and system_data_set.get('system_number', '') in system_fields_to_match['system_number'][0].lower()
            ):
                matched_system_data[evidence_set] = (
                    evidence_files,
                    system_data_set,
                )

        unmatched_system_data.remove(system_data_set)
    return matched_system_data, unmatched_system_data


# %%
def generate_sap_completeness_report():
    with ExcelReport('1_sap_completeness_report.xlsx') as report:
        report.add_cover_sheet(show_index=True)
        report.add_styled_nested_data_sheet(
            **get_sap_completeness_stats(),
            name='SAP ERP Completeness Report',
            show_branding=False,
            index_description='Report completeness of SAP ERP systems.',
            row_height_20=True,
        )


# %%
def run(*args):
    generate_sap_completeness_report()
    return {'file~1_sap_completeness_report.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
