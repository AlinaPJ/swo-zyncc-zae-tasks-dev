# %%
from zae_data_models import infrastructure, products

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField
from taskrunner.task_utils.utils import registered_lru_cache

from inventory.products import ProductName
from shared import consolidated_paths as paths


@registered_lru_cache
def get_oracle_databases_violating_sockets(edition, max_number_of_sockets):
    """Get Oracle Database violations based on edition and maximum allowed number of sockets."""
    path_to_physical_machine_minimal_number_sockets = paths.SoftwareProduct.to_physical_machine_number_of_sockets_gt

    return db.filter(
        products.SoftwareProduct,
        publisher='oracle',
        name='database',
        edition=edition,
        **{path_to_physical_machine_minimal_number_sockets: max_number_of_sockets},
    )


@registered_lru_cache
def get_oracle_databases_violating_vmware_sockets(edition, max_number_of_sockets):
    """Get Oracle Database violations based on edition and maximum allowed number of sockets on the vmware host."""
    path_to_physical_machine_minimal_number_sockets = (
        paths.SoftwareProduct.to_vmware_host_physical_machine_number_of_sockets_gt
    )

    return db.filter(
        products.SoftwareProduct,
        publisher='oracle',
        name='database',
        edition=edition,
        **{path_to_physical_machine_minimal_number_sockets: max_number_of_sockets},
    )


@registered_lru_cache
def get_oracle_databases_violating_threads(edition, max_number_of_threads):
    """Oracle Database violations based on edition and maximum allowed number of used threads."""
    path_to_abstract_machine_minimal_number_cpus = (
        paths.SoftwareProduct.to_abstract_machine_number_of_logical_processors_gt
    )

    return db.filter(
        products.SoftwareProduct,
        publisher='oracle',
        name='database',
        edition=edition,
        **{path_to_abstract_machine_minimal_number_cpus: max_number_of_threads},
    )


@registered_lru_cache
def get_rac_violating_sockets(edition, max_number_of_sockets):
    path_to_abstract_machine = paths.SoftwareProduct.to_abstract_machine
    path_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine
    path_to_software_product = paths.ConsolidatedAbstractMachine.to_software_product
    path_to_software_component = paths.ConsolidatedAbstractMachine.to_software_component

    rac_products = db.filter_iter(
        products.SoftwareProduct,
        publisher='oracle',
        name=ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_CLUSTERS.value,
        select_related=[path_to_abstract_machine],
    )

    violating_products = []

    for rac_product in rac_products:
        rac_machines = tuple(machine._id for machine in rac_product._related[path_to_abstract_machine])

        machines_with_oracle_db = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__in=rac_machines,
            **{
                path_to_software_product: {
                    'publisher': 'oracle',
                    'name': 'database',
                    'edition': 'enterprise',
                },
                path_to_software_component: {
                    'publisher': 'oracle',
                    'name': 'database',
                    'edition': edition,
                },
                path_to_physical_machine: True,
            },
            select_related=[path_to_physical_machine],
        )

        number_of_sockets = sum(
            machine._related[path_to_physical_machine][0].number_of_sockets for machine in machines_with_oracle_db
        )

        if number_of_sockets > max_number_of_sockets:
            violating_products.append(rac_product)

    return violating_products


@registered_lru_cache
def get_db_features_violating_standard_edition():
    path_to_database_edition_via_db_feature = paths.SoftwareProduct.to_database_edition_via_db_feature

    return db.filter(
        products.SoftwareProduct,
        **{path_to_database_edition_via_db_feature: ('standard', 'standard 2')},
    )


@registered_lru_cache
def get_oem_features_violating_standard_edition():
    path_to_database_edition_via_oem_feature = paths.SoftwareProduct.to_database_edition_via_oem_feature

    return db.filter(
        products.SoftwareProduct,
        **{path_to_database_edition_via_oem_feature: ('standard', 'standard 2')},
    )


