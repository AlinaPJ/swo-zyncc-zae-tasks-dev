# %%
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from identification.utils import create_machine_type_map
from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_product_deployment.xlsx']


# %%
def get_product_deployment_view():
    machine_type = create_machine_type_map()
    lines = []

    path_through_db_feature = paths.ConsolidatedAbstractMachine.to_software_product_via_db_feature
    path_through_software_component = paths.ConsolidatedAbstractMachine.to_software_product_via_software_component

    machines = db.all_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[
            path_through_db_feature,
            path_through_software_component,
        ],
    )
    for machine in machines:
        software_products = [
            *machine._related[path_through_db_feature],
            *machine._related[path_through_software_component],
        ]
        if software_products:
            lines.append(
                {
                    'data': [
                        ReportField('Machine name', machine, get_machine_name_field(machine)),
                        ReportField('Domain name', machine, 'domain_name'),
                        ReportField('Type', value=machine_type[machine]),
                    ],
                    'children': [
                        {
                            'data': [
                                ReportField('Software publisher', product, 'publisher'),
                                ReportField('Software product', product, 'name'),
                                ReportField('Edition', product, 'edition'),
                                ReportField('Version', product, 'version'),
                                ReportField('Reliability', product, '_reliability'),
                            ],
                        }
                        for product in software_products
                    ],
                },
            )

    header = [
        ReportField('Machine name'),
        ReportField('Domain name'),
        ReportField('Type'),
        ReportField('Software publisher'),
        ReportField('Software product'),
        ReportField('Edition'),
        ReportField('Version'),
        ReportField('Reliability'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_product_deployment_report():
    with ExcelReport('5_product_deployment.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_product_deployment_view(),
            name='Product Deployment',
        )


# %%
def run(*args):
    generate_product_deployment_report()
    return {'file~5_product_deployment.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
