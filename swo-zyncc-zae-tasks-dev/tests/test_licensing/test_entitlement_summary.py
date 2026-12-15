# %%
from zae_data_models import licensing, relations

from taskrunner.test.factories import entitlements_factories
from taskrunner.test.utils import ArangoZaeTestCase

from inventory import entitlements
from licensing.entitlement_summary import generate_entitlement_summary, map_metric_definition
from licensing.metrics import (
    EntitlementExtendedMetric,
    EntitlementMetric,
    Metric,
)


class EntitlementSummaryTestCase(ArangoZaeTestCase):
    def test_map_metric_definition(self):
        oracle_identifier = 'Oracle Processor Core FactorTable'
        sun_identifier = 'Sun UltraSPARCT1'
        other_identifier = 'Not any of the above'

        with self.subTest('Processor1 set for oracle identifier.'):
            self.assertEqual(
                EntitlementMetric.PROCESSOR1.full_name,
                map_metric_definition(oracle_identifier, 'processor', use_processor_submetrics=True),
            )

        with self.subTest('Processor2 set for sun identifier.'):
            self.assertEqual(
                EntitlementMetric.PROCESSOR2.full_name,
                map_metric_definition(sun_identifier, 'processor', use_processor_submetrics=True),
            )

        with self.subTest('Processor3 set for other metric definitions.'):
            self.assertEqual(
                EntitlementMetric.PROCESSOR3.full_name,
                map_metric_definition(other_identifier, 'processor', use_processor_submetrics=True),
            )

        with self.subTest('Metric returned for non-processor metric.'):
            self.assertEqual(
                Metric.NUP_ASSUMED_USAGE.full_name,
                map_metric_definition(other_identifier, 'nup assumed usage'),
            )

        with self.subTest(
            'Processor1 set for oracle identifier returns default Processor when use_processor_submetrics is False.',
        ):
            self.assertEqual(
                EntitlementExtendedMetric.PROC.full_name,
                map_metric_definition(oracle_identifier, 'processor'),
            )

        with self.subTest(
            'Processor2 set for sun identifier returns default Processor when use_processor_submetrics is False.',
        ):
            self.assertEqual(
                EntitlementExtendedMetric.PROC.full_name,
                map_metric_definition(sun_identifier, 'processor'),
            )

    def test_generate_entitlement_summary(self):
        metric_variants_count = 2 + len(list(EntitlementMetric))

        # first 2 should be merged into one entitlement summary
        entitlements_factories.ConsolidatedEntitlementFactory(
            entitled_entity='entity_1',
            product_group='group_1',
            product_category='category_1',
            product_name='name_1',
            metric='processor',
            term='term_1',
            level='level_1',
            license_status='active',
            support_status='active',
        )
        entitlements_factories.ConsolidatedEntitlementFactory(
            entitled_entity='entity_1',
            product_group='group_1',
            product_category='category_1',
            product_name='name_1',
            metric='processor',
            term='term_1',
            level='level_1',
            license_status='active',
            support_status='active',
        )
        entitlements_factories.ConsolidatedEntitlementFactory(
            entitled_entity='entity_2',
            product_group='group_2',
            product_category='category_2',
            product_name='name_2',
            metric='10 nup per processor',
            term='term_2',
            level='level_2',
            license_status='active',
            support_status='active',
        )

        generate_entitlement_summary()
        entitlement_summaries = self.db.filter(licensing.EntitlementSummary, entitled_entity__ne=None)
        summarizes = self.db.all(relations.Summarizes)

        with self.subTest('Validate number of EntitlementSummaries created.'):
            self.assertEqual(2, len(entitlement_summaries))

        with self.subTest('Validate number of relations from EntitlementSummary to ConsolidatedEntitlements.'):
            self.assertEqual(3, len(summarizes))

        base_entitlements_count = metric_variants_count * (
            len(entitlements.Db) + len(entitlements.Fmw) + len(entitlements.Bi)
        )
        base_entitlement_summaries = self.db.filter(licensing.EntitlementSummary, entitled_entity=None)

        with self.subTest('Validate number of base entitlement summaries.'):
            self.assertEqual(base_entitlements_count, len(base_entitlement_summaries))
