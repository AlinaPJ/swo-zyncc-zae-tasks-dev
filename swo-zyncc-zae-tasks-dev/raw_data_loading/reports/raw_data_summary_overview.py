# %% [markdown]
# # Raw data summary overview
#
# Generate an Excel report in the output directory

# %%
from pathlib import Path

from zae_data_models import generic

from taskrunner.task_utils.reporting import ExcelReport, ReportField

from raw_data_loading import utils

# %%
INPUT = [
    'validated_evidence_sets',
    'duplicate_sets',
    'floating_files',
    'empty_directories',
]
OUTPUT = ['file~1_raw_data_summary_overview.xlsx']


# %%
def get_evidence_set_overview(validated_evidence_sets):
    lines = []

    for evidence_sets in validated_evidence_sets.values():
        for evidence_set, results in evidence_sets.items():
            machine_name, domain_name = utils.extract_and_split_machine_and_domain_name(evidence_set)
            date = ', '.join(
                sorted(utils.find_fact_found_in_evidence_set(generic.ProcessedMetadata, 'date', evidence_set)),
            )

            lines.append(
                [
                    ReportField('Machine name', value=machine_name),
                    ReportField('Domain name', value=domain_name),
                    ReportField('Evidence set identifier', evidence_set, 'name'),
                    ReportField('Collection date', value=date),
                    ReportField('Received date', evidence_set, 'received_date'),
                    ReportField('Received from', evidence_set, 'received_from'),
                    ReportField('Expected script name', evidence_set, 'collection_name'),
                    ReportField('Expected script version', evidence_set, 'collection_version'),
                    ReportField('Valid', value='Yes' if results['valid'] else 'No'),
                ],
            )

    header = [
        ReportField('Machine name'),
        ReportField('Domain name'),
        ReportField('Evidence set identifier'),
        ReportField('Collection date'),
        ReportField('Received date'),
        ReportField('Received from'),
        ReportField('Expected script name'),
        ReportField('Expected script version'),
        ReportField('Valid'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_duplicate_sets(duplicate_sets, evidence_sets):
    lines = []

    for duplicate_evidence_sets in duplicate_sets:
        detail_data = []
        evidence_set_name = next(iter(duplicate_evidence_sets)).name

        for duplicate_evidence_set in duplicate_evidence_sets:
            date = ', '.join(
                sorted(
                    utils.find_fact_found_in_evidence_set(generic.ProcessedMetadata, 'date', duplicate_evidence_set),
                ),
            )

            try:
                valid = 'Yes' if evidence_sets[duplicate_evidence_set.type][duplicate_evidence_set]['valid'] else 'No'
            except KeyError:
                valid = 'Duplicate EvidenceSet was not loaded'

            detail_data.append(
                {
                    'data': [
                        ReportField('Collection date', value=date),
                        ReportField('Expected script name', duplicate_evidence_set, 'collection_name'),
                        ReportField('Expected script version', duplicate_evidence_set, 'collection_version'),
                        ReportField('Valid', value=valid),
                        ReportField('Path', duplicate_evidence_set, 'path'),
                    ],
                },
            )

        lines.append(
            {
                'data': [
                    ReportField('Evidence set identifier', value=evidence_set_name),
                ],
                'children': detail_data,
            },
        )

    header = [
        ReportField('Evidence set identifier'),
        ReportField('Collection date'),
        ReportField('Expected script name'),
        ReportField('Expected script version'),
        ReportField('Valid'),
        ReportField('Path'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_floating_files(floating_files):
    lines = [
        [
            ReportField('File name', value=Path(floating_file).name),
            ReportField('Path', value=str(Path(floating_file))),
        ]
        for floating_file in floating_files
    ]

    header = [
        ReportField('File name'),
        ReportField('Path'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_empty_directories(empty_directories):
    lines = [
        [
            ReportField('Directory name', value=Path(empty_directory).name),
            ReportField('Path', value=str(Path(empty_directory))),
        ]
        for empty_directory in empty_directories
    ]

    header = [
        ReportField('Directory name'),
        ReportField('Path'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_overview_data(validated_evidence_sets, duplicate_sets, floating_files, empty_directories):
    with ExcelReport('1_raw_data_summary_overview.xlsx', sequential=False) as report:
        report.add_styled_data_sheet(
            **get_evidence_set_overview(validated_evidence_sets),
            name='Evidence Sets',
        )
        report.add_styled_nested_data_sheet(
            **get_duplicate_sets(duplicate_sets, validated_evidence_sets),
            name='Duplicate Evidence Sets',
        )
        report.add_styled_data_sheet(
            **get_floating_files(floating_files),
            name='Floating Files',
        )
        report.add_styled_data_sheet(
            **get_empty_directories(empty_directories),
            name='Empty Directories',
        )


# %%
def run(validated_evidence_sets, duplicate_sets, floating_files, empty_directories):
    generate_overview_data(validated_evidence_sets, duplicate_sets, floating_files, empty_directories)
    return {'file~1_raw_data_summary_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
