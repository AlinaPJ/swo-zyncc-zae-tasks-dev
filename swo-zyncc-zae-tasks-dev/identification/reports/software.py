# %%
from zae_data_models import infrastructure

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_software.xlsx']


# %%
def get_software_product(software_component):
    path_to_software_product = paths.ConsolidatedSoftwareComponent.to_product
    try:
        return db.get_one_related(software_component, path_to_software_product)
    except ObjectDoesNotExist:
        return None


# %%
def get_configurations(software_component):
    path_to_virtual_configurations = paths.ConsolidatedSoftwareComponent.to_virtual_configuration
    virtual_configurations = db.get_related(software_component, path_to_virtual_configurations)
    configurations = [
        {
            'data': [
                ReportGroup(
                    'Configuration',
                    ReportField('Name', value='cluster'),
                    ReportField('Value', configuration, 'cluster_name'),
                    ReportField('Reliability', configuration, '_reliability'),
                ),
            ],
        }
        for configuration in virtual_configurations
    ]

    path_to_db_instances = paths.ConsolidatedSoftwareComponent.to_db_instance
    db_instances = db.get_related(software_component, path_to_db_instances)
    database_instances = [
        {
            'data': [
                ReportGroup(
                    'Configuration',
                    ReportField('Name', value='database instance'),
                    ReportField('Value', db_instance, 'name'),
                    ReportField('Reliability', db_instance, '_reliability'),
                ),
            ],
        }
        for db_instance in db_instances
    ]

    return [
        *configurations,
        *database_instances,
    ]


# %%
def get_software_view():
    lines = []

    path_to_software_components = paths.ConsolidatedAbstractMachine.to_software_component
    machines = db.all_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[path_to_software_components],
    )
    for machine in machines:
        software_components = machine._related[path_to_software_components]

        if not software_components:
            continue

        sub_lines = []

        for software_component in software_components:
            product = get_software_product(software_component)

            configurations = get_configurations(software_component)

            sub_lines.append(
                {
                    'data': [
                        ReportField('Found Component', software_component, 'name'),
                        ReportGroup(
                            'Component',
                            ReportField('Publisher', software_component, 'publisher'),
                            ReportField('Version', software_component, 'version'),
                            ReportField('Edition', software_component, 'edition'),
                            ReportField('Type', software_component, 'type'),
                            ReportField('Reliability', software_component, '_reliability'),
                        ),
                        ReportGroup(
                            'Software Product',
                            ReportField('Name', product, 'name'),
                            ReportField('Publisher', product, 'publisher'),
                            ReportField('Version', product, 'version'),
                            ReportField('Edition', product, 'edition'),
                        ),
                    ],
                    'children': configurations,
                },
            )

        lines.append(
            {
                'data': [
                    ReportField('Machine Name', machine, get_machine_name_field(machine)),
                    ReportField('Domain Name', machine, 'domain_name'),
                ],
                'children': sub_lines,
            },
        )

    header = [
        ReportField('Machine Name'),
        ReportField('Domain Name'),
        ReportField('Found Component'),
        ReportGroup(
            'Component',
            ReportField('Publisher'),
            ReportField('Version'),
            ReportField('Edition'),
            ReportField('Type'),
            ReportField('Reliability'),
        ),
        ReportGroup(
            'Software Product',
            ReportField('Name'),
            ReportField('Publisher'),
            ReportField('Version'),
            ReportField('Edition'),
        ),
        ReportGroup(
            'Configuration',
            ReportField('Name'),
            ReportField('Value'),
            ReportField('Reliability'),
        ),
    ]

    return {'data': lines, 'header': header}


# %%
def generate_software_report():
    with ExcelReport('5_software.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_software_view(),
            name='Software',
        )


# %%
def run(*args):
    generate_software_report()
    return {'file~5_software.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
