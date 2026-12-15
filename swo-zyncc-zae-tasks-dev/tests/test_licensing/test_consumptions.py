# %%
from zae_data_models import licensing

from taskrunner.test.factories import licensing_factories
from taskrunner.test.utils import ArangoZaeTestCase

from inventory import entitlements
from licensing import consumptions
from shared import consolidated_paths as paths


class ConsumptionsTest(ArangoZaeTestCase):
    def test_consumptions(self):
        database_required_license = licensing_factories.RequiredLicenseFactory(
            publisher='oracle',
            name='database',
            edition='enterprise',
            quantity=1701,
            quantifier='PROC',
            level=licensing.QuantificationLevel.VCENTER,
        )
        more_database_required_license = licensing_factories.RequiredLicenseFactory(
            publisher='oracle',
            name='database',
            edition='enterprise',
            quantity=74656,
            quantifier='PROC',
            level=licensing.QuantificationLevel.VCENTER,
        )
        database_standard_required_license = licensing_factories.RequiredLicenseFactory(
            publisher='oracle',
            name='database',
            edition='standard',
            quantity=24,
            quantifier='PROC_SE',
            level=licensing.QuantificationLevel.VCENTER,
        )
        database_standard_12_required_license = licensing_factories.RequiredLicenseFactory(
            publisher='oracle',
            name='database',
            edition='standard 2',
            quantity=12,
            quantifier='PROC_SE_12',
            level=licensing.QuantificationLevel.VCENTER,
        )
        licensing_factories.RequiredLicenseFactory(
            publisher='oracle',
            name='partitioning',
            edition=None,
            quantity=75567,
            quantifier='PROC',
            level=licensing.QuantificationLevel.VCENTER,
        )

        licensing_factories.EntitlementSummaryFactory(
            product_group=entitlements.Db.DATABASE_ENTERPRISE_EDITION.product_group,
            product_category=entitlements.Db.DATABASE_ENTERPRISE_EDITION.product_category,
            product_name=entitlements.Db.DATABASE_ENTERPRISE_EDITION.product_name,
            license_status='active',
            support_status='active',
            level='full use',
            metric_extended='processor',
            quantity=0,
        )
        licensing_factories.EntitlementSummaryFactory(
            product_group=entitlements.Db.DATABASE_STANDARD_EDITION.product_group,
            product_category=entitlements.Db.DATABASE_STANDARD_EDITION.product_category,
            product_name=entitlements.Db.DATABASE_STANDARD_EDITION.product_name,
            license_status='active',
            support_status='active',
            level='full use',
            metric_extended='processor',
            quantity=0,
        )
        licensing_factories.EntitlementSummaryFactory(
            product_group=entitlements.Db.DATABASE_STANDARD_EDITION_2.product_group,
            product_category=entitlements.Db.DATABASE_STANDARD_EDITION_2.product_category,
            product_name=entitlements.Db.DATABASE_STANDARD_EDITION_2.product_name,
            license_status='active',
            support_status='active',
            level='full use',
            metric_extended='processor',
            quantity=0,
        )
        partitioning_entitlement = licensing_factories.EntitlementSummaryFactory(
            product_group=entitlements.Db.PARTITIONING.product_group,
            product_category=entitlements.Db.PARTITIONING.product_category,
            product_name=entitlements.Db.PARTITIONING.product_name,
            license_status='active',
            support_status='expired',
            level='full use',
            metric_extended='processor',
        )

        consumptions.run()

        consumptions_results = self.db.all(licensing.Consumption)

        with self.subTest('Validate number of Consumptions.'):
            self.assertEqual(4, len(consumptions_results))

        with self.subTest('Validate quantities on Consumptions.'):
            self.assertCountEqual(
                [
                    database_required_license.quantity,
                    more_database_required_license.quantity,
                    database_standard_required_license.quantity,
                    database_standard_12_required_license.quantity,
                ],
                [consumption.covered_required_quantity for consumption in consumptions_results],
            )

        path_to_partitioning_entitlement = paths.compose_field(
            paths.ConsolidatedConsumption.to_entitlement,
            '_id',
        )

        with self.subTest('No RequiredLicenses related to expired entitlement.'):
            # self.assertFalse(self.db.filter(relations.Covers, _from=partitioning_entitlement._id))
            self.assertFalse(
                self.db.filter(
                    licensing.Consumption,
                    **{path_to_partitioning_entitlement: partitioning_entitlement._id},
                ),
            )
