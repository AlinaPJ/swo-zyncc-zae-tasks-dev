# %%
from contextlib import suppress
from itertools import groupby

from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.consts import settings
from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from identification.utils import create_machine_type_map
from shared import consolidated_paths as paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~4_consolidation_result.xlsx']


# %%
# Paths
path_to_evidence_files = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA

# Use paths lookup to get correct paths based on whether machine is Consolidated or not.
# For unconsolidated (raw) ``AbstractMachine`` records, strip the ``consolidated_`` prefix.
related_paths = {
    'software_component': paths.ConsolidatedAbstractMachine.to_software_component,
    'physical_machine': paths.ConsolidatedAbstractMachine.to_physical_machine,
    'cpu': paths.ConsolidatedAbstractMachine.to_cpu,
}
paths_lookup = {
    infrastructure.ConsolidatedAbstractMachine: related_paths,
    infrastructure.AbstractMachine: {key: path.replace('consolidated_', '') for key, path in related_paths.items()},
}


# %%
# Util functions for related records
def get_one_related_ignore_errors(machine, path, **filters):
    with suppress(ObjectDoesNotExist):
        return db.get_one_related(
            machine,
            path,
            **filters,
        )


def get_operating_system(machine):
    return get_one_related_ignore_errors(
        machine,
        paths_lookup[machine.__class__]['software_component'],
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )


def get_physical_machine(machine):
    return get_one_related_ignore_errors(
        machine,
        paths_lookup[machine.__class__]['physical_machine'],
    )


def get_cpu(machine):
    return get_one_related_ignore_errors(
        machine,
        paths_lookup[machine.__class__]['cpu'],
    )


# %%
# General util functions
def sorting_and_grouping_key(line):
    key = []
    if isinstance(line, dict):
        fields = line['data'][1:]
    elif isinstance(line, ReportGroup):
        fields = line.fields

    for field in fields:
        if isinstance(field, ReportField):
            key.append(str(field.value))
        elif isinstance(field, ReportGroup):
            key.extend(sorting_and_grouping_key(field))
        else:
            raise ValueError(f'Expected ReportField or ReportGroup, got {type(field)}')
    return tuple(key)


def line_has_unresolved_conflicts(line):
    """Check if a line has unresolved conflicts.

    Only intended for checking the first child, since that is the consolidated machine.
    """
    if isinstance(line, dict):
        fields = line['children'][0]['data']
    elif isinstance(line, ReportGroup):
        fields = line.fields
    else:
        raise ValueError(f'Expected dict or ReportGroup, got {type(line)}: {line}')

    for field in fields:
        if (isinstance(field, ReportField) and field.conflicted) or (
            isinstance(field, ReportGroup) and line_has_unresolved_conflicts(field)
        ):
            return True

    return False


# %%
def get_machine_line(machine):
    evidence_file_paths = [
        evidence_file.name if evidence_file.inferred else evidence_file.path.removeprefix(str(settings.input_path))
        for evidence_file in db.get_related(machine, path_to_evidence_files)
    ]
    operating_system = get_operating_system(machine)
    physical_machine = get_physical_machine(machine)
    cpu = get_cpu(machine)
    data = {
        'data': [
            ReportField('Document ID', machine, '_id'),
            ReportField('Name', machine, 'name'),
            ReportField('Number of logical processors', machine, 'number_of_logical_processors'),
            ReportField('Domain Name', machine, 'domain_name'),
            ReportField('IP Address', machine, 'ip_address'),
            ReportField('UUID', machine, 'uuid'),
            ReportField('VM Name', machine, 'vm_name'),
            ReportField('Reliability', machine, '_reliability'),
            ReportGroup(
                'Operating System',
                *[
                    ReportField('Publisher', operating_system, 'publisher'),
                    ReportField('Name', operating_system, 'name'),
                    ReportField('Edition', operating_system, 'edition'),
                    ReportField('Version', operating_system, 'version'),
                ],
            ),
            ReportGroup(
                'Physical Machine',
                *[
                    ReportField('Manufacturer', physical_machine, 'manufacturer'),
                    ReportField('Family', physical_machine, 'family'),
                    ReportField('Model', physical_machine, 'model'),
                    ReportField('Number of CPUs', physical_machine, 'number_of_cpus'),
                    ReportField('Number of Sockets', physical_machine, 'number_of_sockets'),
                    ReportField('Serial Number', physical_machine, 'serial_number'),
                ],
            ),
            ReportGroup(
                'CPU',
                *[
                    ReportField('Manufacturer', cpu, 'manufacturer'),
                    ReportField('Family', cpu, 'family'),
                    ReportField('Model', cpu, 'model'),
                    ReportField('Number of cores', cpu, 'number_of_cores'),
                    ReportField('Number of threads', cpu, 'number_of_threads'),
                    ReportField('Speed', cpu, 'speed'),
                    ReportField('Threads per core', cpu, 'threads_per_core'),
                ],
            ),
            ReportField('Evidence File(s)', value='; '.join(sorted(evidence_file_paths))),
        ],
    }
    return data


