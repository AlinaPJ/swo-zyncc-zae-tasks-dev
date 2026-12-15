# %%
from zae_data_models import entitlements, licensing, relations

from taskrunner.graphdb import db
from taskrunner.task_utils.utils import IgnorecaseLazyRegex
from taskrunner.util import report_result

from inventory.entitlements import Bi, Db, Fmw
from licensing.metrics import (
    EntitlementExtendedMetric,
    EntitlementMetric,
    MetricCategory,
    get_metric_from_entitlement,
)

# %%
INPUT = ['licensing_cleared']
OUTPUT = ['entitlement_summary']

# %%
CORE_FACTOR_REGEX = IgnorecaseLazyRegex(r'Oracle Processor Core Factor\s?Table')
ULTRA_SPARC_REGEX = IgnorecaseLazyRegex(r'Sun Ultra\s?SPARCT1')


# %%
def map_metric_definition(metric_definition, metric, use_processor_submetrics=False):
    """Based on a regex pattern return the correct string value used for Entitlements Aggregation."""
    if metric != 'processor':
        found_metric = get_metric_from_entitlement(metric)
        return found_metric.full_name if found_metric else metric

    # In some rare cases, the user may need to use processor submetrics to further differentiate the entitlements.
    if use_processor_submetrics:
        if CORE_FACTOR_REGEX.search(metric_definition):
            return EntitlementMetric.PROCESSOR1.full_name
        if ULTRA_SPARC_REGEX.search(metric_definition):
            return EntitlementMetric.PROCESSOR2.full_name
        return EntitlementMetric.PROCESSOR3.full_name
    else:
        return EntitlementExtendedMetric.PROC.full_name


# %%
def generate_entitlement_summary():
    """Generate EntitlementSummary model by grouping Entitlement models on a specific set of keys.

    Entitlement model keys used for grouping:
        - entitled_entity
        - level
        - product_category
        - product_group
        - product_name
        - term
        - metric_extended (generated using metric and metric_definition)
        - license_status
        - support_status

    Database:
        - Save EntitlementSummary model
        - Save relationship between EntitlementSummary model and related Entitlement models

    Returns:
        int: Number of EntitlementSummary models generated
    """
    entitlement_models = db.all(entitlements.ConsolidatedEntitlement)

    summaries = {}
    for entitlement in entitlement_models:
        metric_extended = map_metric_definition(entitlement.metric_definition, entitlement.metric)

        summary_key = (
            entitlement.entitled_entity,
            entitlement.level,
            entitlement.product_category,
            entitlement.product_group,
            entitlement.product_name,
            entitlement.term,
            metric_extended,
            entitlement.license_status,
            entitlement.support_status,
        )

        if summary_key in summaries:
            summaries[summary_key]['model']['quantity'] += entitlement.total_quantity
            summaries[summary_key]['related_models'].append(entitlement)
        else:
            summaries[summary_key] = {
                'model': {
                    'entitled_entity': entitlement.entitled_entity,
                    'level': entitlement.level,
                    'metric_definition': entitlement.metric_definition,
                    'metric_extended': metric_extended,
                    'migration_path': entitlement.migration_path,
                    'product_category': entitlement.product_category,
                    'product_group': entitlement.product_group,
                    'product_name': entitlement.product_name.title(),
                    'quantity': entitlement.total_quantity,
                    'term': entitlement.term,
                    'license_status': entitlement.license_status,
                    'support_status': entitlement.support_status,
                },
                'related_models': [entitlement],
            }

    summary_models = [
        (licensing.EntitlementSummary(**summary['model']), summary['related_models']) for summary in summaries.values()
    ]

    with db.create_batch() as batch_db:
        for model, related_models in summary_models:
            for related_model in related_models:
                batch_db.save_relation(model, relations.Summarizes(), related_model)

        metric_variants = [
            (MetricCategory.PROC.name, MetricCategory.PROC.value),
            (MetricCategory.NUP.name, MetricCategory.NUP.value),
            *[(m.name, m.full_name) for m in EntitlementMetric],
        ]

        # Ensure an entitlement summary exists for each known entitlement
        for entitlement_enum in (Bi, Db, Fmw):
            for entitlement in entitlement_enum:
                for metric_def, metric_ext in metric_variants:
                    entitlement_summary = licensing.EntitlementSummary(
                        product_category=entitlement.product_category,
                        product_group=entitlement.product_group,
                        product_name=entitlement.product_name,
                        quantity=0,
                        metric_definition=metric_def,
                        metric_extended=metric_ext,
                        license_status='active',
                        support_status='active',
                        level='full use',
                    )
                    db.save(entitlement_summary)

    return len(summary_models)


# %%
def run(*args):
    entitlement_summaries = generate_entitlement_summary()
    report_result(
        count=entitlement_summaries,
        message=f'{entitlement_summaries} EntitlementSummary models generated from ConsolidatedEntitlements',
    )

    return {'entitlement_summary': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
