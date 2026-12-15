# %%
"""Report for comparing entitlements and allocated required licenses and possible financial exposure.

All allocations (relations.Consumes) are shown in a row with the allocated quantity used both for "License Entitlement"
and "Deployment Details"
If there are remaining required licenses which are not covered by entitlements they are shown in an extra row with a
"Quantity" of 0 for "License Entitlement" and empty fields for "Metric" and "License Level".
Additionally, all EntitlementSummaries with an active license and support status which are not fully
allocated to any required licenses are also shown.
The difference between the entitlements quantity and the consumed quantities is calculated.
If this difference is negative it is considered as non-compliance and the financial exposure is calculated.

The report contains two different sheets; 'Software Compliance Overview' and 'SCO - Business Units'.
The 'SCO - Business Units' sheet has one additional grouping by the required license business units.

Subtotals are also calculated in this report. In the first sheet a subtotal for all lines is calculated,
for the sheet grouped by business units the subtotal is calculated per business unit.

"""

import math

from contextlib import suppress
from functools import partial
from itertools import groupby

from first import first
from zae_data_models import entitlements, licensing

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import CellVariant, ExcelReport, ReportField, ReportGroup

from licensing.metrics import EntitlementMetric, MetricCategory, get_metric_from_entitlement
from licensing.quantifiers import get_quantifier
from shared import consolidated_paths as paths
from shared.business_units import get_business_unit_values, join_business_units

# %%
INPUT = ['generate_reports']
OUTPUT = ['file~6_software_compliance_overview.xlsx', 'sco_report', 'sco_bu_report']

# %%
#: Discount on (sub-)total based on license and support value in USD
DISCOUNTS = {
    5_000: 0,
    10_000: 0,
    25_000: 0,
    50_000: 0.05,
    100_000: 0.1,
    250_000: 0.15,
    1_000_000: 0.2,
    2_500_000: 0.25,
    5_000_000: 0.25,
    math.inf: 0.25,
}

# Only get PROC and NUP entitlements
VALID_METRICS = [
    MetricCategory.PROC.value,
    MetricCategory.NUP.value,
    *[m.full_name for m in EntitlementMetric],
]

# %%
path_to_tag = paths.ConsolidatedRequiredLicense.to_tag
path_to_required_license = paths.ConsolidatedConsumption.to_required_license
path_to_entitlement = paths.ConsolidatedConsumption.to_entitlement


def determine_discount(value):
    """Find where a given value fits in a range in the discounts lookup table.

    Given a table where the keys are the upper boundaries (inclusive) of value ranges,
    expressed in USD, find the range which contains the given value.

    The lookup table needs to be ordered from lowest to highest value ranges.

    Args:
        value: total license and support value.

    Returns:
        Discount for the price range for the given value as a fraction.
        A discount of 10% would be returned as `0.1`.

    """
    for upper_boundary_inclusive, discount in DISCOUNTS.items():
        if value <= upper_boundary_inclusive:
            return discount


def key_attribute(item, field, default=''):
    """This is a keyfunction for sorting and grouping based on value of one of the dictionary items."""
    value = item.get(field, default)
    if value is None:
        return default
    else:
        return value


def group_items(items, group_key):
    key_function = partial(key_attribute, field=group_key)
    return groupby(sorted(items, key=key_function), key=key_function)


def line_item_key(line_item):
    """This is a keyfunction for sorting and grouping the line_items.

    It returns a tuple of the entitlement metric, the required license metric and whether there is non-compliance.
    If the entitlement metric is not present the required license metric is used as fallback as lines without
    entitlement metrics should be grouped based on their required license metric.
    """
    required_license_metric = line_item.get('required_license_metric', '')
    entitlement_metric = line_item.get('entitlement_metric', required_license_metric)

    return (
        entitlement_metric,
        required_license_metric,
    )


