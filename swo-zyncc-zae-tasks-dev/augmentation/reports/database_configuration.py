# %%
import logging

from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from inventory.utils import get_machine_name_field
from shared import consolidated_paths as paths

logger = logging.getLogger('zae')

# %%
INPUT = ['saved_augmentations']
OUTPUT = ['file~6_database_configuration.xlsx']


# %%
def get_database_configuration_view():
    lines = []

    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        path_to_software_components = paths.ConsolidatedAbstractMachine.to_software_component
        path_to_db_instances = paths.ConsolidatedSoftwareComponent.to_db_instance
        software_components = db.get_related(
            machine,
            path_to_software_components,
            select_related=[path_to_db_instances],
            type=SoftwareComponentType.DATABASE,
        )

        sub_lines = []

        for software_component in software_components:
            db_instances = software_component._related[path_to_db_instances]
            for db_instance in db_instances:
                path_to_database = paths.ConsolidatedDbInstance.to_database
                try:
                    database = db.get_one_related(db_instance, path_to_database)
                except ObjectDoesNotExist:
                    logger.warning(
                        f'Database instance {db_instance.name!r} on machine '
                        f'{getattr(machine, get_machine_name_field(machine))!r} has no database; skipping it.',
                    )
                    continue

                path_to_db_features = paths.ConsolidatedDatabase.to_db_feature
                path_to_products = paths.TO_COVERING_SOFTWARE_PRODUCT
                db_features = db.get_related(
                    database,
                    path_to_db_features,
                    select_related=[path_to_products],
                    used=True,
                )

                sc_sub_lines = []

                for db_feature in db_features:
                    software_products = db_feature._related[path_to_products]
                    if not software_products:
                        software_products = [None]

                    sc_sub_lines.extend(
                        {
                            'data': [
                                ReportField('Feature name', db_feature, 'name'),
                                ReportField('Feature reliability', db_feature, '_reliability'),
                                ReportField(
                                    'Software product',
                                    value=(
                                        f'{product.publisher} {product.name} {product.version} {product.edition}'
                                        if product
                                        else 'N/A'
                                    ),
                                ),
                            ],
                        }
                        for product in software_products
                    )

                sub_lines.append(
                    {
                        'data': [
                            ReportField('Database instance name', db_instance, 'name'),
                            ReportField('Database name', database, 'name'),
                        ],
                        'children': sc_sub_lines,
                    },
                )

        lines.append(
            {
                'data': [
                    ReportField('Machine name', machine, get_machine_name_field(machine)),
                    ReportField('Domain name', machine, 'domain_name'),
                ],
                'children': sub_lines,
            },
        )

    header = [
        ReportField('Machine name'),
        ReportField('Domain name'),
        ReportField('Database instance name'),
        ReportField('Database name'),
        ReportField('Feature name'),
        ReportField('Feature reliability'),
        ReportField('Software product'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_database_configuration_report():
    with ExcelReport('6_database_configuration.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_database_configuration_view(),
            name='Database Configuration',
        )


# %%
def run(*args):
    generate_database_configuration_report()
    return {'file~6_database_configuration.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
