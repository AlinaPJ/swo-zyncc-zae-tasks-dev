# %%
import logging
import os

from collections import defaultdict
from itertools import groupby
from operator import itemgetter
from pathlib import Path

from yaml import safe_load
from zae_data_models import files

from taskrunner.consts import settings
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField
from taskrunner.task_utils.utils import registered_lru_cache

from inventory.utils import MIDDLEWARE_PREFIXES, MIDDLEWARE_SUFFIXES
from shared.report_formulas import Formula

logger = logging.getLogger('zae')

# %%
INPUT = ['evidence_sets']
OUTPUT = ['file~1_received_data_overview.xlsx']

# %%
IGNORED_FILES = ['metadata.yml', '.DS_Store']

# %%
COLUMN_TYPE_MAPPING = {
    'ansible': 'Ansible Evidence Files',
    'azure_exports': 'Azure Exports',
    'cpu_queries': 'CPU Evidence Files',
    'ebs': 'EBS Evidence Files',
    'fnms_reports': 'FNMS Evidence Files',
    'generic': 'Other',
    'hp_ud': 'HP-UD Microfocus',
    'hyperion': 'Hyperion Evidence Files',
    'hyperion_hss': 'Hyperion Shared Services Evidence Files',
    'lansweeper': 'Lansweeper Evidence Files',
    'microsoft': 'Microsoft M365 Reports',
    'middleware': 'FMW Evidence Archives',
    'oracle_linux_kvm_output': 'OLKVM Output',
    'oracle_lms': 'Oracle LMS DB',
    'peoplesoft': 'Peoplesoft Evidence Files',
    'power_cli': 'P-CLI Evidence Files',
    'provided': 'Other',
    'review_lite': 'DB Evidence Files',
    'rv_tools': 'RVTool Evidence Files',
    'sap': 'SAP Evidence Files',
    'sap_system_data': 'SAP System Data Evidence Files',
    'sccm': 'SCCM Evidence Files',
    'snow': 'Snow Evidence Files',
    'softwareone_scripts': 'SoftwareOne Script Evidence Files',
    't_systems_report': 'T-Systems Files',
    'transactions': 'Software Entitlement Overview Files',
    'zyncc_workflow': 'Zyncc Workflow',
}


# %%
@registered_lru_cache
def parse_metadata_file(metadata_path):
    return safe_load(metadata_path.read_bytes())


# %%
def name_variants(name):
    """Names a file can be found under: an extracted middleware collection loses its archive suffix."""
    return {name, strip_extension_mwcollection(name)} if 'mwCollection-' in name else {name}


# %%
@registered_lru_cache
def index_listed_files(metadata_path):
    """Index the files a metadata.yml lists by absolute path, and by name for entries without a path."""
    by_path = defaultdict(list)
    by_name = defaultdict(list)
    for entry in (parse_metadata_file(metadata_path).get('received') or {}).get('files') or []:
        if entry.get('file_path'):
            listed = Path(os.path.normpath(metadata_path.parent / entry['file_path']))
            for name in name_variants(listed.name):
                by_path[listed.with_name(name)].append(entry)
        elif entry.get('file_name'):
            for name in name_variants(entry['file_name']):
                by_name[name].append(entry)

    return by_path, by_name


# %%
def find_file_info(file_path):
    """Find how a file was received: the closest metadata.yml that lists it wins, higher ones fill the gaps."""
    for parent in file_path.parents:
        metadata_path = parent / 'metadata.yml'
        if metadata_path.is_file():
            by_path, by_name = index_listed_files(metadata_path)
            entries = by_path.get(file_path) or by_name.get(file_path.name) or []
            if len(entries) == 1:
                return entries[0]

        if parent == settings.input_path:
            # Do not look outside the input directory
            break

    return None


# %%
def get_metadata(file_path):
    metadata = {}
    for parent in file_path.parents:
        metadata_path = parent / 'metadata.yml'
        if metadata_path.is_file():
            metadata = parse_metadata_file(metadata_path)
            return metadata

        if parent == settings.input_path:
            # Do not look outside the input directory
            return {}


# %%
def zyncc_metadata_exists(path):
    """Find a workflow/upload generated metadata file."""
    return (
        (path.parent / 'zyncc_metadata.csv').is_file()
        or (path.parent / 'metadata.csv').is_file()
        or (path.parent / 'answer_files.csv').is_file()
        or (path.parent / 'upload_files.csv').is_file()
        or (path.parent.parent / 'zyncc_metadata.csv').is_file()
        or (path.parent.parent / 'metadata.csv').is_file()
        or (path.parent.parent / 'answer_files.csv').is_file()
        or (path.parent.parent / 'upload_files.csv').is_file()
    )


