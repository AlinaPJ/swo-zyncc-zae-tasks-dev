# %%

from zae_data_models import licensing, relations

from taskrunner.test.factories import licensing_factories
from taskrunner.test.utils import ArangoZaeTestCase

from licensing.metrics import MetricCategory
from licensing.quantifiers import Quantifier
from licensing.reports import required_licenses


class TestRequiredLicenses(ArangoZaeTestCase):
    def test_group_by_product(self):
        with self.subTest('group_by_product returns an empty dict when no RequiredLicenses exist'):
            self.assertEqual({}, required_licenses.group_by_product())

        required_license_models = [
            licensing_factories.RequiredLicenseFactory(
                publisher='publisher',
                name='database',
                edition='standard',
                grouper='host machine',
                level=licensing.QuantificationLevel.VCENTER,
                quantifier=Quantifier.PROC_SE.name,
                quantity=3,
            ),
            licensing_factories.RequiredLicenseFactory(
                publisher='publisher',
                name='database',
                edition='standard',
                grouper='host machine',
                level=licensing.QuantificationLevel.VCENTER,
                quantifier=Quantifier.NUP_PROC_25.name,
                quantity=3,
            ),
        ]

        # Link only the PROC license to a consumption record; the NUP has none and is filtered out.
        consumption = licensing_factories.ConsumptionFactory()
        self.db.save_relation(consumption, relations.Covers(), required_license_models[0])

        grouped_required_licenses = {
            ('database', 'standard', 'host machine'): {
                MetricCategory.NUP: None,
                MetricCategory.PROC: licensing.RequiredLicense(
                    _id=required_license_models[0]._id,
                    chosen_metric=required_license_models[0].chosen_metric,
                    edition='standard',
                    grouper='host machine',
                    level=licensing.QuantificationLevel.VCENTER,
                    name='database',
                    publisher='publisher',
                    quantifier=Quantifier.PROC_SE.name,
                    quantity=3.0,
                ),
                'allocated_metric': MetricCategory.PROC,
            },
        }

        with self.subTest('group_by_product returns valid results for required_license_models at vCenter level'):
            self.assertEqual(grouped_required_licenses, required_licenses.group_by_product())

        for required_license in required_license_models:
            self.db.update(required_license._id, {'level': licensing.QuantificationLevel.CLUSTER})

        grouped_required_licenses = {
            ('database', 'standard', 'host machine'): {
                MetricCategory.NUP: None,
                MetricCategory.PROC: licensing.RequiredLicense(
                    _id=required_license_models[0]._id,
                    chosen_metric=required_license_models[0].chosen_metric,
                    edition='standard',
                    grouper='host machine',
                    level=licensing.QuantificationLevel.CLUSTER,
                    name='database',
                    publisher='publisher',
                    quantifier=Quantifier.PROC_SE.name,
                    quantity=3.0,
                ),
                'allocated_metric': MetricCategory.PROC,
            },
        }

        with self.subTest('group_by_product returns valid results for required_license_models at Cluster level'):
            self.assertEqual(
                grouped_required_licenses,
                required_licenses.group_by_product(level=licensing.QuantificationLevel.CLUSTER),
            )

        # Both duplicate NUP licenses must have consumption records to pass the filter and reach the duplicate check.
        rl_nup_1 = licensing_factories.RequiredLicenseFactory(
            publisher='publisher',
            name='database',
            edition='standard',
            grouper='host machine',
            level=licensing.QuantificationLevel.VCENTER,
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=3,
        )
        rl_nup_2 = licensing_factories.RequiredLicenseFactory(
            publisher='publisher',
            name='database',
            edition='standard',
            grouper='host machine',
            level=licensing.QuantificationLevel.VCENTER,
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=3,
        )
        for rl in (rl_nup_1, rl_nup_2):
            self.db.save_relation(licensing_factories.ConsumptionFactory(), relations.Covers(), rl)

        with self.subTest(
            'group_by_product raises an Error when it attempts to group 2 NUP quantifiers to one product',
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"A required_license with the attributes \('database', 'standard', 'host machine'\) already has the NUP quantifier assigned to it\.",
            ):
                required_licenses.group_by_product()