def get_oracle_databases_standard_edition_violations():
    """Oracle Database Standard Editions may only be licensed on servers with a specific maximum capacity of sockets."""
    lines = []

    for edition, full_edition, max_sockets in [
        ('standard', 'Standard Edition', 4),
        ('standard 1', 'Standard Edition 1', 2),
        ('standard 2', 'Standard Edition 2', 2),
    ]:
        if get_oracle_databases_violating_sockets(edition, max_sockets):
            lines.append(
                [
                    ReportField('Publisher', value='Oracle'),
                    ReportField('Product Category (Group)', value='Database Products'),
                    ReportField('Product Name', value='Database'),
                    ReportField('Version', value='any'),
                    ReportField('Edition', value=full_edition),
                    ReportField('Metric', value='any'),
                    ReportField(
                        'Restriction Comments',
                        value=f'Product used on a server with more than {max_sockets} sockets.',
                    ),
                ],
            )

    return lines


def get_oracle_databases_standard_edition_vmware_violations():
    """Oracle Database Standard Edition may only be licensed on ESX hosts that have a maximum capacity of 4 sockets."""
    lines = []

    for edition, full_edition, max_sockets in [
        ('standard', 'Standard Edition', 4),
        ('standard 1', 'Standard Edition 1', 2),
        ('standard 2', 'Standard Edition 2', 2),
    ]:
        if get_oracle_databases_violating_vmware_sockets(edition, max_sockets):
            lines.append(
                [
                    ReportField('Publisher', value='Oracle'),
                    ReportField('Product Category (Group)', value='Database Products'),
                    ReportField('Product Name', value='Database'),
                    ReportField('Version', value='any'),
                    ReportField('Edition', value=full_edition),
                    ReportField('Metric', value='any'),
                    ReportField(
                        'Restriction Comments',
                        value=f'Product used on a ESX host with more than {max_sockets} sockets.',
                    ),
                ],
            )

    return lines


def get_oracle_databases_standard_edition_2_thread_violations():
    """Oracle Database Standard Edition 2 may only be licensed on servers that have a maximum capacity of 2 sockets."""
    lines = []

    if get_oracle_databases_violating_threads('standard 2', 16):
        lines.append(
            [
                ReportField('Publisher', value='Oracle'),
                ReportField('Product Category (Group)', value='Database Products'),
                ReportField('Product Name', value='Database'),
                ReportField('Version', value='any'),
                ReportField('Edition', value='Standard Edition 2'),
                ReportField('Metric', value='any'),
                ReportField('Restriction Comments', value='Product used on a server using more than 16 CPU threads.'),
            ],
        )

    return lines


def get_rac_violations():
    lines = []

    for edition, full_edition, max_sockets in [
        ('standard', 'Standard Edition', 4),
        ('standard 2', 'Standard Edition 2', 2),
    ]:
        if get_rac_violating_sockets(edition, max_sockets):
            lines.append(
                [
                    ReportField('Publisher', value='Oracle'),
                    ReportField('Product Category (Group)', value='Database Products'),
                    ReportField('Product Name', value='Database'),
                    ReportField('Version', value='any'),
                    ReportField('Edition', value=full_edition),
                    ReportField('Metric', value='any'),
                    ReportField(
                        'Restriction Comments',
                        value=f'RAC used with {full_edition} Database on more than {max_sockets} sockets',
                    ),
                ],
            )

    return lines


def get_features_on_standard_edition_violations():
    lines = []

    violating_db_features = get_db_features_violating_standard_edition()
    violating_oem_features = get_oem_features_violating_standard_edition()

    if violating_db_features or violating_oem_features:
        lines.append(
            [
                ReportField('Publisher', value='Oracle'),
                ReportField('Product Category (Group)', value='Database Products'),
                ReportField('Product Name', value='Database'),
                ReportField('Version', value='any'),
                ReportField('Edition', value='Standard Edition'),
                ReportField('Metric', value='any'),
                ReportField(
                    'Restriction Comments',
                    value='Enterprise Edition options and/or management packs used with Standard Edition Database.',
                ),
            ],
        )

    return lines