# %%
def group_by_archive(input_files):
    return {
        path: group_by_archive([input_file[1:] for input_file in input_files_group if input_file[1:]])
        for path, input_files_group in groupby(input_files, key=itemgetter(0))
    }


# %%
def strip_extension_mwcollection(file_name):
    return (
        file_name.removesuffix('.tar.lzma')
        .removesuffix('.tar.gz')
        .removesuffix('.tar.bz2')
        .removesuffix('.zip')
        .removesuffix('.tar')
    )


# %%
def get_file_lines(name, contents, prefix, evidence_files, file_info=None, previous_add_fields=None):
    """Get lines relevant for a file, including children.

    Args:
        name: Original compressed file name which contained the files listed in contents.
        contents: Nested dictionary of paths where files were extracted and their children files.
        prefix: The file_id of the parent.
        evidence_files: Dictionary of evidence files where keys are the path and values the EvidenceFile objects.
        file_info: Data about the files retrieved from the metadata.
        previous_add_fields: Previously inherited report fields to carry to child entries when needed.

    Returns:
        A list of lines for the files in contents and all children.

    """
    if previous_add_fields is None:
        previous_add_fields = []

    lines = []

    for file_id, (path, sub_elements) in enumerate(contents.items(), 1):
        path = Path(path)
        if not path.is_absolute():
            path = settings.input_path / path
        add_fields = []
        business_unit_info = None

        if prefix:
            file_id = f'{prefix}.{file_id}'

        listed_file_info = find_file_info(path)
        if zyncc_metadata_exists(path) or listed_file_info:
            metadata = get_metadata(path)
            received = metadata.get('received', {})
            business_unit_info = metadata.get('business_unit')
            add_fields += [
                ReportField('OpCo/BU', value=business_unit_info, required=False),
                ReportField('Assessment Name', value=metadata.get('assessment_name'), required=False),
            ]
            file_info = listed_file_info

            if file_info:
                add_fields += [
                    ReportField('Source', value=file_info.get('method') or received.get('method', '')),
                    ReportField('Date Received', value=file_info.get('answer_date')),
                    ReportField('Received From', value=file_info.get('answered_by')),
                ]
        elif '.' in str(file_id):
            if file_info:
                add_fields = [
                    ReportField('Source', value='Extracted'),
                    ReportField('Date Received', value=file_info.get('answer_date')),
                    ReportField('Received From', value=file_info.get('answered_by')),
                ]
            else:
                add_fields = [
                    ReportField('Source', value='Extracted'),
                ]

        for field in previous_add_fields:
            if field.header == 'OpCo/BU' and not business_unit_info:
                add_fields += [
                    ReportField('OpCo/BU', value=field.value, required=False),
                ]
        try:
            evidence_file = evidence_files[str(path)]
            identified_type = evidence_file.identified_evidence_set_type
            identified_type_fields = [
                ReportField(COLUMN_TYPE_MAPPING[identified_type], value='TRUE'),
                ReportField('Classified Count', value='TRUE'),
            ]
            if identified_type == 'zyncc_workflow' and evidence_file.identified_type == 'assessment_answers':
                identified_type_fields.append(ReportField('Manual Review', value='TRUE'))
        except KeyError:
            if str(path) in evidence_files:
                logger.warning(
                    f'Evidence set type {evidence_files[str(path)].identified_evidence_set_type!r} of {path} has no '
                    'column in COLUMN_TYPE_MAPPING; the file is classified by its name or archive content instead.',
                )
            if path.name.startswith(MIDDLEWARE_PREFIXES) and path.name.endswith(MIDDLEWARE_SUFFIXES):
                identified_type_fields = [
                    ReportField(COLUMN_TYPE_MAPPING['middleware'], value='TRUE'),
                    ReportField('Classified Count', value='TRUE'),
                ]
            elif sub_elements:
                identified_type_fields = [
                    ReportField('Archive Files', value='TRUE'),
                    ReportField('Classified Count', value='TRUE'),
                ]
            else:
                identified_type_fields = []

        lines.append(
            [
                ReportField('File ID', value=file_id),
                ReportField('File Name', value=path.name),
                ReportField('Compressed File Name', value=name),
                *add_fields,
                *identified_type_fields,
            ],
        )

        if sub_elements:
            lines.extend(
                get_file_lines(
                    path.name,
                    sub_elements,
                    file_id,
                    evidence_files,
                    file_info,
                    previous_add_fields=add_fields,
                ),
            )

    return lines


