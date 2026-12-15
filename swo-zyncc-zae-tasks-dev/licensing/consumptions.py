# %%
import math

from functools import partial
from itertools import groupby
from operator import attrgetter

from first import first
from zae_data_models import licensing, relations

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from licensing.mappings import ENTITLEMENT_MAPPING
from licensing.metrics import get_metric_from_entitlement
from licensing.quantifiers import Quantifier

# %%
INPUT = ['entitlement_summary', 'quantifications']
OUTPUT = ['consumptions']


# %%
def key_attributes(model, fields, default=''):
    """Keyfunction for sorting and grouping based on a set of fields of the objects.

    Args:
        model: a model from which to get field values.
        fields: list of field names in to get from the model.
        default: value to use instead of any value which is None.

    Returns:
        tuple of values for the provided list of fields.

    """
    values = (getattr(model, field, default) for field in fields)
    return tuple(default if value is None else value.lower() for value in values)


# %%
def run(*args):
    # For now, only allocate the PROC required_licenses
    required_licenses = db.filter_iter(
        licensing.RequiredLicense,
        quantifier__in=(
            Quantifier.PROC.name,
            Quantifier.PROC_SE.name,
            Quantifier.PROC_SE_12.name,
        ),
    )
    placeholder_entitlement_summaries = db.filter(
        licensing.EntitlementSummary,
        license_status='active',
        support_status='active',
        level='full use',
        quantity=0,
    )

    required_license_keyfunc = attrgetter('publisher', 'name', 'edition')
    entitlement_grouper = partial(key_attributes, fields=('product_group', 'product_category', 'product_name'))

    grouped_placeholder_entitlement_summaries = groupby(
        sorted(placeholder_entitlement_summaries, key=entitlement_grouper),
        key=entitlement_grouper,
    )
    placeholder_entitlements_by_key = {key: first(group) for key, group in grouped_placeholder_entitlement_summaries}

    counts = {
        'found': 0,
        'unmapped': 0,
        'not_found': 0,
    }

    result = {
        'unmapped': set(),
        'not_found': set(),
    }

    total_quantity_mapping = {}
    updated_consumptions = []

    with db.create_batch() as batch_db:
        for required_license in required_licenses:
            try:
                mapped_required_license = ENTITLEMENT_MAPPING[required_license_keyfunc(required_license)]
            except KeyError:
                counts['unmapped'] += 1
                result['unmapped'].add(required_license_keyfunc(required_license))
                continue

            key = entitlement_grouper(mapped_required_license)
            entitlement_summary = placeholder_entitlements_by_key.get(key)

            if not entitlement_summary:
                counts['not_found'] += 1
                result['not_found'].add(key)
                continue

            entitlement_summary_category = get_metric_from_entitlement(entitlement_summary.metric_extended).category

            if not entitlement_summary_category:
                continue

            consumption = licensing.Consumption(
                covered_required_quantity=math.ceil(required_license.quantity),
            )

            total_quantity_key = (
                mapped_required_license,
                entitlement_summary,
                required_license.level,
                required_license.quantifier,
            )
            total_quantity_mapping[total_quantity_key] = [
                *total_quantity_mapping.get(total_quantity_key, []),
                consumption,
            ]

            batch_db.save(consumption)
            batch_db.save_relation(entitlement_summary, relations.Covers(), consumption)
            batch_db.save_relation(consumption, relations.Covers(), required_license)
            counts['found'] += 1

    for consumptions in total_quantity_mapping.values():
        total_quantity = sum(consumption.covered_required_quantity for consumption in consumptions)
        for consumption in consumptions:
            consumption.total_allocated_entitled_quantity = total_quantity
        updated_consumptions += consumptions

    db.bulk_update(updated_consumptions)

    if counts['unmapped'] or counts['not_found']:
        report_result(
            status=Impact.WARNING,
            count=counts['unmapped'] + counts['not_found'],
            message=(
                f'Found matching entitlements for {counts["found"]} required licenses.'
                f' Could not map {counts["unmapped"]} required licenses,'
                f' and could not find matching provided entitlements in {counts["not_found"]} cases.'
            ),
        )
    else:
        report_result(
            status=Impact.SUCCESS,
            count=counts['found'],
            message='Found matching entitlements for all required licensess.',
        )

    return {'consumptions': result}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
