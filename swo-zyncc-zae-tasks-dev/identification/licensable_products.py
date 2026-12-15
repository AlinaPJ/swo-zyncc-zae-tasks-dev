# %%
import io

import pandas

from zae_data_models import infrastructure, products, relations

from taskrunner.consts import settings
from taskrunner.graphdb import aql, db
from taskrunner.task_utils.reporting import rename_unnamed_or_nonstring_columns

from inventory.licenses import License
from shared import consolidated_paths as paths


def clear_allocated_licenses():
    existing_allocated_licenses = db.filter_iter(
        products.SoftwareProduct,
        **{paths.TO_COVERED_SOFTWARE_PRODUCT: True},
    )
    if existing_allocated_licenses:
        db.bulk_delete([license._id for license in existing_allocated_licenses])

        # To improve performance when using the UI, clear only relevant relations
        db.run_aql(aql.clear_abandoned_relations(relations.Covers))
        db.run_aql(aql.clear_abandoned_relations(relations.BelongsTo))


def generate_license_status_csv(license_statuses):
    """Generate a csv containing information about the result status of all licenses.

    Args:
        license_statuses: dict with the different statuses as keys with a list of licenses
            for each status as tuples.
    """
    headers = [
        'Status',
        'Machine',
        'IP Address',
        'UUID',
        'Domain Name',
        'VM Name',
        'Normalized Component Name',
        'Software Component Version',
        'Publisher',
        'Allocated License',
        'Included Product Of',
    ]

    lines = [(status, *license) for status, licenses in license_statuses.items() for license in licenses if licenses]

    output_filename = '5_license_allocation_status.csv'
    pandas.DataFrame(lines, columns=headers).to_csv(settings.output_path / output_filename)
    return output_filename


def save_allocated_licenses(excel_file):
    """Create licensable products for products as assigned in the provided report.

    Take an fmw_details Excel report that has been uploaded through the Licensing
    frontend. Create licensable SoftwareProducts to cover SoftwareProducts and link
    them to the AbstractMachines to which they belong.

    Returns:
        tuple: tuple containing dict of number of licenses per allocation status and
            download link to allocation status report

    """
    clear_allocated_licenses()

    result = {
        'saved': [],
        'not_allocated': [],
        'more_than_one_allocated': [],
        'not_valid': [],
        'software_products_not_found': [],
        'including_products_not_valid': [],
    }

    data = pandas.read_excel(
        io.BytesIO(excel_file),
        na_filter=False,
        dtype=str,
        sheet_name='Middleware Configuration',
        header=[2, 3],
        skiprows=[4, 5],
        engine='calamine',
    ).iloc[:-1, :-1]

    cleaned_data = data.rename(columns=rename_unnamed_or_nonstring_columns)

    grouped_rows = cleaned_data.groupby(
        [
            ('Machine', ''),
            ('IP Address', ''),
            ('UUID', ''),
            ('Domain Name', ''),
            ('VM Name', ''),
            ('Software Components', 'Normalized Component'),
            ('Software Components', 'Version'),
            ('Licensable Product', 'Publisher'),
            ('Licensable Product', 'Name'),
            ('Licensable Product', 'Included Product of'),
        ],
    )

    path_to_software_product = paths.TO_SOURCE_SOFTWARE_PRODUCT
    unallocated_entries = []

    # Handle invalid filters with a seen_filters set, since it is easier to display the filters via dicts
    invalid_filters = []
    seen_filters = set()

    with db.create_batch() as batch_db:
        for key, _ in grouped_rows:
            (
                machine,
                ip_address,
                uuid,
                domain_name,
                vm_name,
                normalized_component_name,
                software_component_version,
                publisher,
                allocated_license,
                included_product_of,
            ) = key

            if not allocated_license:
                result['not_allocated'].append(key)
                unallocated_entries.append(key)
                continue

            if allocated_license.count(', '):
                result['more_than_one_allocated'].append(key)
            else:
                try:
                    license = License[allocated_license]
                except KeyError:
                    result['not_valid'].append(key)
                    continue

                name, edition = license.value

                machine_info = {
                    'domain_name': domain_name,
                    'ip_address': ip_address,
                    'name': machine,
                    'uuid': uuid,
                    'vm_name': vm_name,
                }

                filters = {key: value if value != '' else None for key, value in machine_info.items()}

                machines = list(
                    db.filter_iter(
                        infrastructure.ConsolidatedAbstractMachine,
                        **filters,
                        **{path_to_software_product: True},
                    ),
                )
                machines_with_software_products = [
                    (
                        machine,
                        db.get_related(
                            machine,
                            path_to_software_product,
                            name=normalized_component_name,
                            version=software_component_version if software_component_version != '' else None,
                        ),
                    )
                    for machine in machines
                ]
                machines_with_software_products = [
                    (machine, software_products)
                    for machine, software_products in machines_with_software_products
                    if software_products
                ]
                if len(machines_with_software_products) == 1:
                    machine, software_products = machines_with_software_products[0]
                elif not machines_with_software_products and len(machines) == 1:
                    result['software_products_not_found'].append(key)
                    continue
                else:
                    filter_key = frozenset(filters.items())
                    if filter_key not in seen_filters:
                        invalid_filters.append(filters)
                        seen_filters.add(filter_key)
                    continue

                # To speed up error processing, skip processing of valid licenses if there are already invalid filters found
                if invalid_filters:
                    continue

                licensable_product = products.SoftwareProduct(
                    name=name,
                    publisher=publisher,
                    edition=edition,
                    internal_note='Saved from Middleware Configuration sheet in uploaded fmw_details report',
                    customer_note='Saved from Middleware Configuration sheet in uploaded fmw_details report',
                    _reliability=90,
                )

                try:
                    including_products = (
                        [
                            License[including_product.strip()].value
                            for including_product in included_product_of.split(',')
                        ]
                        if included_product_of
                        else []
                    )
                except KeyError:
                    result['including_products_not_valid'].append(key)
                    continue

                batch_db.save(licensable_product)
                for software_product in software_products:
                    batch_db.save_relation(licensable_product, relations.Covers(), software_product)

                for product_name, product_edition in including_products:
                    including_product = products.SoftwareProduct(
                        name=product_name,
                        edition=product_edition,
                        internal_note='Saved from Middleware Configuration sheet in uploaded fmw_details report',
                        customer_note='Saved from Middleware Configuration sheet in uploaded fmw_details report',
                        _reliability=90,
                    )
                    batch_db.save_relation(including_product, relations.Covers(), licensable_product)

                batch_db.save_relation(licensable_product, relations.BelongsTo(), machine)

                result['saved'].append(key)

    if invalid_filters:
        raise KeyError(
            f'Machines with the following filters not found or multiple found while processing license allocation: {invalid_filters}',
        )

    output_filename = generate_license_status_csv(result)

    counts = {status: len(licenses) for status, licenses in result.items()}

    return counts, f'/download/output/file~{output_filename}'