# %%
def get_machine_consolidation_view():
    machine_type_map = create_machine_type_map()

    path_to_unconsolidated_machines = paths.ConsolidatedAbstractMachine.to_unconsolidated_machines

    consolidated_machines = db.all_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[
            path_to_unconsolidated_machines,
        ],
    )

    lines = []
    for machine in consolidated_machines:
        unconsolidated_machine_lines_grouped = groupby(
            sorted(
                [
                    get_machine_line(child_machine)
                    for child_machine in machine._related[path_to_unconsolidated_machines]
                ],
                key=sorting_and_grouping_key,
            ),
            key=sorting_and_grouping_key,
        )
        unconsolidated_machine_lines = [
            next(iter(grouped_lines)) for _, grouped_lines in unconsolidated_machine_lines_grouped
        ]
        lines.append(
            {
                'data': [
                    ReportField('Machine Type', value=machine_type_map[machine]),
                ],
                'children': [
                    get_machine_line(machine),
                    *unconsolidated_machine_lines,
                ],
            },
        )

    header = [
        ReportField('Machine Type'),
        ReportField('Document ID'),
        ReportField('Name'),
        ReportField('Number of logical processors'),
        ReportField('Domain Name'),
        ReportField('IP Address'),
        ReportField('UUID'),
        ReportField('VM Name'),
        ReportField('Reliability'),
        ReportGroup(
            'Operating System',
            *[
                ReportField('Publisher'),
                ReportField('Name'),
                ReportField('Edition'),
                ReportField('Version'),
            ],
        ),
        ReportGroup(
            'Physical Machine',
            *[
                ReportField('Manufacturer'),
                ReportField('Family'),
                ReportField('Model'),
                ReportField('Number of CPUs'),
                ReportField('Number of Sockets'),
                ReportField('Serial Number'),
            ],
        ),
        ReportGroup(
            'CPU',
            *[
                ReportField('Manufacturer'),
                ReportField('Family'),
                ReportField('Model'),
                ReportField('Number of cores'),
                ReportField('Number of threads'),
                ReportField('Speed'),
                ReportField('Threads per core'),
            ],
        ),
        ReportField('Evidence File(s)'),
    ]

    return {'data': lines, 'header': header}


# %%
def generate_consolidation_result_report():
    baseline_report_data = get_machine_consolidation_view()
    data_with_unresolved_conflicts = {
        'data': [line for line in baseline_report_data['data'] if line_has_unresolved_conflicts(line)],
        'header': baseline_report_data['header'],
    }
    with ExcelReport('4_consolidation_result.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **baseline_report_data,
            name='Consolidation Result',
        )
        report.add_styled_nested_data_sheet(
            **data_with_unresolved_conflicts,
            name='Unresolved Conflicts',
        )


# %%
def run(*args):
    generate_consolidation_result_report()
    return {'file~4_consolidation_result.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
