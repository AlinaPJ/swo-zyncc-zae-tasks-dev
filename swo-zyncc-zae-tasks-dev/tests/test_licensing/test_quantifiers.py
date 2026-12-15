# %%
from unittest import mock

from taskrunner.test.factories import licensing_factories
from taskrunner.test.utils import ZaeTestCase

from licensing import metrics, quantifiers
from licensing.metrics import NUP_PROC_VARIATIONS, Metric, NupProcMetricSuffix
from licensing.quantifiers import (
    BASE_PROCESSOR_METRICS,
    CLUSTER_PROCESSOR_METRICS,
    INDIVIDUAL_METRICS,
    VCENTER_PROCESSOR_METRICS,
    Quantifier,
    get_grouped_metrics,
)


class QuantifiersTestCase(ZaeTestCase):
    maxDiff = None

    def setUp(self):
        self.processor_metrics = [
            *VCENTER_PROCESSOR_METRICS,
            *CLUSTER_PROCESSOR_METRICS,
            *BASE_PROCESSOR_METRICS,
        ]

    def test_metrics(self):
        # Generate only the NUP processor metric keys for the purpose of this test as it is normally handled via licensing utils
        nup_processor_metrics = []
        for processor_metric in metrics.PROCESSOR_METRICS:
            _, key, _ = processor_metric.values()
            # To account for NUP_ASSUMED_USAGE
            if 'NUP' not in key:
                for nup_metric in NUP_PROC_VARIATIONS:
                    nup_key = f'{key}_{nup_metric.name}'

                    nup_processor_metrics.append(
                        {
                            'name': None,
                            'key': nup_key,
                            'metric': None,
                        },
                    )

        calculated_metrics = {
            section['key'] for section in [*metrics.METRICS, *metrics.METRICS_INDIVIDUALS, *nup_processor_metrics]
        }

        for quantifier, quantifier_metrics in get_grouped_metrics().items():
            with self.subTest(f'All metrics for quantifier {quantifier} are calculated metrics'):
                self.assertEqual(set(), set(quantifier_metrics).difference(calculated_metrics))

        with self.subTest('All calculated metrics are used for quantifiers'):
            self.assertEqual(calculated_metrics, set().union(*get_grouped_metrics().values()))

    def test_check_availability_of_metrics(self):
        units = [
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=8,
                IBM_LPAR_CPU_POOL=4,
                IBM_LPAR=1,
                PHYSICAL_MACHINE_HOST_grouper='machine/2',
                IBM_LPAR_CPU_POOL_grouper='pool/2.2',
                IBM_LPAR_grouper='lpar/2.2.1',
            ),
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=4,
                PHYSICAL_MACHINE_HOST_grouper='machine/3',
            ),
        ]
        with self.subTest('All LicensableUnits are missing the required metric'):
            self.assertEqual(
                units,
                quantifiers.check_availability_of_metrics(units, [Metric.NUP_ASSUMED_USAGE.name]),
            )

        with self.subTest('One of the LicensableUnits does not have one of the required metrics'):
            self.assertEqual(
                [units[1]],
                quantifiers.check_availability_of_metrics(units, [Metric.IBM_LPAR.name]),
            )

        with self.subTest('All LicensableUnits have the required metric'):
            self.assertEqual(
                [],
                quantifiers.check_availability_of_metrics(units, [Metric.PHYSICAL_MACHINE_HOST.name]),
            )

        with self.subTest('All LicensableUnits have at least one of the required metrics'):
            self.assertEqual(
                [],
                quantifiers.check_availability_of_metrics(
                    units,
                    [Metric.PHYSICAL_MACHINE_HOST.name, Metric.VMWARE_CLUSTER.name],
                ),
            )

    def test_classify_metric(self):
        with self.subTest('Identifies vmware metric'):
            self.assertEqual('vmware', quantifiers.classify_metric(Metric.VMWARE_ALL_VCENTERS.name))

        with self.subTest('Identifies ovm metric'):
            self.assertEqual('ovm', quantifiers.classify_metric(Metric.OVM_SPARC_SUB_CAPACITY.name))
            self.assertEqual('ovm', quantifiers.classify_metric(Metric.OVM_X86_STANDALONE_HOST_SE_12.name))

        with self.subTest('Identifies standard metric'):
            self.assertEqual('standard', quantifiers.classify_metric(Metric.PHYSICAL_MACHINE_HOST.name))
            self.assertEqual('standard', quantifiers.classify_metric(Metric.PHYSICAL_MACHINE_HOST_SE.name))
            self.assertEqual('standard', quantifiers.classify_metric(Metric.NUP_ASSUMED_USAGE.name))

    def test_processors(self):
        units = [
            # Machine 1
            # Pool 1
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=8,
                IBM_LPAR_CPU_POOL=5,
                IBM_LPAR=3,
                PHYSICAL_MACHINE_HOST_grouper='machine/1',
                IBM_LPAR_CPU_POOL_grouper='pool/1.1',
                IBM_LPAR_grouper='lpar/1.1.1',
            ),
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=8,
                IBM_LPAR_CPU_POOL=5,
                IBM_LPAR=2,
                PHYSICAL_MACHINE_HOST_grouper='machine/1',
                IBM_LPAR_CPU_POOL_grouper='pool/1.1',
                IBM_LPAR_grouper='lpar/1.1.2',
            ),
            # Pool 2
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=8,
                IBM_LPAR_CPU_POOL=4,
                IBM_LPAR=1,
                PHYSICAL_MACHINE_HOST_grouper='machine/1',
                IBM_LPAR_CPU_POOL_grouper='pool/1.2',
                IBM_LPAR_grouper='lpar/1.2.1',
            ),
            # Machine 2
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=8,
                IBM_LPAR_CPU_POOL=4,
                IBM_LPAR=1,
                PHYSICAL_MACHINE_HOST_grouper='machine/2',
                IBM_LPAR_CPU_POOL_grouper='pool/2.2',
                IBM_LPAR_grouper='lpar/2.2.1',
            ),
            # Machine 3
            licensing_factories.LicensableUnitFactory.build(
                PHYSICAL_MACHINE_HOST=4,
                PHYSICAL_MACHINE_HOST_grouper='machine/3',
            ),
        ]

        quantity, components = quantifiers.calculate_quantity(units, self.processor_metrics)
        with self.subTest('Total quantity'):
            self.assertEqual(11, quantity)

        with self.subTest('Quantity components'):
            self.assertCountEqual(
                [
                    {
                        'quantity': 5,
                        'key': 'pool/1.1',
                        'metric': Metric.IBM_LPAR_CPU_POOL.name,
                    },
                    {
                        'quantity': 1,
                        'key': 'lpar/1.2.1',
                        'metric': Metric.IBM_LPAR.name,
                    },
                    {
                        'quantity': 1,
                        'key': 'lpar/2.2.1',
                        'metric': Metric.IBM_LPAR.name,
                    },
                    {
                        'quantity': 4,
                        'key': 'machine/3',
                        'metric': Metric.PHYSICAL_MACHINE_HOST.name,
                    },
                ],
                components,
            )

    def test_individuals(self):
        units = [
            licensing_factories.LicensableUnitFactory.build(
                INDIVIDUAL=1,
                INDIVIDUAL_grouper=f'individual/{i}',
            )
            for i in range(5)
        ]

        quantity, components = quantifiers.calculate_quantity(units, INDIVIDUAL_METRICS)
        with self.subTest('Total quantity'):
            self.assertEqual(5, quantity)

        with self.subTest('Quantity components'):
            self.assertCountEqual(
                [
                    {
                        'quantity': 1,
                        'key': f'individual/{i}',
                        'metric': Metric.INDIVIDUAL.name,
                    }
                    for i in range(5)
                ],
                components,
            )

    def test_unsubbable_metrics(self):
        """If an unsubbable metric is found any subcomponents should not be considered."""
        units = [
            licensing_factories.LicensableUnitFactory.build(
                VMWARE_ALL_VCENTERS=100,
                VMWARE_CLUSTER=10,
                OVM_X86_POOL=[7, 9],
                PHYSICAL_MACHINE_HOST=8,
                VMWARE_ALL_VCENTERS_grouper='all vCenters',
                VMWARE_CLUSTER_grouper='bashir',
                OVM_X86_POOL_grouper='crusher',
                PHYSICAL_MACHINE_HOST_grouper='machine/1',
            ),
            licensing_factories.LicensableUnitFactory.build(
                OVM_X86_POOL=[10, 9, 2, 1],
                OVM_X86_STANDALONE_HOST=4,
                OVM_X86_POOL_grouper='phlox',
                OVM_X86_STANDALONE_HOST_grouper='machine/2',
            ),
        ]

        quantity, components = quantifiers.calculate_quantity(units, self.processor_metrics)
        with self.subTest('Total quantity'):
            self.assertEqual(110, quantity)

        with self.subTest('Quantity components'):
            self.assertCountEqual(
                [
                    {
                        'quantity': 100,
                        'key': 'all vCenters',
                        'metric': Metric.VMWARE_ALL_VCENTERS.name,
                    },
                    {
                        'quantity': 10,
                        'key': 'phlox',
                        'metric': Metric.OVM_X86_POOL.name,
                    },
                ],
                components,
            )

    def test_quantification_logic_group(self):
        """Don't look in next quantification logic group if a quantity is already found."""
        units = [
            licensing_factories.LicensableUnitFactory.build(
                VMWARE_STANDALONE_HOST=170,
                ORACLE_CLOUD_OCPU=7,
                VMWARE_STANDALONE_HOST_grouper='machine/1',
                ORACLE_CLOUD_OCPU_grouper='cloud/9',
            ),
        ]

        quantity, components = quantifiers.calculate_quantity(units, self.processor_metrics)
        with self.subTest('Total quantity'):
            self.assertEqual(170, quantity)

        with self.subTest('Quantity components'):
            self.assertCountEqual(
                [
                    {
                        'quantity': 170,
                        'key': 'machine/1',
                        'metric': Metric.VMWARE_STANDALONE_HOST.name,
                    },
                ],
                components,
            )

    @mock.patch('licensing.quantifiers.CLUSTER_PROCESSOR_METRICS', ['reliant'])
    @mock.patch('licensing.quantifiers.VCENTER_PROCESSOR_METRICS', ['voyager'])
    @mock.patch('licensing.quantifiers.BASE_PROCESSOR_METRICS', ['space'])
    @mock.patch('licensing.quantifiers.NAMED_USER_PLUS_METRICS', ['bashir'])
    @mock.patch('licensing.quantifiers.INDIVIDUAL_METRICS', ['crusher'])
    def test_get_grouped_metrics(self):
        """Get correct processor metrics list."""
        self.assertEqual(
            {
                'bashir': [
                    'bashir',
                ],
                Quantifier.PROC.name: [
                    'reliant',
                    'space',
                ],
                Quantifier.PROC_SE.name: [
                    'reliant_SE',
                    'space_SE',
                ],
                Quantifier.PROC_SE_12.name: [
                    'reliant_SE_12',
                    'space_SE_12',
                ],
                Quantifier.NUP_PROC_10_SE_12.name: [
                    f'reliant_SE_12_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_SE_12_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_10_SE.name: [
                    f'reliant_SE_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_SE_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_10.name: [
                    f'reliant_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_25_SE_12.name: [
                    f'reliant_SE_12_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_SE_12_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.NUP_PROC_25_SE.name: [
                    f'reliant_SE_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_SE_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.NUP_PROC_25.name: [
                    f'reliant_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.INDIVIDUALS.name: [
                    'crusher',
                ],
            },
            get_grouped_metrics(vmware_cluster=True),
        )
        self.assertEqual(
            {
                'bashir': [
                    'bashir',
                ],
                Quantifier.PROC.name: [
                    'voyager',
                    'reliant',
                    'space',
                ],
                Quantifier.PROC_SE.name: [
                    'voyager_SE',
                    'reliant_SE',
                    'space_SE',
                ],
                Quantifier.PROC_SE_12.name: [
                    'voyager_SE_12',
                    'reliant_SE_12',
                    'space_SE_12',
                ],
                Quantifier.NUP_PROC_10_SE_12.name: [
                    f'voyager_SE_12_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'reliant_SE_12_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_SE_12_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_10_SE.name: [
                    f'voyager_SE_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'reliant_SE_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_SE_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_10.name: [
                    f'voyager_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'reliant_{NupProcMetricSuffix.NUP_PROC_10.name}',
                    f'space_{NupProcMetricSuffix.NUP_PROC_10.name}',
                ],
                Quantifier.NUP_PROC_25_SE_12.name: [
                    f'voyager_SE_12_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'reliant_SE_12_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_SE_12_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.NUP_PROC_25_SE.name: [
                    f'voyager_SE_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'reliant_SE_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_SE_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.NUP_PROC_25.name: [
                    f'voyager_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'reliant_{NupProcMetricSuffix.NUP_PROC_25.name}',
                    f'space_{NupProcMetricSuffix.NUP_PROC_25.name}',
                ],
                Quantifier.INDIVIDUALS.name: [
                    'crusher',
                ],
            },
            get_grouped_metrics(),
        )
