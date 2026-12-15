# %%
import math

from itertools import groupby
from operator import itemgetter

from zae_data_models import licensing, products

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.reporting import ExcelReport, ReportField
from taskrunner.util import report_result

from identification.reports.software_deployment_details import get_quantity_formula
from licensing.metrics import MetricCategory, get_metric
from licensing.quantifiers import get_quantifier
from licensing.reports.required_licenses import (
    PRODUCT_CATEGORIZATION,
    get_licensable_unit_identifier,
    get_number_of_instances,
    group_by_product,
)
from shared import consolidated_paths as paths
from shared.business_units import get_business_unit_values, join_business_units

# %%
INPUT = ['quantifications', 'generate_reports']
OUTPUT = ['file~7_business_units_overview.xlsx']

# %%
path_to_tag = paths.ConsolidatedRequiredLicense.to_tag


# %%
def get_annotated_required_licenses(licenses_by_product):
    """Convert licenses results to include business unit information.

    Args:
        licenses_by_product: RequiredLicenses grouped by product.

    Returns:
        list of required_licenses annotated with a business unit if available.
        product and licensable unit information is formatted to be directly
        usable as value for a ReportField. No longer has the total quantity for a
        product, since the components are separated by business unit.

    """
    compact_required_licenses = []

    for (product_name, edition, grouper), product in licenses_by_product.items():
        allocated_metric = product['allocated_metric']
        required_license = product[allocated_metric]

        # Support: Just use NUP if PROC doesn't exist
        if not required_license and product[MetricCategory.NUP]:
            required_license = product[MetricCategory.NUP]

        publisher = required_license.publisher
        metric = required_license.chosen_metric

        # Same machines as the Software Compliance Overview: those of the products the required license quantifies
        business_units = get_business_unit_values(db.get_related(required_license, path_to_tag))

        compact_required_licenses.append(
            {
                'business_unit': join_business_units(business_units),
                'product_info': {
                    'publisher': publisher.title() if publisher else '',
                    'name': product_name.title() if product_name else '',
                    'edition': edition.title() if edition else 'n/a',
                    'product_publisher': publisher or '',
                    'product_name': product_name or '',
                    'product_edition': edition or None,
                    # Default the version to 'all' since it is not saved to the RequiredLicense
                    'version': 'all',
                    'quantifier': get_quantifier(required_license.quantifier).category.value,
                },
                'metric': metric,
                'key': grouper,
                'quantity': required_license.quantity,
                'licensable_unit': get_licensable_unit_identifier(metric, grouper),
                'licensable_unit_type': get_metric(metric).full_name,
                'technology': get_metric(metric).technology.value,
            },
        )

    return compact_required_licenses


# %%
def group_required_license_components(components):
    """Group components based on metric and get the number of instances."""
    path_from_lu_to_product = paths.LicensableUnit.to_product_via_abstract_machine

    for component in components:
        # get the related licensable units for this component which are linked to a machine with relevant products
        related_lus_for_machines_with_products = db.filter_iter(
            licensing.LicensableUnit,
            **{f'{component["metric"]}_grouper': component['key']},
            **{
                path_from_lu_to_product: {
                    component['product_info']['product_publisher'],
                    component['product_info']['product_name'],
                    component['product_info']['product_edition'],
                },
            },
        )

        # the number of machines is equal to the number of relevant LUs as each LU is linked to a single machine
        component['Number of Machines'] = len(related_lus_for_machines_with_products)

        component['Number of Instances'] = get_number_of_instances(related_lus_for_machines_with_products, component)

    # sort the required_license components by metric
    sort_required_license_components = sorted(components, key=itemgetter('metric'))

    # group the sorted components by metric
    return {
        metric: list(group) for metric, group in groupby(sort_required_license_components, key=itemgetter('metric'))
    }


