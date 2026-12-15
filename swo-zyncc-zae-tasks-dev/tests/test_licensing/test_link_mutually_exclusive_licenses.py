from zae_data_models import licensing, relations

from taskrunner.test.factories import licensing_factories
from taskrunner.test.utils import ArangoZaeTestCase

from licensing import link_mutually_exclusive_licenses
from licensing.metrics import Metric
from licensing.quantifiers import Quantifier


class TestLinkMutuallyExclusiveLicenses(ArangoZaeTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.default_license_args = {
            'name': 'database',
            'publisher': 'oracle',
            'edition': 'enterprise',
            'grouper': 'server/1',
            'chosen_metric': Metric.PHYSICAL_MACHINE_HOST.name,
            'level': licensing.QuantificationLevel.CLUSTER,
        }

    def create_license(self, **kwargs) -> None:
        """Helper to create a license with default values that can be overridden."""
        args = self.default_license_args.copy()
        args.update(kwargs)
        licensing_factories.RequiredLicenseFactory(**args)

    def assert_exclusions(self, expected_count: int, message: str) -> None:
        """Run the task and verify exclusion relationships."""
        result = link_mutually_exclusive_licenses.run()['exclusions_created']

        with self.subTest(message):
            self.assertEqual(expected_count, result)
            exclusions = self.db.all_iter(relations.Excludes)
            self.assertEqual(expected_count, len(list(exclusions)))

    def test_link_mutually_exclusive_licenses_basic(self) -> None:
        """Test basic functionality of linking mutually exclusive licenses."""
        # same product with both NUP and PROC licenses
        self.create_license(
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=25,
        )

        self.create_license(
            quantifier=Quantifier.PROC.name,
            quantity=8,
        )

        self.assert_exclusions(2, 'Should create exclusion relationships')

    def test_link_mutually_exclusive_licenses_different_products(self) -> None:
        """Test that different products don't create exclusions."""
        self.create_license(
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=25,
        )

        self.create_license(
            name='partioning',  # Different product
            quantifier=Quantifier.PROC.name,
            quantity=8,
        )

        self.assert_exclusions(0, 'No exclusions for different products')

    def test_link_mutually_exclusive_licenses_skip_zero_quantity(self) -> None:
        """Test that licenses with zero quantity are skipped."""
        self.create_license(
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=0,  # Zero quantity
        )

        self.create_license(
            quantifier=Quantifier.PROC.name,
            quantity=8,
        )

        self.assert_exclusions(0, 'Skips licenses with zero quantity')

    def test_link_mutually_exclusive_licenses_different_editions(self) -> None:
        """Test that different editions don't create exclusions."""
        self.create_license(
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=25,
        )

        self.create_license(
            edition='standard',  # Standard edition
            quantifier=Quantifier.PROC.name,
            quantity=8,
        )

        self.assert_exclusions(0, 'No exclusions for different editions')

    def test_link_mutually_exclusive_licenses_different_levels(self) -> None:
        """Test that different quantification levels don't create exclusions."""
        self.create_license(
            quantifier=Quantifier.NUP_PROC_25.name,
            quantity=25,
        )

        self.create_license(
            level=licensing.QuantificationLevel.VCENTER,
            quantifier=Quantifier.PROC.name,
            quantity=8,
        )

        self.assert_exclusions(0, 'No exclusions for different levels')
