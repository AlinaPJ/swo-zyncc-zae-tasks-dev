# %%
import copy

from functools import partial
from unittest import mock

from zae_data_models import licensing, relations

from taskrunner.task_utils.impacts import Impact
from taskrunner.test.factories import (
    infrastructure_factories,
    licensing_factories,
    products_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from licensing import exceptions, utils
from licensing.metrics import Metric, NupProcMetric, NupProcMetricSuffix
from licensing.quantifiers import Quantifier
from shared import consolidated_paths as paths

MOCK_LICENSE_HIERARCHY = {
    'Captain': {'Lieutenant Bashir', 'Lieutenant Bones', 'Cadet'},
    'Lieutenant Bashir': {'Cadet'},
    'Lieutenant Bones': {'Cadet'},
    'Cadet': set(),
}


def return_quantity(*args, **kwargs):
    """Return a fixed quantity and grouper, and no errors."""
    return 1701, 'federation', []


def raise_inapplicable_error(object_id, *args, **kwargs):
    raise exceptions.InapplicableError(object_id)


def raise_missing_relation_error(object_id, path_to_object, *args, **kwargs):
    raise exceptions.MissingRelationError(object_id, path_to_object)


def raise_missing_data_error(object_id, *args, **kwargs):
    raise exceptions.MissingDataError(object_id)


class ProcessQuantifiersTests(ArangoZaeTestCase):
    @mock.patch.dict('licensing.utils.LICENSE_HIERARCHY', MOCK_LICENSE_HIERARCHY)
    def test_process_quantifiers(self):
        path_to_products = paths.ConsolidatedRequiredLicense.to_software_product
        catalog = [
            {
                'name': 'Product with processors quantifier',
                'filters': {
                    'name': 'bashir',
                },
                'quantifier': Quantifier.PROC.name,
            },
            {
                'name': 'Cadet product which can be superseded by Captain',
                'filters': {
                    'name': 'Cadet',
                },
                'quantifier': Quantifier.INDIVIDUALS.name,
            },
        ]

        # Cloud machine with single product
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        licensable_unit = licensing_factories.LicensableUnitFactory(
            NONAUTHORISED_CLOUD_VCPU=79,
            NONAUTHORISED_CLOUD_VCPU_grouper=abstract_machine._id,
        )
        product_cloud = products_factories.SoftwareProductFactory(name='bashir')
        self.db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(product_cloud, relations.BelongsTo(), abstract_machine)

        # All vCenter with multiple instances of a product
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        licensable_unit = licensing_factories.LicensableUnitFactory(
            VMWARE_ALL_VCENTERS=1701,
            VMWARE_ALL_VCENTERS_grouper='all vCenters',
        )
        product_vcenter_1 = products_factories.SoftwareProductFactory(name='bashir')
        self.db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(product_vcenter_1, relations.BelongsTo(), abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        licensable_unit = licensing_factories.LicensableUnitFactory(
            VMWARE_ALL_VCENTERS=1701,
            VMWARE_ALL_VCENTERS_grouper='all vCenters',
        )
        product_vcenter_2 = products_factories.SoftwareProductFactory(name='bashir')
        self.db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(product_vcenter_2, relations.BelongsTo(), abstract_machine)

        # Individual with single product
        individual = tangible_factories.ConsolidatedIndividualFactory()
        licensable_unit = licensing_factories.LicensableUnitFactory(
            INDIVIDUAL=1,
            INDIVIDUAL_grouper=individual._id,
        )
        product_individual_1 = products_factories.SoftwareProductFactory(name='Cadet')
        self.db.save_relation(licensable_unit, relations.BelongsTo(), individual)
        self.db.save_relation(product_individual_1, relations.BelongsTo(), individual)

        # Individual with multiple products, one supersedes the other
        individual = tangible_factories.ConsolidatedIndividualFactory()
        licensable_unit = licensing_factories.LicensableUnitFactory(
            INDIVIDUAL=1,
            INDIVIDUAL_grouper=individual._id,
        )
        product_individual_2 = products_factories.SoftwareProductFactory(name='Cadet')
        product_individual_3 = products_factories.SoftwareProductFactory(name='Captain')
        self.db.save_relation(licensable_unit, relations.BelongsTo(), individual)
        self.db.save_relation(product_individual_2, relations.BelongsTo(), individual)
        self.db.save_relation(product_individual_3, relations.BelongsTo(), individual)

        utils.process_quantifiers(catalog, use_license_hierarchy=True)

        # Check calculated quantities
        with self.subTest('All vCenter and cloud machine quantities combined'):
            self.assertEqual(1780, catalog[0]['quantity'])

        with self.subTest('Single individual'):
            self.assertEqual(1, catalog[1]['quantity'])

        # Check saved required licenses and relations to products at vCenter quantification level
        required_licenses = self.db.all(licensing.RequiredLicense, select_related=[path_to_products])
        self.assertEqual(3, len(required_licenses))

        products_per_metric = {
            Metric.NONAUTHORISED_CLOUD_VCPU.name: [product_cloud],
            Metric.VMWARE_ALL_VCENTERS.name: [product_vcenter_1, product_vcenter_2],
            Metric.INDIVIDUAL.name: [product_individual_1],
        }

        for required_license in required_licenses:
            with self.subTest(
                'Check expected products for required licenses at vCenter level',
                chosen_metric=required_license.chosen_metric,
            ):
                expected_products = products_per_metric[required_license.chosen_metric]
                self.assertCountEqual(expected_products, required_license._related[path_to_products])

        self.assertCountEqual(
            [
                licensing.QuantificationLevel.VCENTER,
                licensing.QuantificationLevel.VCENTER,
                licensing.QuantificationLevel.INDIVIDUAL,
            ],
            [required_license.level for required_license in required_licenses],
        )

        # Check saved required licenses and relations to products at Cluster quantification level
        self.db.clear_all(models=[licensing.RequiredLicense])
        utils.process_quantifiers(catalog, use_license_hierarchy=True, vmware_cluster=True)

        required_licenses = self.db.all(licensing.RequiredLicense, select_related=[path_to_products])
        self.assertEqual(2, len(required_licenses))

        for required_license in required_licenses:
            with self.subTest(
                'Check expected products for required licenses at cluster level',
                chosen_metric=required_license.chosen_metric,
            ):
                expected_products = products_per_metric[required_license.chosen_metric]
                self.assertCountEqual(expected_products, required_license._related[path_to_products])

        self.assertCountEqual(
            [
                licensing.QuantificationLevel.CLUSTER,
                licensing.QuantificationLevel.INDIVIDUAL,
            ],
            [required_license.level for required_license in required_licenses],
        )


class IterRelatedPerLicensableUnitTests(ArangoZaeTestCase):
    @mock.patch('licensing.utils.RELATED_BATCH_SIZE', 1)
    def test_iter_related_per_licensable_unit(self):
        path = paths.LicensableUnit.to_product_via_machine_or_individual

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        licensable_unit_machine = licensing_factories.LicensableUnitFactory()
        product_bashir_1 = products_factories.SoftwareProductFactory(publisher='bashir', name='database')
        product_bashir_2 = products_factories.SoftwareProductFactory(publisher='bashir', name='database')
        product_other_name = products_factories.SoftwareProductFactory(publisher='bashir', name='weblogic')
        self.db.save_relation(licensable_unit_machine, relations.BelongsTo(), abstract_machine)
        for product in (product_bashir_1, product_bashir_2, product_other_name):
            self.db.save_relation(product, relations.BelongsTo(), abstract_machine)

        individual = tangible_factories.ConsolidatedIndividualFactory()
        licensable_unit_individual = licensing_factories.LicensableUnitFactory()
        product_individual = products_factories.SoftwareProductFactory(publisher='bashir', name='database')
        self.db.save_relation(licensable_unit_individual, relations.BelongsTo(), individual)
        self.db.save_relation(product_individual, relations.BelongsTo(), individual)

        machine_without_products = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        licensable_unit_without_products = licensing_factories.LicensableUnitFactory()
        self.db.save_relation(licensable_unit_without_products, relations.BelongsTo(), machine_without_products)

        batches = list(
            utils.iter_related_per_licensable_unit(
                [licensable_unit_machine, licensable_unit_individual, licensable_unit_without_products],
                path,
                publisher='bashir',
                name='database',
            ),
        )

        with self.subTest('One batch per licensable unit, with the batch size of 1'):
            self.assertEqual(
                [
                    [licensable_unit_machine._id],
                    [licensable_unit_individual._id],
                    [licensable_unit_without_products._id],
                ],
                [list(batch) for batch in batches],
            )

        related = {licensable_unit_id: products for batch in batches for licensable_unit_id, products in batch.items()}
        self.assertCountEqual([product_bashir_1, product_bashir_2], related[licensable_unit_machine._id])
        self.assertEqual([product_individual], related[licensable_unit_individual._id])
        self.assertEqual([], related[licensable_unit_without_products._id])

    def test_iter_related_per_licensable_unit_without_licensable_units(self):
        path = paths.LicensableUnit.to_product_via_machine_or_individual

        self.assertEqual([], list(utils.iter_related_per_licensable_unit([], path, name='database')))


class ProcessMachineMetricsTests(ArangoZaeTestCase):
    def test_empty_catalog(self):
        results = utils.process_machine_metrics([])
        self.assertEqual([], results)
        self.assertEqual(0, len(self.db.all(licensing.LicensableUnit)))

    def test_process_machine_metrics(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        test_quantity_metric = Metric.PHYSICAL_MACHINE_HOST

        catalog = [
            {
                'name': test_quantity_metric.full_name,
                'key': test_quantity_metric.name,
                'metric': return_quantity,
            },
            {
                'name': 'Inapplicable',
                'key': 'inapplicable',
                'metric': partial(raise_inapplicable_error, machine._id),
            },
            {
                'name': 'Missing relation',
                'key': 'missing_relation',
                'metric': partial(raise_missing_relation_error, machine._id, 'path__to__related'),
            },
            {
                'name': 'Missing data',
                'key': 'missing_data',
                'metric': partial(raise_missing_data_error, machine._id),
            },
        ]
        results = utils.process_machine_metrics(copy.deepcopy(catalog))

        licensable_unit = self.db.get(licensing.LicensableUnit)

        with self.subTest('Stored LicensableUnit'):
            self.assertEqual(
                {
                    '_id': licensable_unit._id,
                    '_ignored': False,
                    test_quantity_metric.name: 1701,
                    f'{test_quantity_metric.name}_grouper': 'federation',
                    f'{test_quantity_metric.name}_{NupProcMetricSuffix.NUP_PROC_10.name}': 1701 * 10,
                    f'{test_quantity_metric.name}_{NupProcMetricSuffix.NUP_PROC_10.name}_grouper': 'federation',
                    f'{test_quantity_metric.name}_{NupProcMetricSuffix.NUP_PROC_25.name}': 1701 * 25,
                    f'{test_quantity_metric.name}_{NupProcMetricSuffix.NUP_PROC_25.name}_grouper': 'federation',
                },
                licensable_unit.dict(),
            )

        with self.subTest('Stored error messages'):
            related_messages = self.db.get_related(
                licensable_unit,
                paths.LicensableUnit.to_metric_calculation_message,
            )

            self.assertCountEqual(
                [
                    ('missing_data', f'None field is missing in {machine._id}. Metric is not calculated'),
                    ('missing_relation', f'{machine._id} is missing path__to__related'),
                ],
                [(related_message.metric_key, related_message.message) for related_message in related_messages],
            )

        with self.subTest(f'Quantity Metric - {test_quantity_metric.full_name}'):
            section = next(section for section in results if section['key'] == test_quantity_metric.name)
            self.assertEqual(1, section['counts']['calculated'])
            self.assertEqual(Impact.SUCCESS, section['impact'])

        with self.subTest('Inapplicable'):
            section = next(section for section in results if section['key'] == 'inapplicable')
            self.assertEqual(1, section['counts']['inapplicable'])
            self.assertEqual(Impact.SUCCESS, section['impact'])

        with self.subTest('Missing relation'):
            section = next(section for section in results if section['key'] == 'missing_relation')
            self.assertEqual(1, section['counts']['missing_relation'])
            self.assertEqual(Impact.WARNING, section['impact'])

        with self.subTest('Missing data'):
            section = next(section for section in results if section['key'] == 'missing_data')
            self.assertEqual(1, section['counts']['missing_data'])
            self.assertEqual(Impact.WARNING, section['impact'])


class ProcessIndividualMetricsTests(ArangoZaeTestCase):
    def test_empty_catalog(self):
        results = utils.process_individual_metrics([])
        self.assertEqual([], results)
        self.assertEqual(0, len(self.db.all(licensing.LicensableUnit)))

    def test_process_individual_metrics(self):
        tangible_factories.ConsolidatedIndividualFactory()

        catalog = [
            {
                'name': 'Quantity',
                'key': 'quantity',
                'metric': return_quantity,
            },
        ]
        results = utils.process_individual_metrics(copy.deepcopy(catalog))

        section = results[0]

        with self.subTest('Results'):
            self.assertEqual(1, section['counts']['calculated'])
            self.assertEqual(0, section['counts']['errors'])
            self.assertEqual(Impact.SUCCESS, section['impact'])

        licensable_unit = self.db.get(licensing.LicensableUnit)

        with self.subTest('Stored LicensableUnit'):
            self.assertEqual(
                {
                    '_id': licensable_unit._id,
                    '_ignored': False,
                    'quantity': 1701,
                    'quantity_grouper': 'federation',
                },
                licensable_unit.dict(),
            )


class UtilsFunctionsTestCase(ArangoZaeTestCase):
    def test_is_not_floating(self):
        metric_result_1 = {
            Metric.VMWARE_CLUSTER_SE_12.name: 6,
            f'{Metric.VMWARE_CLUSTER_SE_12.name}_grouper': 'grouper for vmware_cluster',
            NupProcMetric.VMWARE_CLUSTER_SE_12_NUP_PROC_25.name: 6 * 25,
            f'{NupProcMetric.VMWARE_CLUSTER_SE_12_NUP_PROC_25.name}_grouper': 'grouper for vmware_cluster',
        }
        metric_result_2 = {
            Metric.NUP_ASSUMED_USAGE.name: 6,
            f'{Metric.NUP_ASSUMED_USAGE.name}_grouper': 'grouper for nup_assumed_usage',
        }
        metric_result_3 = {
            Metric.FLOATING_MACHINE_HOST.name: 2,
            f'{Metric.FLOATING_MACHINE_HOST.name}_grouper': 'grouper for floating_machine_host',
            NupProcMetric.FLOATING_MACHINE_HOST_NUP_PROC_25.name: 2 * 25,
            f'{NupProcMetric.FLOATING_MACHINE_HOST_NUP_PROC_25.name}_grouper': 'grouper for floating_machine_host',
        }
        metric_result_4 = {
            Metric.NUP_ASSUMED_USAGE.name: 2,
            f'{Metric.NUP_ASSUMED_USAGE.name}_grouper': 'grouper for nup_assumed_usage',
            f'{Metric.NUP_ASSUMED_USAGE.name}_default_used': True,
        }

        with self.subTest('Metric result contains vmware_cluster metric result'):
            self.assertTrue(utils.is_not_floating(metric_result_1))

        with self.subTest('Metric result contains only nup metric result'):
            self.assertFalse(utils.is_not_floating(metric_result_2))

        with self.subTest('Metric result contains nup and floating_machine_host metric result'):
            self.assertFalse(utils.is_not_floating(metric_result_3))

        with self.subTest('Metric result contains default result for NUP metric'):
            self.assertFalse(utils.is_not_floating(metric_result_4))

    @mock.patch.dict('licensing.utils.LICENSE_HIERARCHY', MOCK_LICENSE_HIERARCHY)
    def test_get_highest_licenses(self):
        """Test for getting licenses that overtake other in licenses."""
        with self.subTest('One license overtakes the other'):
            licenses = ('Captain', 'Lieutenant Bashir')

            self.assertEqual(
                ('Captain',),
                utils.get_highest_licenses(licenses),
            )

        with self.subTest('One license overtakes both other licenses which are its children'):
            licenses = ('Lieutenant Bashir', 'Captain', 'Lieutenant Bones')

            self.assertEqual(
                ('Captain',),
                utils.get_highest_licenses(licenses),
            )

        with self.subTest('Two licenses not each others parent or child'):
            licenses = ('Lieutenant Bashir', 'Lieutenant Bones')

            self.assertEqual(
                ('Lieutenant Bashir', 'Lieutenant Bones'),
                utils.get_highest_licenses(licenses),
            )

        with self.subTest('Two licenses are both a parent for the third license'):
            licenses = ('Cadet', 'Lieutenant Bashir', 'Lieutenant Bones')

            self.assertEqual(
                ('Lieutenant Bashir', 'Lieutenant Bones'),
                utils.get_highest_licenses(licenses),
            )

        with self.subTest('License not part of hierarchy (neither as parent nor child) is kept'):
            licenses = ('Ensign',)

            self.assertEqual(
                ('Ensign',),
                utils.get_highest_licenses(licenses),
            )

    def test_validate_conditionally_licensed_product(self):
        """Test for updating product licensing quantities when unlicensed but used."""
        # Create a scenario using multitenant PDBs
        licensable_unit = licensing_factories.LicensableUnitFactory(
            PHYSICAL_MACHINE_HOST=1,
            PHYSICAL_MACHINE_HOST_grouper='bashir_host',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        multitenant_product = products_factories.SoftwareProductFactory(publisher='bashir', name='multitenant')
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory()

        db_container1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db3 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db4 = infrastructure_factories.ConsolidatedDatabaseFactory()

        db_instance1 = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='19.0.0.0.0')
        self.db.save_relation(software, relations.Has(), db_instance1)
        self.db.save_relation(db_container1, relations.IsConnected(), db_instance1)

        self.db.save_relation(db_feature, relations.BelongsTo(), db_container1)

        self.db.save_relation(db_container1, relations.Contains(), db1)
        self.db.save_relation(db_container1, relations.Contains(), db2)
        self.db.save_relation(db_container1, relations.Contains(), db3)

        self.db.save_relation(licensable_unit, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(multitenant_product, relations.BelongsTo(), abstract_machine)
        self.db.save_relation(multitenant_product, relations.Covers(), db_feature)

        quantification = {
            'filters': {
                'publisher': 'bashir',
                'name': 'multitenant',
            },
        }

        with self.subTest('Unlicensable multitenant product with not enough PDBs returns 0 quantities'):
            components = [{'quantity': 22, 'metric': 'PHYSICAL_MACHINE_HOST', 'key': 'bashir_host'}]
            expected_results = (0, [{'quantity': 0, 'metric': 'PHYSICAL_MACHINE_HOST', 'key': 'bashir_host'}])
            self.assertEqual(
                utils.validate_conditionally_licensed_product([licensable_unit], quantification, 11, components),
                expected_results,
            )

        with self.subTest('Licensed multitenant product returns expected quantities'):
            self.db.save_relation(db_container1, relations.Contains(), db4)
            components = [{'quantity': 22, 'metric': 'PHYSICAL_MACHINE_HOST', 'key': 'bashir_host'}]
            expected_results = (22, [{'quantity': 22, 'metric': 'PHYSICAL_MACHINE_HOST', 'key': 'bashir_host'}])
            self.assertEqual(
                utils.validate_conditionally_licensed_product([licensable_unit], quantification, 11, components),
                expected_results,
            )
