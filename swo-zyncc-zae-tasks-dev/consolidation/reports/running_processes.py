# %%
import logging
import shlex

from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

logger = logging.getLogger('zae')

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~5_running_processes_report.xlsx']


# %%
def split_commands(identified_commands, posix=True):
    separate_identified_commands = []
    for command in identified_commands:
        try:
            split_command = shlex.split(command, posix=posix)
            separate_identified_commands.extend(split_command)
        except ValueError:
            # If shlex fails, fall back to simple whitespace splitting
            logger.warning(f'Warning: Could not parse command with shlex, using simple split: {command}')
            split_command = command.split()
            separate_identified_commands.extend(split_command)
    return separate_identified_commands


def get_running_processes_report():
    lines = []

    path_from_parent_data_to_evidence_file = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA
    path_from_machine_data_to_unix_ps = paths.ConsolidatedAbstractMachine.to_unix_ps
    path_from_machine_data_to_win32_process = paths.ConsolidatedAbstractMachine.to_win32_process
    path_through_software_component = paths.ConsolidatedAbstractMachine.to_software_product_via_software_component

    mw_abstract_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{f'{path_from_parent_data_to_evidence_file}__identified_evidence_set_type': 'middleware'},
        select_related=[
            path_from_parent_data_to_evidence_file,
            path_through_software_component,
            path_from_machine_data_to_unix_ps,
            path_from_machine_data_to_win32_process,
        ],
    )

    for machine in mw_abstract_machines:
        products_for_machine = {
            software_product.name for software_product in machine._related[path_through_software_component]
        }
        sources = {
            evidence_file.name
            for evidence_file in machine._related[path_from_parent_data_to_evidence_file]
            if evidence_file.identified_evidence_set_type == 'middleware'
        }
        identified_commands = [
            *[unix_ps_source.command for unix_ps_source in machine._related[path_from_machine_data_to_unix_ps]],
            *[
                win32_process_source.commandline
                for win32_process_source in machine._related[path_from_machine_data_to_win32_process]
            ],
        ]
        separate_identified_commands = split_commands(identified_commands)

        lines.extend(
            [
                ReportField('Machine Name', machine, get_machine_name_field(machine)),
                ReportField('Normalized Component', value=', '.join(sorted(products_for_machine))),
                ReportField('Source', value=', '.join(sorted(sources))),
                ReportField('Command (unix_ps) / Commandline (win32_process)', value=identified_command),
            ]
            for identified_command in separate_identified_commands
        )

    header = [
        ReportField('Machine Name'),
        ReportField('Normalized Component'),
        ReportField('Source'),
        ReportField('Command (unix_ps) / Commandline (win32_process)'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_running_processes_report():
    with ExcelReport('5_running_processes_report.xlsx') as report:
        report.add_styled_data_sheet(
            **get_running_processes_report(),
            name='Running Processes',
        )


# %%
def run(*args):
    generate_running_processes_report()
    return {'file~5_running_processes_report.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
