# %%
from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import infrastructure_factories, products_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification import coverage_checks


class CoverageChecksTest(ArangoZaeTestCase):
    def test_check_uncovered_non_operating_system_software_components(self):
        # uncovered OS with and without name
        infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )

        # Uncovered without name
        for sc_type in SoftwareComponentType:
            infrastructure_factories.ConsolidatedSoftwareComponentFactory(name=None, type=sc_type)

        # Named and covered components
        for sc_type in SoftwareComponentType:
            component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='bashir', type=sc_type)
            software_product = products_factories.SoftwareProductFactory()
            self.db.save_relation(software_product, relations.Covers(), component)

        # Named but uncovered components
        infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='crusher',
            publisher='beverly',
            version='1701',
            edition='enterprise',
            type=SoftwareComponentType.APPLICATION,
        )
        infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='crusher',
            publisher='wesley',
            version=None,
            edition='enterprise',
            type=SoftwareComponentType.DATABASE,
        )

        results = coverage_checks.check_uncovered_non_operating_system_software_components()

        self.assertIn('crusher', results)
        self.assertCountEqual(
            [
                {
                    'edition': 'enterprise',
                    'publisher': 'beverly',
                    'type': SoftwareComponentType.APPLICATION,
                    'version': '1701',
                },
                {
                    'edition': 'enterprise',
                    'publisher': 'wesley',
                    'type': SoftwareComponentType.DATABASE,
                },
            ],
            results['crusher'],
        )

    def test_check_uncovered_sap_transactions(self):
        # Transaction without name
        infrastructure_factories.ConsolidatedSapTransactionFactory(name=None)
        # Named and covered transaction
        transaction = infrastructure_factories.ConsolidatedSapTransactionFactory(name='bashir')
        software_product = products_factories.SoftwareProductFactory()
        self.db.save_relation(software_product, relations.Covers(), transaction)
        # Named but uncovered transaction
        infrastructure_factories.ConsolidatedSapTransactionFactory(name='crusher')

        results = coverage_checks.check_uncovered_sap_transactions()

        self.assertEqual(['crusher'], results)

    def test_check_uncovered_ebs_responsibilities(self):
        # Responsibilities without name
        infrastructure_factories.ConsolidatedEbsResponsibilityFactory(name=None)
        # Named and covered transaction
        responsibility = infrastructure_factories.ConsolidatedEbsResponsibilityFactory(name='bashir')
        software_product = products_factories.SoftwareProductFactory()
        self.db.save_relation(software_product, relations.Covers(), responsibility)
        # Named but uncovered transaction
        infrastructure_factories.ConsolidatedEbsResponsibilityFactory(name='crusher')

        results = coverage_checks.check_uncovered_ebs_responsibilities()

        self.assertEqual(['crusher'], results)