# %%
def get_business_units_summary(annotated_required_licenses, sdd_sheet=None, sdd_column_indexes=None):
    """Create overview of products grouped by business units.

    Per product show total quantity for all machines with the same business unit.

    """
    lines = []
    for business_unit, bu_grouped_required_licenses in groupby(
        sorted(annotated_required_licenses, key=itemgetter('business_unit')),
        key=itemgetter('business_unit'),
    ):
        line = {
            'data': [
                ReportField('Business Unit', value=business_unit),
            ],
            'children': [],
        }
        for product_info, grouped_required_licenses in groupby(
            sorted(bu_grouped_required_licenses, key=sort_by_product_info),
            key=itemgetter('product_info'),
        ):
            metrics = (
                [MetricCategory.PROC.value, MetricCategory.NUP.value] if sdd_sheet else [product_info['quantifier']]
            )
            for metric in metrics:
                line['children'].append(
                    {
                        'data': [
                            ReportField('Publisher', value=product_info['publisher']),
                            ReportField(
                                'Product Category (Group)',
                                value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get('category', ''),
                            ),
                            ReportField(
                                'Product Sub-Category',
                                value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get(
                                    'sub-category',
                                    '',
                                ),
                            ),
                            ReportField('Product Name', value=product_info['name']),
                            ReportField('Version', value=product_info['version']),
                            ReportField('Edition', value=product_info['edition']),
                            ReportField(
                                'Metric',
                                value=metric,
                            ),
                            ReportField(
                                'License Quantity',
                                value=get_quantity_formula(
                                    sdd_sheet=sdd_sheet,
                                    product=products.SoftwareProduct(
                                        name=product_info['product_name'],
                                        edition=product_info['product_edition'],
                                    ),
                                    column_indexes=sdd_column_indexes,
                                    metric_category=metric,
                                    business_unit=business_unit,
                                )
                                if sdd_sheet
                                else sum(
                                    required_license['quantity'] for required_license in grouped_required_licenses
                                ),
                            ),
                        ],
                    },
                )

        lines.append(line)

    header = [
        ReportField('Business Unit'),
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Total Number of consumed licenses.'),
    ]

    descriptions = [
        'This overview shows the quantity of licenses required for each product and metric.',
        'Products are categorized by Publisher, Product Category (Group) and Product Sub-Category.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def get_business_units_by_licensable_unit_type(annotated_required_licenses):
    lines = []
    for business_unit, bu_grouped_required_licenses in groupby(
        sorted(annotated_required_licenses, key=itemgetter('business_unit')),
        key=itemgetter('business_unit'),
    ):
        line = {
            'data': [
                ReportField('Business Unit', value=business_unit),
            ],
            'children': [
                {
                    'data': [
                        ReportField('Publisher', value=product_info['publisher']),
                        ReportField(
                            'Product Category (Group)',
                            value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get('category', ''),
                        ),
                        ReportField(
                            'Product Sub-Category',
                            value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get('sub-category', ''),
                        ),
                        ReportField('Product Name', value=product_info['name']),
                        ReportField('Version', value=product_info['version']),
                        ReportField('Edition', value=product_info['edition']),
                        ReportField('Metric', value=product_info['quantifier']),
                    ],
                    'children': [
                        {
                            'data': [
                                ReportField(
                                    'License Quantity',
                                    value=sum(component['quantity'] for component in components)
                                    if all(component['quantity'] != math.inf for component in components)
                                    else 'error',
                                ),
                                ReportField(
                                    'Licensable Unit Type',
                                    value=get_metric(components_group).full_name,
                                ),
                                ReportField(
                                    'Number of Machines',
                                    value=sum(
                                        component['Number of Machines']
                                        for component in components
                                        if 'Number of Machines' in component
                                    ),
                                ),
                                ReportField(
                                    'Number of Instances',
                                    value=sum(
                                        component['Number of Instances']
                                        for component in components
                                        if 'Number of Instances' in component
                                    ),
                                ),
                            ],
                        }
                        for components_group, components in group_required_license_components(
                            list(grouped_required_licenses),
                        ).items()
                    ],
                }
                for product_info, grouped_required_licenses in groupby(
                    sorted(bu_grouped_required_licenses, key=sort_by_product_info),
                    key=itemgetter('product_info'),
                )
            ],
        }

        lines.append(line)

    header = [
        ReportField('Business Unit'),
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Total Number of consumed licenses.'),
        ReportField(
            'Licensable Unit Type',
            comment=(
                'A licensable unit is the smallest domain where a metric can be applied to calculate the license '
                'quantity. Since the same metric can be applied differently to different types of domains, the '
                'Licensable Unit Type is used to make the distinction.'
                '\n'
                '\nThis serves as an indication as to how publishers classify such domains.'
            ),
        ),
        ReportField(
            'Number of Machines',
            comment=(
                'Number of machines for this Licensable Unit Type where the product is deemed to be deployed. '
                "These can be physical or virtual, depending on what is hosting the product's components."
            ),
        ),
        ReportField(
            'Number of Instances',
            comment=(
                'Number of instances for this Licensable Unit Type where the product is deemed to be deployed.\n\n'
                'For Oracle Database products, each Oracle Database instance is counted.\n\n'
                'For multitenant databases, each pluggable database is counted separately.'
            ),
        ),
    ]

    descriptions = [
        'This overview shows the quantity of licenses required for each product and metric.',
        'Products are categorized by Publisher, Product Category (Group) and Product Sub-Category.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def get_business_units_details(annotated_required_licenses):
    """Create overview of products grouped by business units.

    Show only required_license components for which business unit is
    the same for all abstract machines within the required_license component.

    """
    lines = []
    for business_unit, bu_grouped_required_licenses in groupby(
        sorted(annotated_required_licenses, key=itemgetter('business_unit')),
        key=itemgetter('business_unit'),
    ):
        line = {
            'data': [
                ReportField('Business Unit', value=business_unit),
            ],
            'children': [
                {
                    'data': [
                        ReportField('Publisher', value=product_info['publisher']),
                        ReportField(
                            'Product Category (Group)',
                            value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get('category', ''),
                        ),
                        ReportField(
                            'Product Sub-Category',
                            value=PRODUCT_CATEGORIZATION.get(product_info['product_name'], {}).get('sub-category', ''),
                        ),
                        ReportField('Product Name', value=product_info['name']),
                        ReportField('Version', value=product_info['version']),
                        ReportField('Edition', value=product_info['edition']),
                        ReportField('Metric', value=product_info['quantifier']),
                    ],
                    'children': [
                        {
                            'data': [
                                ReportField(
                                    'License Quantity',
                                    value=(
                                        required_license['quantity']
                                        if required_license['quantity'] != math.inf
                                        else 'error'
                                    ),
                                ),
                                ReportField('Licensable Unit', value=required_license['licensable_unit']),
                                ReportField('Licensable Unit Type', value=required_license['licensable_unit_type']),
                                ReportField('Technology', value=required_license['technology']),
                            ],
                        }
                        for required_license in grouped_required_licenses
                    ],
                }
                for product_info, grouped_required_licenses in groupby(
                    sorted(bu_grouped_required_licenses, key=sort_by_product_info),
                    key=itemgetter('product_info'),
                )
            ],
        }

        lines.append(line)

    header = [
        ReportField('Business Unit'),
        ReportField('Publisher', comment='Name of the software publisher.'),
        ReportField(
            'Product Category (Group)',
            comment='Name of the product category (group) per the software publisher’s classification.',
        ),
        ReportField(
            'Product Sub-Category',
            comment='Name of the product sub-category per the software publisher’s classification.',
        ),
        ReportField(
            'Product Name',
            comment='Name of the deployed product per the software publisher’s classification.',
        ),
        ReportField('Version', comment='The version of the product that the customer is entitled to use.'),
        ReportField('Edition', comment='The edition of the product that the customer is entitled to use.'),
        ReportField(
            'Metric',
            comment='The unit of measurement used by the software publisher to determine the number of required licenses.',
        ),
        ReportField('License Quantity', comment='Number of licenses consumed for this Licensable Unit.'),
        ReportField(
            'Licensable Unit',
            comment=(
                'A licensable unit is the smallest domain where a metric can be applied to calculate the license '
                'quantity. Since the same metric can be applied differently to different types of domains, the '
                'Licensable Unit Type is used to make the distinction.'
                '\n'
                '\nThis serves as an indication as to how publishers classify such domains.'
            ),
        ),
        ReportField(
            'Licensable Unit Type',
            comment='A licensable unit is the smallest domain where a metric can be applied to calculate the license quantity.',
        ),
        ReportField('Technology', comment='Technology type of Metric used.'),
    ]

    descriptions = [
        'This overview shows the quantity of licenses required, categorized by Licensable Unit.',
        'It depicts where the licenses are deployed within the infrastructure. For further details, refer to the Licensable Unit column.',
    ]

    return {'data': lines, 'header': header, 'descriptions': descriptions}


# %%
def sort_by_product_info(required_license):
    return tuple(required_license['product_info'].values())


# %%
def generate_report():
    try:
        licenses_by_product = group_by_product()
        annotated_required_licenses = get_annotated_required_licenses(licenses_by_product)
    except RuntimeError as error:
        annotated_required_licenses = []
        report_result(
            status=Impact.WARNING,
            message=str(error),
        )

    with ExcelReport('7_business_units_overview.xlsx', use_cell_variants=False) as report:
        report.add_styled_nested_data_sheet(
            **get_business_units_summary(annotated_required_licenses),
            name='Business Units Summary',
        )
        report.add_styled_nested_data_sheet(
            **get_business_units_by_licensable_unit_type(annotated_required_licenses),
            name='Business Units by LU Type',
        )
        report.add_styled_nested_data_sheet(
            **get_business_units_details(annotated_required_licenses),
            name='Business Units Details',
            export_parquet=True,
        )


# %%
def run(*args):
    generate_report()
    return {'file~7_business_units_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