def get_consumptions_by_entitlement(level=licensing.QuantificationLevel.VCENTER):
    """Get all consumptions belonging to a specified level and then group them by entitlement ID.

    Args:
        level: The quantification level to filter the consumptions by. Defaults to vCenter level.

    Returns:
        dict: A dictionary where the keys are entitlement IDs and the values are sets of consumptions.
    """
    consumptions_by_entitlement = {}

    consumptions = db.filter(
        licensing.Consumption,
        select_related=[path_to_required_license, path_to_entitlement],
        **{paths.ConsolidatedConsumption.to_required_license_level: level},
        **{paths.ConsolidatedConsumption.to_entitlement_metric_extended_in: VALID_METRICS},
    )

    for consumption in consumptions:
        entitlement_id = consumption._related[path_to_entitlement][0]._id

        consumptions_by_entitlement.setdefault(entitlement_id, set()).add(consumption)

    return consumptions_by_entitlement


# %%
class SoftwareComplianceOverviewReport:
    def __init__(self, sheet_type, quantifications=None):
        self.sheet_type = sheet_type

        if self.sheet_type not in ['Software Compliance Overview', 'SCO - Business Units']:
            raise ValueError(f'Unsupported value {self.sheet_type} for sheet type')

    def get_subtotal_line(self, description, license_value, support_value):
        data = [
            ReportGroup(
                'Oracle Software Entitlements',
                ReportField('Product Group', value=description, variant=CellVariant.BAD),
            ),
            ReportGroup(
                'Financial Exposure Value',
                ReportField('List License (USD)', value=license_value, variant=CellVariant.BAD),
                ReportField('List Support (USD)', value=support_value, variant=CellVariant.BAD),
            ),
        ]
        return {'data': data}

    def get_subtotal_lines(self):
        subtotal_lines = []
        discount = determine_discount(self.license_subtotal + self.support_subtotal)
        license_discount = self.license_subtotal * discount
        support_discount = self.support_subtotal * discount
        license_net = self.license_subtotal - license_discount
        support_net = self.support_subtotal - support_discount

        subtotal_lines = [
            self.get_subtotal_line(
                'Total List Values',
                self.license_subtotal,
                self.support_subtotal,
            ),
            self.get_subtotal_line(
                f'E-Business Discount {int(discount * 100)}%',
                license_discount,
                support_discount,
            ),
            self.get_subtotal_line(
                'Total Net Values',
                license_net,
                support_net,
            ),
        ]

        return subtotal_lines

    def get_all_business_units_in_consumptions(self, consumptions):
        business_units = set()
        for consumption in consumptions:
            tags = db.get_related(
                consumption,
                paths.ConsolidatedConsumption.to_tag_via_required_license,
            )

            business_units.update(get_business_unit_values(tags))

        return join_business_units(business_units)

    def get_line_items(
        self,
        level: licensing.QuantificationLevel = licensing.QuantificationLevel.VCENTER,
        is_bu_sheet=False,
    ):
        """Retrieve all required licenses and those entitlements which are not fully allocated to these.

        Find all RequiredLicenses, for each of these get the related entitlements.
        """
        consumptions_by_entitlement = get_consumptions_by_entitlement(level)

        # Get all active PROC and NUP entitlements with a quantity greater than 0.
        active_entitlements = db.filter(
            licensing.EntitlementSummary,
            license_status='active',
            support_status='active',
            quantity__gt=0,
            metric_extended__in=VALID_METRICS,
        )

        # Find active entitlements which are not consumed.
        unconsumed_active_entitlements = [
            entitlement for entitlement in active_entitlements if entitlement._id not in consumptions_by_entitlement
        ]
        entitlement_lookup = {entitlement._id: entitlement for entitlement in db.all(licensing.EntitlementSummary)}

        # For each required_license get the allocated entitlements as individual lines.
        # Plus the remainder of required_license without allocated entitlements (if any) as an extra line
        line_items = []

        for entitlement_id, consumptions in consumptions_by_entitlement.items():
            entitlement = entitlement_lookup[entitlement_id]

            if is_bu_sheet:
                consumptions_by_business_unit = self.get_consumptions_by_business_unit(consumptions)
                # Create line items for each business unit
                for business_unit, business_unit_consumptions in consumptions_by_business_unit.items():
                    line_item = self.annotate_entitlement(entitlement)
                    aggregate_required_license_quantity = 0
                    annotated_required_license = None
                    for consumption, required_license in business_unit_consumptions:
                        if not annotated_required_license:
                            annotated_required_license = self.annotate_required_license(required_license)
                            line_item['business_unit'] = business_unit
                            line_item['required_license'] = annotated_required_license.get('required_license')
                            line_item['required_license_metric'] = line_item.get('entitlement_metric')

                        aggregate_required_license_quantity += consumption.covered_required_quantity
                    line_item['required_license_quantity'] = aggregate_required_license_quantity
                    line_items.append(line_item)
            else:
                for consumption in consumptions:
                    required_license = db.get_one_related(
                        consumption,
                        path_to_required_license,
                        select_related=[path_to_tag],
                    )
                    line_item = self.annotate_entitlement(entitlement)
                    annotated_required_license = self.annotate_required_license(required_license)

                    line_item['required_license'] = annotated_required_license.get('required_license')
                    line_item['required_license_metric'] = line_item.get('entitlement_metric')
                    line_item['required_license_quantity'] = consumption.total_allocated_entitled_quantity
                    line_items.append(line_item)
        for entitlement in unconsumed_active_entitlements:
            line_item = self.annotate_entitlement(entitlement)
            line_item['required_license_quantity'] = 0
            line_item['required_license_metric'] = line_item.get('entitlement_metric')
            line_items.append(line_item)

        return line_items

    def get_consumptions_by_business_unit(self, consumptions):
        """Group consumptions by business unit.

        Args:
            consumptions: Set of consumption objects to group

        Returns:
            Dictionary mapping business units to lists of (consumption, required_license) tuples
        """
        consumptions_by_business_unit = {}

        for consumption in consumptions:
            required_license = db.get_one_related(
                consumption,
                path_to_required_license,
                select_related=[path_to_tag],
            )

            tags = db.get_related(
                consumption,
                paths.ConsolidatedConsumption.to_tag_via_required_license,
            )

            business_unit = join_business_units(get_business_unit_values(tags))

            if business_unit not in consumptions_by_business_unit:
                consumptions_by_business_unit[business_unit] = []

            consumptions_by_business_unit[business_unit].append((consumption, required_license))

        return consumptions_by_business_unit

    def get_rows_per_business_unit(self, line_items):
        return [
            {
                'data': [
                    ReportField('Business Unit', value=business_unit),
                ],
                'children': self.get_rows_per_product_group(item_group),
            }
            for business_unit, item_group in group_items(line_items, 'business_unit')
        ]

    def get_rows_per_product_group(self, line_items):
        self.license_subtotal = 0
        self.support_subtotal = 0

        lines = [
            {
                'data': [
                    ReportGroup(
                        'Oracle Software Entitlements',
                        ReportField('Product Group', value=product_group),
                    ),
                ],
                'children': self.get_rows_per_product_category(item_group),
            }
            for product_group, item_group in group_items(line_items, 'product_group')
        ]

        if lines:
            lines.extend(self.get_subtotal_lines())

        return lines

    def get_rows_per_product_category(self, line_items):
        return [
            {
                'data': [
                    ReportGroup(
                        'Oracle Software Entitlements',
                        ReportField('Category', value=product_category),
                    ),
                ],
                'children': self.get_rows_per_product_name(item_group),
            }
            for product_category, item_group in group_items(line_items, 'product_category')
        ]

    def get_rows_per_product_name(self, line_items):
        return [
            {
                'data': [
                    ReportGroup(
                        'Oracle Software Entitlements',
                        ReportField('Product Name', value=product_name),
                    ),
                ],
                'children': self.get_rows(item_group),
            }
            for product_name, item_group in group_items(line_items, 'product_name')
        ]

    def get_rows(self, line_items):
        lines = []

        # Group line_items by entitlement metric and level, RequiredLicense metric, and Surplus OR Non-Compliance
        grouped_line_items = groupby(sorted(line_items, key=line_item_key), key=line_item_key)

        for _, item_group in grouped_line_items:
            items = list(item_group)
            line_item = first(items)

            # Track unique entitlements
            seen_entitlements = set()
            entitlement_quantity = 0
            required_license_quantity = 0

            # Sum quantities only for unique entitlements
            for item in items:
                entitlement = item.get('entitlement')
                if entitlement and entitlement not in seen_entitlements:
                    seen_entitlements.add(entitlement)
                    entitlement_quantity += item.get('entitlement_quantity', 0)
                    required_license_quantity += item.get('required_license_quantity', 0)

            difference_quantity = entitlement_quantity - required_license_quantity

            license_price_field = line_item.get('pricelist_license_price')
            support_price_field = line_item.get('pricelist_support_price')

            license_list = None
            support_list = None

            surplus_licenses = 0
            non_compliance = 0

            price_list = self.get_price_list_for_product(line_item)
            license_variant = CellVariant.NORMAL
            support_variant = CellVariant.NORMAL

            if difference_quantity > 0:
                # Entitled to more than consumed, there is a surplus of licenses
                surplus_licenses = difference_quantity
            elif difference_quantity < 0:
                # Entitled to less than consumed, there is a non-compliance
                non_compliance = abs(difference_quantity)
                if getattr(price_list, license_price_field, None) is None:
                    license_variant = CellVariant.MISSING
                else:
                    license_list = non_compliance * getattr(price_list, license_price_field)
                    self.license_subtotal += license_list

                if getattr(price_list, support_price_field, None) is None:
                    support_variant = CellVariant.MISSING
                else:
                    support_list = non_compliance * getattr(price_list, support_price_field)
                    self.support_subtotal += support_list

            lines.append(
                {
                    'data': [
                        ReportGroup(
                            'License Entitlement',
                            ReportField('Quantity', value=entitlement_quantity),
                            ReportField('Metric', value=line_item.get('entitlement_metric')),
                            ReportField('License Level', value=line_item.get('level')),
                        ),
                        ReportGroup(
                            'Pricing',
                            ReportField(
                                'License List Value (USD)',
                                price_list,
                                license_price_field,
                                variant=license_variant,
                            ),
                            ReportField(
                                'Support List Value (USD)',
                                price_list,
                                support_price_field,
                                variant=support_variant,
                            ),
                        ),
                        ReportGroup(
                            'Deployment Details',
                            ReportField('Quantity', value=required_license_quantity),
                            ReportField('Metric', value=line_item.get('required_license_metric')),
                        ),
                        ReportGroup(
                            'Entitlement vs Deployment',
                            ReportField('Non-Compliance', value=non_compliance),
                            ReportField('Surplus Licenses', value=surplus_licenses),
                        ),
                        ReportGroup(
                            'Financial Exposure Value',
                            ReportField('List License (USD)', value=license_list, variant=license_variant),
                            ReportField('List Support (USD)', value=support_list, variant=support_variant),
                        ),
                    ],
                },
            )

        return lines

    def get_price_list_for_product(self, line_item):
        product = {
            'product_group': line_item.get('product_group').lower(),
            'category': line_item.get('product_category').lower(),
            'product_name': line_item.get('product_name').lower(),
        }
        with suppress(ObjectDoesNotExist):
            return db.get(entitlements.ConsolidatedPriceList, **product)

    def annotate_required_license(self, required_license):
        """Get all related fields for a given RequiredLicense.

        Args:
            required_license (licensing.RequiredLicense): The RequiredLicense to be annotated.

        Returns:
            A dictionary with the original required license and additional mapped and calculated values.

        """
        metric_type = get_quantifier(required_license.quantifier)
        if metric_type and metric_type.category in [MetricCategory.PROC, MetricCategory.NUP]:
            metric_category = metric_type.category.name.lower()
            metric = metric_type.category.value
            pricelist_license_price = f'license_list_value_usd_{metric_category}'
            pricelist_support_price = f'support_list_value_usd_{metric_category}'
        else:
            metric_category = ''
            metric = metric_type.category.value if metric_type else ''
            pricelist_license_price = ''
            pricelist_support_price = ''

        return {
            'required_license': required_license,
            'required_license_quantity': required_license.quantity,
            'required_license_metric': metric,
            'pricelist_license_price': pricelist_license_price,
            'pricelist_support_price': pricelist_support_price,
        }

    def annotate_entitlement(self, entitlement):
        """Get all related fields for a given entitlement.

        Args:
            entitlement (licensing.EntitlementSummary): The EntitlementSummary to be annotated.

        Returns:
            A dictionary with the original entitlement and additional calculated values.
            Some keys match those for the annotated required_license so they can easily be grouped.

        """
        metric_type = get_metric_from_entitlement(entitlement.metric_extended)

        metric = metric_type.full_name if metric_type else ''
        pricelist_license_price = f'license_list_value_usd_{metric_type.category.name.lower()}' if metric_type else ''
        pricelist_support_price = f'support_list_value_usd_{metric_type.category.name.lower()}' if metric_type else ''

        return {
            'entitlement': entitlement,
            'entitlement_metric': metric,
            'entitlement_quantity': entitlement.quantity,
            'product_name': entitlement.product_name.title(),
            'product_category': entitlement.product_category.title(),
            'product_group': entitlement.product_group.title(),
            'pricelist_license_price': pricelist_license_price,
            'pricelist_support_price': pricelist_support_price,
            'level': entitlement.level,
        }

    def get_report(self, level: licensing.QuantificationLevel = licensing.QuantificationLevel.VCENTER):
        """Main function which generates all relevant lines for the Software Complicance Overview Report.

        Returns:
            dict: dictionary with data, header, and column groups required to generate the report.

        """
        header = [
            ReportField('Business Unit'),
            ReportGroup(
                'Oracle Software Entitlements',
                ReportField('Product Group'),
                ReportField('Category'),
                ReportField('Product Name'),
            ),
            ReportGroup(
                'License Entitlement',
                ReportField('Quantity'),
                ReportField('Metric'),
                ReportField('License Level'),
            ),
            ReportGroup(
                'Pricing',
                ReportField('License List Value (USD)'),
                ReportField('Support List Value (USD)'),
            ),
            ReportGroup(
                'Deployment Details',
                ReportField('Quantity'),
                ReportField('Metric'),
            ),
            ReportGroup(
                'Entitlement vs Deployment',
                ReportField('Non-Compliance'),
                ReportField('Surplus Licenses'),
            ),
            ReportGroup(
                'Financial Exposure Value',
                ReportField('List License (USD)'),
                ReportField('List Support (USD)'),
            ),
        ]

        if self.sheet_type == 'Software Compliance Overview':
            lines = self.get_rows_per_product_group(self.get_line_items(level))
            header = header[1:]
        elif self.sheet_type == 'SCO - Business Units':
            lines = self.get_rows_per_business_unit(self.get_line_items(level, is_bu_sheet=True))

        column_groups = None

        return {'data': lines, 'header': header, 'column_groups': column_groups}


# %%
def generate_software_report():
    with ExcelReport('6_software_compliance_overview.xlsx', use_defaults=True) as report:
        sco_report = SoftwareComplianceOverviewReport(sheet_type='Software Compliance Overview').get_report()
        report.add_styled_nested_data_sheet(
            **sco_report,
            name='Software Compliance Overview',
            export_parquet=True,
        )

        sco_bu_report = SoftwareComplianceOverviewReport(sheet_type='SCO - Business Units').get_report()
        report.add_styled_nested_data_sheet(
            **sco_bu_report,
            name='SCO - Business Units',
            export_parquet=True,
        )

    return sco_report, sco_bu_report


# %%
def run(*args):
    sco_report, sco_bu_report = generate_software_report()
    return {'file~6_software_compliance_overview.xlsx': True, 'sco_report': sco_report, 'sco_bu_report': sco_bu_report}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