# %%
def get_received_data_overview_view():
    input_files = []
    for dirpath, dirnames, filenames in settings.input_path.walk():
        for filename in filenames:
            if filename not in IGNORED_FILES:
                sources = get_metadata(dirpath / filename).get('received', {}).get('sources', [])
                input_files.append((*sources, str(dirpath / filename)))

        dirnames_to_recurse_into = []
        for dirname in dirnames:
            if dirname.startswith(MIDDLEWARE_PREFIXES):
                sources = get_metadata(dirpath / dirname).get('received', {}).get('sources', [])
                input_files.append((*sources, str(dirpath / dirname)))
            else:
                dirnames_to_recurse_into.append(dirname)

        # Set directories to recurse into, having removed those that should not be further inspected.
        dirnames[:] = dirnames_to_recurse_into

    nested_file_groups = group_by_archive(sorted(input_files))

    evidence_files = {
        evidence_file.path: evidence_file for evidence_file in db.filter_iter(files.EvidenceFile, inferred=False)
    }

    lines = get_file_lines(None, nested_file_groups, '', evidence_files)

    header = [
        ReportField('OpCo/BU', formula=Formula.COUNT_UNIQUE),
        ReportField('File ID'),
        ReportField('File Name', formula=Formula.COUNT),
        ReportField('Assessment Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Compressed File Name'),
        ReportField('Source'),
        ReportField('Date Received', formula=Formula.COUNT_UNIQUE),
        ReportField('Zyncc WF Started', formula=Formula.COUNT_UNIQUE),
        ReportField('Manual Review', formula=Formula.COUNT),
        # File classification types
        ReportField('Ansible Evidence Files', formula=Formula.COUNT),
        ReportField('Archive Files', formula=Formula.COUNT),
        ReportField('Azure Exports', formula=Formula.COUNT),
        ReportField('CPU Evidence Files', formula=Formula.COUNT),
        ReportField('DB Evidence Files', formula=Formula.COUNT),
        ReportField('EBS Evidence Files', formula=Formula.COUNT),
        ReportField('FMW Evidence Archives', formula=Formula.COUNT),
        ReportField('FNMS Evidence Files', formula=Formula.COUNT),
        ReportField('HP-UD Microfocus', formula=Formula.COUNT),
        ReportField('Hyperion Evidence Files', formula=Formula.COUNT),
        ReportField('Hyperion Shared Services Evidence Files', formula=Formula.COUNT),
        ReportField('Lansweeper Evidence Files', formula=Formula.COUNT),
        ReportField('Microsoft M365 Reports', formula=Formula.COUNT),
        ReportField('OLKVM Output', formula=Formula.COUNT),
        ReportField('Oracle LMS DB', formula=Formula.COUNT),
        ReportField('Other', formula=Formula.COUNT),
        ReportField('P-CLI Evidence Files', formula=Formula.COUNT),
        ReportField('Peoplesoft Evidence Files', formula=Formula.COUNT),
        ReportField('RVTool Evidence Files', formula=Formula.COUNT),
        ReportField('SAP Evidence Files', formula=Formula.COUNT),
        ReportField('SAP System Data Evidence Files', formula=Formula.COUNT),
        ReportField('SCCM Evidence Files', formula=Formula.COUNT),
        ReportField('SoftwareOne Script Evidence Files', formula=Formula.COUNT),
        ReportField('Snow Evidence Files', formula=Formula.COUNT),
        ReportField('Software Entitlement Overview Files', formula=Formula.COUNT),
        ReportField('T-Systems Files', formula=Formula.COUNT),
        ReportField('Zyncc Workflow', formula=Formula.COUNT),
        ReportField('Classified Count', formula=Formula.COUNT),
        ReportField('Received From', formula=Formula.COUNT_UNIQUE),
        ReportField('Description'),
    ]

    column_groups = [
        (('Manual Review',), ('Classified Count',)),
    ]

    return {
        'header': header,
        'data': lines,
        'column_groups': column_groups,
    }


# %%
def generate_receceived_data_report():
    with ExcelReport('1_received_data_overview.xlsx') as report:
        report.add_styled_data_sheet(
            **get_received_data_overview_view(),
            name='Received Data Overview',
        )


# %%
def run(*args):
    generate_receceived_data_report()
    return {'file~1_received_data_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
