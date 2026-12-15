# %%
from unittest import mock, skip

from zae_data_models import hardware_models, infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import infrastructure_factories, tangible_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from licensing import defaults, exceptions, metric_functions, metrics


class MetricsMixin:
    def get_related_and_clear_caches(self, abstract_machine=None):
        self.clear_caches()

        if abstract_machine is None:
            return None

        # Add related objects to the abstract machine
        return self.db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id=abstract_machine._id,
            select_related=metric_functions.abstract_machine_paths,
        )


class ErrorsCheckMixin:
    def assert_errors(
        self,
        errors,
        expected_missing_data_errors=0,
        expected_missing_lookup_value_errors=0,
        expected_missing_relation_errors=0,
        expected_potential_errors=0,
    ):
        missing_data_errors = [error for error in errors if type(error) is exceptions.MissingDataError]
        missing_lookup_value_errors = [error for error in errors if type(error) is exceptions.MissingLookupValueError]
        missing_relation_errors = [error for error in errors if type(error) is exceptions.MissingRelationError]
        potential_errors = [error for error in errors if type(error) is exceptions.PotentialError]

        self.assertEqual(expected_missing_data_errors, len(missing_data_errors))
        self.assertEqual(expected_missing_lookup_value_errors, len(missing_lookup_value_errors))
        self.assertEqual(expected_missing_relation_errors, len(missing_relation_errors))
        self.assertEqual(expected_potential_errors, len(potential_errors))
        self.assertEqual(
            expected_missing_data_errors
            + expected_missing_lookup_value_errors
            + expected_missing_relation_errors
            + expected_potential_errors,
            len(errors),
        )


class MetricFunctionsTestCase(ZaeTestCase):
    def test_get_metric_from_entitlement(self):
        valid_metrics = [
            'Processor',
            'PROC',
            'Named User Plus',
            'named_user_plus',
            'NUP',
            'INDIVIDUAL',
            '25 NUP per Client',
            '25 named user plus per client',
            '50_nup_per_client',
            'Processor_1',
            'processor 1',
            # 'concurrent device',
            # 'named user single server',
            # 'named user multi server',
            # 'named user',
            # 'power unit',
            # 'universal power unit',
            # 'application user',
        ]

        with self.subTest('get_metric_from_entitlement finds matches for valid strings'):
            for metric in valid_metrics:
                self.assertIsNotNone(
                    metrics.get_metric_from_entitlement(metric),
                )


class UtilityFunctionsTestCase(MetricsMixin, ArangoZaeTestCase, ZaeTestCase, ErrorsCheckMixin):
    def test_get_one_related_model_apply_inapplicable_error(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('AbstractMachine without related objects raises InapplicableError from MissingRelationError'):
            with self.assertRaises(exceptions.InapplicableError) as inapplicable_error:
                metric_functions.get_one_related_model_apply_inapplicable_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                )
            self.assertIsInstance(inapplicable_error.exception.__cause__, exceptions.MissingRelationError)

        with self.subTest('AbstractMachine without related object matching filter raises InapplicableError'):
            with self.assertRaises(exceptions.InapplicableError) as inapplicable_error:
                metric_functions.get_one_related_model_apply_inapplicable_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                    family='bashir',
                )

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(family='bashir')
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('AbstractMachine has "is on" relation with PhysicalMachine returns PhysicalMachine'):
            self.assertEqual(
                physical_machine,
                metric_functions.get_one_related_model_apply_inapplicable_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                ),
            )

        physical_machine2 = tangible_factories.ConsolidatedPhysicalMachineFactory(family='crusher')
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('AbstractMachine has multiple IsOn relations to PhysicalMachine raises CardinalityError'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.get_one_related_model_apply_inapplicable_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                )

        with self.subTest('AbstractMachine with single IsOn relation to PhysicalMachine with specific family'):
            self.assertEqual(
                physical_machine,
                metric_functions.get_one_related_model_apply_inapplicable_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                    family='bashir',
                ),
            )

    def test_get_one_related_model_apply_missing_relation_error(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        physical_machine2 = tangible_factories.ConsolidatedPhysicalMachineFactory()

        with self.subTest(
            'Abstract machine does not have "is on" relation with physical machine raises InapplicableError '
            'from MissingRelationError',
        ):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.get_one_related_model_apply_missing_relation_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                )

        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)

        with self.subTest('Abstract machine has "is on" relation with physical machine returns the physical machine'):
            output = metric_functions.get_one_related_model_apply_missing_relation_error(
                abstract_machine,
                metric_functions.path_from_abstract_machine_to_physical_machine,
            )
            self.assertEqual(output._id, physical_machine._id)

        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine2)
        self.get_related_and_clear_caches()

        with self.subTest(
            'Abstract machine has multiple "is on" relation with physical machine raises CardinalityError',
        ):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.get_one_related_model_apply_missing_relation_error(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                )

    def test_count_between_dashed(self):
        with self.subTest('Single value'):
            self.assertEqual(1, metric_functions.count_between_dashed('2'))

        with self.subTest('A range of values, inclusive'):
            self.assertEqual(8, metric_functions.count_between_dashed('1-8'))

        with self.subTest('A range of values not starting at 1, inclusive'):
            self.assertEqual(2, metric_functions.count_between_dashed('4-5'))

    def test_get_cpu_affinity_value(self):
        with self.subTest('Single value'):
            self.assertEqual(1, metric_functions.get_cpu_affinity_value('2'))

        with self.subTest('Multiple comma separated values'):
            self.assertEqual(3, metric_functions.get_cpu_affinity_value('2,4,6'))

        with self.subTest('A range of values, inclusive'):
            self.assertEqual(8, metric_functions.get_cpu_affinity_value('1-8'))

        with self.subTest('Comma separated values, and a range'):
            self.assertEqual(6, metric_functions.get_cpu_affinity_value('2,4,6,8-10'))

        with self.subTest('Multiple ranges'):
            self.assertEqual(8, metric_functions.get_cpu_affinity_value('2-6,8-10'))

    def test_get_oracle_cpu_core_factor(self):
        cpu = tangible.ConsolidatedCpu(number_of_cores=1)
        self.db.save(cpu)
        with self.subTest('Single-core Cpu'):
            self.assertEqual(
                (1, []),
                metric_functions.get_oracle_cpu_core_factor(cpu),
            )

        cpu = tangible.ConsolidatedCpu(number_of_cores=4)
        self.db.save(cpu)
        with self.subTest('Multi-core Cpu without any information'):
            core_factor, errors = metric_functions.get_oracle_cpu_core_factor(cpu)
            self.assertEqual(0.5, core_factor)
            self.assertEqual(4, len(errors))

        cpu = tangible.ConsolidatedCpu(manufacturer='federation', family='starfleet', model='defiant')
        self.db.save(cpu)
        with self.subTest('Cpu with nonsense information'):
            core_factor, errors = metric_functions.get_oracle_cpu_core_factor(cpu)
            self.assertEqual(0.5, core_factor)
            self.assertEqual(1, len(errors))

        cpu = tangible.ConsolidatedCpu(manufacturer='ibm', family='power4')
        self.db.save(cpu)
        with self.subTest('Cpu without a specific model which can be found in core factors table'):
            core_factor, errors = metric_functions.get_oracle_cpu_core_factor(cpu)
            self.assertEqual(0.75, core_factor)
            self.assertEqual(1, len(errors))

        cpu = tangible.ConsolidatedCpu(manufacturer='oracle', family='sparc')
        cpu_model = hardware_models.CpuModel(manufacturer='oracle', family='sparc', model='t3', number_of_cores=8)
        self.db.save_relation(cpu_model, relations.Identifies(), cpu)
        with self.subTest('Cpu without a specific model but identified by a cpu model'):
            core_factor, errors = metric_functions.get_oracle_cpu_core_factor(cpu)
            self.assertEqual(0.25, core_factor)
            self.assertEqual(1, len(errors))

        cpu = tangible.ConsolidatedCpu(manufacturer='sun', family='sparc64', model='vi')
        self.db.save(cpu)
        with self.subTest('Cpu which can be found in core factors table'):
            self.assertEqual(
                (0.75, []),
                metric_functions.get_oracle_cpu_core_factor(cpu),
            )

    def test_get_multiple_related_models(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)

        with self.subTest('One related for the given path/filters'):
            self.assertEqual(
                [physical_machine],
                metric_functions.get_multiple_related_models(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_physical_machine,
                ),
            )

        with self.subTest('No related for the given path/filters'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.get_multiple_related_models(
                    abstract_machine,
                    metric_functions.path_from_abstract_machine_to_cloud_configuration,
                )

    @skip('Test not implemented yet, but should be tested')
    def test_get_output_for_vmware(self): ...

    @skip('Test not implemented yet, but should be tested')
    def test_check_cpu_manufacturer(self): ...

    def test_get_model_required_fields(self):
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1)

        with self.subTest('All required fields present returns dict of original model and empty errors list'):
            expected_model_dict = physical_machine.dict()
            model_dict, errors = metric_functions.get_model_required_fields(physical_machine, ['number_of_cpus'])
            self.assertEqual(expected_model_dict, model_dict)
            self.assertEqual([], errors)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(serial_number=None)

        with self.subTest('Missing field with no default raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.get_model_required_fields(physical_machine, ['serial_number'])

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=None)

        with self.subTest(
            'Missing field with a default returns model_dict populated with default value and a MissingDataError',
        ):
            expected_model_dict = physical_machine.dict()
            expected_model_dict['number_of_cpus'] = 2
            model_dict, errors = metric_functions.get_model_required_fields(physical_machine, ['number_of_cpus'])
            self.assertEqual(expected_model_dict, model_dict)
            self.assert_errors(errors=errors, expected_missing_data_errors=1)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )

        with self.subTest(
            'Missing number_of_sockets field returns dict populated with default value of 2 (since number_of_cpus '
            'is None) and a MissingDataError',
        ):
            expected_model_dict = physical_machine.dict()
            expected_model_dict['number_of_sockets'] = 2
            model_dict, errors = metric_functions.get_model_required_fields(physical_machine, ['number_of_sockets'])
            self.assertEqual(expected_model_dict, model_dict)
            self.assert_errors(errors=errors, expected_missing_data_errors=1)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=4,
            number_of_sockets=None,
        )

        with self.subTest(
            'Missing number_of_sockets field returns dict populated with default value of 4 (since number_of_cpus '
            'is 4) and a MissingDataError',
        ):
            expected_model_dict = physical_machine.dict()
            expected_model_dict['number_of_sockets'] = 4
            model_dict, errors = metric_functions.get_model_required_fields(physical_machine, ['number_of_sockets'])
            self.assertEqual(expected_model_dict, model_dict)
            self.assert_errors(errors=errors, expected_missing_data_errors=1)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            _conflicts=['number_of_cpus'],
            number_of_cpus=None,
        )

        with self.subTest('Model with related conflict and available default raises normal MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.get_model_required_fields(physical_machine, ['number_of_cpus'])

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            _conflicts=['number_of_sockets'],
            number_of_cpus=None,
            number_of_sockets=None,
        )
        expected_model_dict = physical_machine.dict()
        expected_model_dict['number_of_cpus'] = 2

        with self.subTest(
            'Model with unrelated conflict and available returns model_dict populated with default value and a MissingDataError',
        ):
            model_dict, errors = metric_functions.get_model_required_fields(physical_machine, ['number_of_cpus'])
            self.assertEqual(expected_model_dict, model_dict)
            self.assert_errors(errors=errors, expected_missing_data_errors=1)

        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(name=None)

        with self.subTest('Model not included in get_defaults function raises normal MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.get_model_required_fields(pset_configuration, ['name'])

    def test_check_physical_machine_number_of_sockets(self):
        max_number_of_sockets = None
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_sockets=4)

        with self.subTest(f'max_number_of_sockets is {max_number_of_sockets}. Return empty errors list'):
            errors = metric_functions.check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets)
            self.assertEqual([], errors)

        max_number_of_sockets = 2

        with self.subTest(
            f'Physical machine number_of_sockets is larger than {max_number_of_sockets}. Rise InapplicableError',
        ):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets)

        max_number_of_sockets = 6

        with self.subTest(
            f'Physical machine number_of_sockets exists and is smaller than {max_number_of_sockets}. Return empty errors list.',
        ):
            errors = metric_functions.check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets)
            self.assertEqual([], errors)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=None,
        )

        with self.subTest(
            'Physical machine number_of_sockets does not exist. Use default of 2 (smaller than '
            f'{max_number_of_sockets}). Return filled errors list.',
        ):
            errors = metric_functions.check_physical_machine_number_of_sockets(physical_machine, max_number_of_sockets)
            self.assert_errors(errors=errors, expected_missing_data_errors=1)


class MetricsTestCase(MetricsMixin, ArangoZaeTestCase, ZaeTestCase, ErrorsCheckMixin):
    def test_physical_machine_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)
        number_of_cpus = 4
        number_of_cores = 4

        with self.subTest('Abstract machine does not have "is on" relation with physical machine'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.physical_machine_host(abstract_machine)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=None)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine does not have "contains" relation with cpu model'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.physical_machine_host(abstract_machine)

        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=None,
            manufacturer=None,
            family=None,
            model=None,
        )
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Fields not populated for physical machine and cpu models - default values used'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assert_errors(errors=errors, expected_missing_data_errors=5, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=number_of_cpus)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=number_of_cores,
            manufacturer='amd',
            family='epyc',
            model='7111',
        )
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Cpu manufacturer field is "amd" - output and errors are populated'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine)
            self.assertEqual(
                number_of_cpus * number_of_cores * 0.5,
                quantity,
            )  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(physical_machine._id, grouper)
            self.assert_errors(errors=errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=number_of_cpus)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=number_of_cores,
            manufacturer='intel',
            family='xeon',
            model='platinum 9200',
        )
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Get host cores - only output is populated'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine)
            self.assertEqual(
                number_of_cpus * number_of_cores * 0.5,
                quantity,
            )  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

        max_number_of_sockets = 4
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Fields not populated for physical machine - errors list and output calculated from defaults are populated',
        ):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine, max_number_of_sockets)
            self.assertEqual(2 * 2 * 0.5, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assert_errors(errors=errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_sockets=6)
        cpu = tangible_factories.ConsolidatedCpuFactory(manufacturer='intel')
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Number of sockets is more than the specified minimum'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.physical_machine_host(abstract_machine, max_number_of_sockets)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=2, number_of_sockets=2)
        cpu = tangible_factories.ConsolidatedCpuFactory(manufacturer='amd')
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Cpu manufacturer field is "amd" - output and errors are populated'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine, max_number_of_sockets)
            self.assertEqual(physical_machine.number_of_cpus, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assert_errors(errors=errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=2, number_of_sockets=2)
        cpu = tangible_factories.ConsolidatedCpuFactory(manufacturer='intel')
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Get occupied sockets for SE - only output is populated'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine, max_number_of_sockets)
            self.assertEqual(physical_machine.number_of_cpus, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

        max_number_of_sockets = 2
        with self.subTest('Get occupied sockets for SE1-2 - only output is populated'):
            quantity, grouper, errors = metric_functions.physical_machine_host(abstract_machine, max_number_of_sockets)
            self.assertEqual(physical_machine.number_of_cpus, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

        physical_configuration = infrastructure_factories.ConsolidatedPhysicalConfigurationFactory()
        self.db.save_relation(physical_machine, relations.Has(), physical_configuration)
        with self.subTest('Physical Machine has Physical Configuration from LPAR and thus Inapplicable'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.physical_machine_host(abstract_machine)

    def test_oracle_cloud_ocpu(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)
        ocpu_denominator = 2

        with self.subTest('Abstract machine doesn not have "refers to" relation with cloud configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.oracle_cloud_ocpu(abstract_machine, ocpu_denominator)

        cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            provider=None,
            ocpu=None,
        )
        self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Cloud configuration provider and ocpu fields are not populated - default value used'):
            quantity, grouper, errors = metric_functions.oracle_cloud_ocpu(abstract_machine, ocpu_denominator)
            self.assertEqual(8 / 2, quantity)
            self.assertEqual(cloud_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            provider='spock',
            ocpu=2,
        )
        self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Cloud configuration provider is not "oracle"'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.oracle_cloud_ocpu(abstract_machine, ocpu_denominator)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
            provider='oracle',
            ocpu=2,
        )
        self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Get cloud ocpu - only output is populated'):
            quantity, grouper, errors = metric_functions.oracle_cloud_ocpu(abstract_machine, ocpu_denominator)
            self.assertEqual(cloud_configuration.ocpu / ocpu_denominator, quantity)
            self.assertEqual(cloud_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_vmware_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "refers to" relation with virtual configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_standalone_host(abstract_machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Virtual Configuration does not have "manages" relation with software component'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_standalone_host(abstract_machine)

        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        software_component_manages1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages1, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple software components found with "manages" relation with virtual configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.vmware_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Virtual Configuration does not have "has" relation with software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.vmware_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_has1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has1, relations.Has(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple software components found with "has" relation with virtual configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "is on" relation with software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.vmware_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple abstract machines have "is on" relation with software component'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.vmware_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version=None,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Abstract machine 1 does not have "is on" relation with physical machine and version is None - populate errors only',
        ):
            # For VMware host we change Inapplicable error (if AM is not physical) to Potential Error
            quantity, _, errors = metric_functions.vmware_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=1)

    def test_ovm_x86_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)
        self.db.save_relation(software_component, relations.Manages(), virtual_config)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'ovm_x86_standalone_host: Abstract Machine not "is on" a Physical Machine returns a PotentialError',
        ):
            quantity, grouper, errors = metric_functions.ovm_x86_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest(
            'ovm_x86_standalone_host: Abstract Machine "is on" a Physical Machine does not return a PotentialError',
        ):
            quantity, grouper, errors = metric_functions.ovm_x86_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_ovm_x86_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name='something')
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('cluster_name on virtual config populated results in an InapplicableError'):
            with self.assertRaises(exceptions.InapplicableError) as inapplicable_error:
                metric_functions.ovm_x86_sub_capacity(abstract_machine)
            self.assertIsInstance(inapplicable_error.exception.__cause__, exceptions.MissingRelationError)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        ovm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory(cpu_affinity='1-4,5,7-9')
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ovm_manager, relations.Manages(), virtual_config)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)
        self.db.save_relation(ovm_manager, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'ovm_x86_sub_capacity: Abstract Machine not "is on" a Physical Machine returns a PotentialError in errors',
        ):
            quantity, _, errors = metric_functions.ovm_x86_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        ovm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory(cpu_affinity=None)
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ovm_manager, relations.Manages(), virtual_config)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)
        self.db.save_relation(ovm_manager, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ovm_config.cpu_affinity is not populated raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError) as mde:
                metric_functions.ovm_x86_sub_capacity(abstract_machine)
                self.assertEqual(mde.field_name, 'cpu_affinity')

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        ovm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory(cpu_affinity='any')
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ovm_manager, relations.Manages(), virtual_config)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)
        self.db.save_relation(ovm_manager, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ovm_config.cpu_affinity is "any" raises InapplicableError'):
            with self.assertRaisesRegex(exceptions.InapplicableError, 'cpu_affinity'):
                metric_functions.ovm_x86_sub_capacity(abstract_machine)

    def test_ovm_x86_pool(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('cluster_name on VirtualConfiguration populated results in an InapplicableError'):
            with self.assertRaises(exceptions.InapplicableError) as inapplicable_error:
                metric_functions.ovm_x86_pool(abstract_machine)
            self.assertIsInstance(inapplicable_error.exception.__cause__, exceptions.MissingRelationError)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name='something')
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory(cpu_affinity=None)
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ovm_config, relations.IsA(), virtual_config)

        with mock.patch('licensing.metric_functions.get_oracle_cpu_core_factor') as mock_oracle_core_factor:
            mock_oracle_core_factor.return_value = 0.5, []
            for number_of_cpus in range(1, 5):
                ovm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
                abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
                physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                    number_of_cpus=number_of_cpus,
                    number_of_sockets=2,
                )
                cpu = tangible_factories.ConsolidatedCpuFactory(number_of_cores=8)
                self.db.save_relation(ovm_manager, relations.Manages(), virtual_config)
                self.db.save_relation(ovm_manager, relations.IsOn(), abstract_machine2)
                self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine)
                self.db.save_relation(physical_machine, relations.Contains(), cpu)

            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('ovm_x86_pool: test output for no max_number_of_sockets'):
                quantity, _, errors = metric_functions.ovm_x86_pool(abstract_machine)
                self.assertEqual([16, 12, 8, 4], quantity)
                self.assertEqual([], errors)

        with self.subTest('Collect one of each possible error for non-SE'):
            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name='something')
            ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory(cpu_affinity=None)
            self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
            self.db.save_relation(ovm_config, relations.IsA(), virtual_config)

            for number_of_cpus in range(1, 5):
                ovm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
                abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
                self.db.save_relation(ovm_manager, relations.Manages(), virtual_config)
                self.db.save_relation(ovm_manager, relations.IsOn(), abstract_machine2)

                if number_of_cpus == 1:
                    non_physical_id = abstract_machine2._id
                elif number_of_cpus == 2:
                    bad_physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                        number_of_cpus=None,
                        number_of_sockets=None,
                    )
                    # This cpu causes both the oracle core factor lookup error and multi chip module error
                    cpu = tangible_factories.ConsolidatedCpuFactory(number_of_cores=None, manufacturer='amd')
                    bad_cpu_id = cpu._id
                    all_defaults = defaults.get_defaults(bad_physical_machine)
                    all_defaults.update(defaults.get_defaults(cpu))
                    self.db.save_relation(abstract_machine2, relations.IsOn(), bad_physical_machine)
                    self.db.save_relation(bad_physical_machine, relations.Contains(), cpu)
                else:
                    physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                        number_of_cpus=number_of_cpus,
                        number_of_sockets=2,
                    )
                    cpu = tangible_factories.ConsolidatedCpuFactory(
                        number_of_cores=8,
                        manufacturer='intel',
                        family='xeon',
                        model='x5660',
                    )
                    self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine)
                    self.db.save_relation(physical_machine, relations.Contains(), cpu)

            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            quantity, _, errors = metric_functions.ovm_x86_pool(abstract_machine)
            error_messages = [str(error) for error in errors]
            self.assertIn(
                f'Warning! {non_physical_id} is not physical',
                error_messages,
            )
            self.assertIn(
                f'Warning! {bad_cpu_id} may use multichip modules',
                error_messages,
            )
            # error (MissingDataError) for number_of_cpus on Physical Machine
            self.assertIn(
                f'number_of_cpus field is missing in {bad_physical_machine._id}. Default value is '
                f"'{all_defaults['number_of_cpus']}'",
                error_messages,
            )
            # error (MissingDataError) for number_of_cores on Cpu
            self.assertIn(
                f"number_of_cores field is missing in {bad_cpu_id}. Default value is '{all_defaults['number_of_cores']}'",
                error_messages,
            )
            # error (MissingLookupValueError) for Oracle Cpu Core Factor lookup
            missing_lookup_errors = [error for error in errors if isinstance(error, exceptions.MissingLookupValueError)]
            self.assertEqual(1, len(missing_lookup_errors))
            missing_lookup_error = missing_lookup_errors[0]
            self.assertIn(
                f'For {bad_cpu_id}, using ',
                str(missing_lookup_error),
            )

        for max_number_of_sockets in [2, 4]:
            with self.subTest(max_number_of_sockets=max_number_of_sockets):
                quantity, _, errors = metric_functions.ovm_x86_pool(
                    abstract_machine,
                    max_number_of_sockets=max_number_of_sockets,
                )
                self.assertEqual([4, 3, 2], quantity)
                self.assertEqual(4, len(errors))
                error_messages = [str(error) for error in errors]
                # error (MissingDataError) for number_of_sockets on Physical Machine, defaults to number_of_cpus,
                # which in this case is the default (2)
                self.assertIn(
                    f"number_of_sockets field is missing in {bad_physical_machine._id}. Default value is '{all_defaults['number_of_cpus']}'",
                    error_messages,
                )

    def test_vmware_cluster(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "refers to" relation with virtual configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_cluster(abstract_machine)

        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Virtual Configuration does not have "manages" relation with software component'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_cluster(abstract_machine)

        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        software_component_manages1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages1, relations.Manages(), virtual_configuration)

        with self.subTest('Multiple software components found with "manages" relation with virtual configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.vmware_cluster(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name=None,
        )
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Virtual Configuration cluster_name field is not populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.vmware_cluster(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Virtual Configuration does not have "has" relation with ANY software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.vmware_cluster(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "is on" relation with software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.vmware_cluster(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple abstract machines have "is on" relation with software component'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.vmware_cluster(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version=None,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vulcan',
            name='spock',
            type=SoftwareComponentType.OTHER,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Software component version field is None and 3 fields different than expected - populate errors only',
        ):
            quantity, grouper, errors = metric_functions.vmware_cluster(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=3)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vulcan',
            name='spock',
            type=SoftwareComponentType.OTHER,
        )
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Software component version field is not in versions table and 3 fields different than expected - populate errors only',
        ):
            quantity, grouper, errors = metric_functions.vmware_cluster(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=3)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "is on" relation to physical machine - populate errors list'):
            quantity, grouper, errors = metric_functions.vmware_cluster(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name='spock',
        )
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        vmware_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(vmware_manager, relations.Manages(), virtual_configuration)
        self.db.save_relation(vmware_manager, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('All fields available - calculate output'):
            quantity, grouper, errors = metric_functions.vmware_cluster(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(virtual_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            cluster_name='spock',
        )
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        vmware_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=3,
            number_of_sockets=5,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        cpu1 = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=9,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(vmware_manager, relations.Manages(), virtual_configuration)
        self.db.save_relation(vmware_manager, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component1, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component1, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine1)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(physical_machine1, relations.Contains(), cpu1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple components, all fields available - calculate output'):
            quantity, grouper, errors = metric_functions.vmware_cluster(abstract_machine)
            self.assertEqual((2 * 8 * 0.5) + (3 * 9 * 0.5), quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(virtual_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_vmware_vcenter(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='1.2.3.4.5',
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Version of software component manager not in lookup table'):
            with self.assertRaises(exceptions.InapplicableError):
                quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version=None,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='startrek',
            name='spock',
            type=SoftwareComponentType.DATABASE,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('SC manager version field missing and SC fields not as expected - populate errors '):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual(vcenter_abstract_machine.hostname or vcenter_abstract_machine._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=3)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'SC manager version field missing, fields required for calcs are None - use defaults, populate errors and output',
        ):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(vcenter_abstract_machine.hostname or vcenter_abstract_machine._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=5, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "is on" relation to physical machine - populate errors list'):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual(vcenter_abstract_machine.hostname or vcenter_abstract_machine._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('All fields available - calculate output'):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(vcenter_abstract_machine.hostname or vcenter_abstract_machine._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        virtual_configuration1 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_has1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )
        cpu1 = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has1, relations.Has(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has1, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine1)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(physical_machine1, relations.Contains(), cpu1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Multiple components, fields required for calcs are None - use defaults, populate errors and output',
        ):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual(2 * (2 * 8 * 0.5), quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(vcenter_abstract_machine.hostname or vcenter_abstract_machine._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=10, expected_missing_lookup_value_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        virtual_configuration1 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_has1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=3,
            number_of_sockets=5,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        cpu1 = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=9,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has1, relations.Has(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has1, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine1)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(physical_machine1, relations.Contains(), cpu1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Multiple components, all fields available - calculate output'):
            quantity, grouper, errors = metric_functions.vmware_vcenter(abstract_machine)
            self.assertEqual((2 * 8 * 0.5) + (3 * 9 * 0.5), quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(vcenter_abstract_machine.hostname, grouper)
            self.assertEqual([], errors)

    def test_vmware_all_vcenters(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='5.1',
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Version of software component manager not in ALL_VCENTERS_LICENSING lookup table'):
            with self.assertRaises(exceptions.InapplicableError):
                quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version=None,
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='startrek',
            name='spock',
            type=SoftwareComponentType.DATABASE,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'SC manager version field missing and SC fields not as expected - use default value and populate errors ',
        ):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual('all vCenters', grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=3)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='7.0.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'SC manager version field missing, fields required for calcs are None - use defaults, populate errors and output',
        ):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual('all vCenters', grouper)
            self.assert_errors(errors, expected_missing_data_errors=5, expected_missing_lookup_value_errors=1)

    def test_vmware_vcenter_all_single_components_no_relation_to_physical_machine(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vcenter_abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='7.0.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.IsOn(), vcenter_abstract_machine)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine does not have "is on" relation to physical machine - populate errors list'):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual('all vCenters', grouper)
            self.assert_errors(errors, expected_potential_errors=1)

    def test_vmware_vcenter_all_single_components_with_data(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='7.0.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('All fields available - calculate output'):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual('all vCenters', grouper)
            self.assertEqual([], errors)

    def test_vmware_vcenter_all_multiple_components_with_data(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        virtual_configuration1 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        vmware_virtual_configuration1 = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='7.0.0',
        )
        software_component_manages1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='7.0.0',
        )
        # This Software Component is created to force missing relation error
        infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='6.0',
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_has1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=4,
        )
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=3,
            number_of_sockets=5,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        cpu1 = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=9,
        )
        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(vmware_virtual_configuration1, relations.IsA(), virtual_configuration1)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages1, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has1, relations.Has(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has1, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine1)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(physical_machine1, relations.Contains(), cpu1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Multiple components, SC manager version field missing, fields required for calcs are None - use defaults, populate errors and output',
        ):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual((2 * 8 * 0.5) + (3 * 9 * 0.5), quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual('all vCenters', grouper)
            self.assert_errors(errors, expected_missing_relation_errors=1)

    def test_vmware_vcenter_all_multiple_components_without_data(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        virtual_configuration1 = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        vmware_virtual_configuration1 = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        software_component_manages = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version=None,
        )
        software_component_manages1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=SoftwareComponentType.OTHER,
            version='6.0',  # version must be present to be seen by get_all_vcenter_software_components_with_version
        )
        software_component_has = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_has1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )
        cpu1 = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            manufacturer=None,
            model=None,
            family=None,
            number_of_cores=None,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(vmware_virtual_configuration1, relations.IsA(), virtual_configuration1)
        self.db.save_relation(software_component_manages, relations.Manages(), virtual_configuration)
        self.db.save_relation(software_component_manages1, relations.Manages(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.Has(), virtual_configuration)
        self.db.save_relation(software_component_has1, relations.Has(), virtual_configuration1)
        self.db.save_relation(software_component_has, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component_has1, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine1)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(physical_machine1, relations.Contains(), cpu1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Multiple components, SC manager version field missing, fields required for calcs are None - use defaults, populate errors and output',
        ):
            quantity, grouper, errors = metric_functions.vmware_all_vcenters(abstract_machine)
            self.assertEqual(2 * (2 * 8 * 0.5), quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual('all vCenters', grouper)
            self.assert_errors(errors, expected_missing_data_errors=11, expected_missing_lookup_value_errors=2)

    def test_ovm_sparc_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a LDOM configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        ldom_configuration1 = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(ldom_configuration1, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is related to more than one LDOM configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='not.ldom.manager',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration does not have a Manages relation to a ldom manager software component'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component1, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration is related to more than one ldom manager software component'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ldom manager software component does not have an IsOn relation to an AM'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory()
        physical_machine2 = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine1)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('The ldom manager software component is related to more than one abstract machine'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_standalone_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not physical'):
            quantity, grouper, errors = metric_functions.ovm_sparc_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)

    def test_ovm_sparc_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a LDOM configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='not.ldom.manager',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration does not have a Manages relation to a ldom manager software component'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
        )
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component1, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration is related to more than one ldom manager software component'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        ldom_configuration1 = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
        self.db.save_relation(ldom_configuration1, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is related to more than one LDOM configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='not-whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration cpu field is not "whole-core"'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=None,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LDOM Configuration max_cores field is not populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='1',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ldom manager software component version is less than 2'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ldom manager software component does not have an IsOn relation to an AM'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine1 = tangible_factories.ConsolidatedPhysicalMachineFactory()
        physical_machine2 = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine2)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine1)
        self.db.save_relation(abstract_machine2, relations.IsOn(), physical_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('The ldom manager software component is related to more than one abstract machine'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version=None,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Abstract machine is not physical and ldom manager software component version field is not populated',
        ):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=2,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=None,
            number_of_cpus=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Physical machine number_of_sockets and number_of_cpus fields are not populated - default values used',
        ):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(
                abstract_machine,
                max_number_of_sockets=4,
            )
            self.assertEqual(2 / 8, quantity)
            self.assertEqual(ldom_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine is not related to a CPU'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=4,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(ldom_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=4,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='amd',
            model='7101',
            family='epyc',
            number_of_cores=8,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(ldom_configuration._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=2,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=None,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('CPU number_of_cores field is not populated - default value used'):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(
                abstract_machine,
                max_number_of_sockets=4,
            )
            self.assertEqual(2 / 8, quantity)
            self.assertEqual(ldom_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=6,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is greater than 4'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine, max_number_of_sockets=4)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is greater than 2'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ovm_sparc_sub_capacity(abstract_machine, max_number_of_sockets=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=4,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores / number_of_cores - SE1-2'):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(
                abstract_machine,
                max_number_of_sockets=4,
            )
            self.assertEqual(2, quantity)
            self.assertEqual(ldom_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=4,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=1,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
        )
        self.db.save_relation(ldom_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores / number_of_cores - SE1-2'):
            quantity, grouper, errors = metric_functions.ovm_sparc_sub_capacity(
                abstract_machine,
                max_number_of_sockets=2,
            )
            self.assertEqual(2, quantity)
            self.assertEqual(ldom_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_solaris_zone_in_ovm_sparc_sub_capacity(self):
        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        ldom_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )

        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), ldom_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), ldom_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        self.db.save_relation(host_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)

        zone_machine = self.get_related_and_clear_caches(zone_machine)
        quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        # total_cores comes from ldom_configuration.max_cores (zone_pool_configuration has no pset_configuration,
        # so pset_found is False and the PSET-capped check is skipped)
        self.assertEqual(8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
        self.assertEqual(ldom_configuration._id, grouper)
        self.assertEqual([], errors)

        ldom_machine = self.get_related_and_clear_caches(ldom_machine)
        ldom_quantity, ldom_grouper, ldom_errors = metric_functions.ovm_sparc_sub_capacity(ldom_machine)
        self.assertEqual(quantity, ldom_quantity)
        self.assertEqual(ldom_configuration._id, ldom_grouper)
        self.assertEqual([], ldom_errors)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('Machine is not related to a Zone configuration with capped_cpus=None'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
            _conflicts=['capped_cpus'],
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('Zone configuration capped_cpus field has a conflict raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(zone_host_machine, relations.IsOn(), physical_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('Zone host abstract machine is directly on a physical machine - append InapplicableError'):
            quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assertEqual(1, len(errors))
            self.assertIsInstance(errors[0], exceptions.InapplicableError)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='fair-share',
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('LDOM configuration cpu field is not "whole-core"'):
            with self.assertRaisesRegex(exceptions.InapplicableError, 'cpu'):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=None,
            _conflicts=['max_cores'],
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('LDOM configuration max_cores field has a conflict raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('LDOM configuration max_cores field is not populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('Primary LDOM machine is not physical - append PotentialError'):
            quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(max=4)
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        self.db.save_relation(host_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('Zone Pool Configuration has a capped Pset Configuration raises InapplicableError'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(max=None)
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        self.db.save_relation(host_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest(
            'Zone Pool Configuration has an uncapped Pset Configuration - falls back to LDOM max_cores',
        ):
            quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)
            self.assertEqual(8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(ldom_configuration._id, grouper)
            self.assertEqual([], errors)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='amd',
            model='7111',
            family='epyc',
            number_of_cores=8,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        self.db.save_relation(host_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('CPU manufacturer is "amd" - populate potential error but still calculate quantity'):
            quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(zone_machine)
            self.assertEqual(8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(ldom_configuration._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        zone_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        solaris_software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        ldom_configuration = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
            max_cores=8,
        )
        ldom_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        host_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), zone_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(solaris_software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(solaris_software_component, relations.IsOn(), zone_host_machine)
        self.db.save_relation(ldom_configuration, relations.RefersTo(), zone_host_machine)
        self.db.save_relation(ldom_manager, relations.Manages(), ldom_configuration)
        self.db.save_relation(ldom_manager, relations.IsOn(), host_machine)
        self.db.save_relation(host_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        zone_machine = self.get_related_and_clear_caches(zone_machine)

        with self.subTest('max_number_of_sockets provided - calculate total_cores / cpu number_of_cores (SE)'):
            quantity, grouper, errors = metric_functions.solaris_zone_in_ovm_sparc_sub_capacity(
                zone_machine,
                max_number_of_sockets=4,
            )
            self.assertEqual(8 / 2, quantity)
            self.assertEqual(ldom_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_cloud_vcpu(self):
        for provider in ['amazon', 'microsoft', 'nonauthorised']:
            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=None,
            )
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Abstract machine is not related to a cloud configuration'):
                with self.assertRaises(exceptions.InapplicableError):
                    metric_functions.cloud_vcpu(abstract_machine, provider=provider)

            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=None,
                hyperthreading=None,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(
                'Cloud configuration provider, hyperthreading and abstract machine number_of_logical_processors '
                'fields are not populated - use default values provider unknown hence raise Inapplicable error',
            ):
                with self.assertRaises(exceptions.InapplicableError):
                    metric_functions.cloud_vcpu(abstract_machine, provider=provider)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider='oracle',
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(f'Cloud configuration provider field is not {provider}'):
                with self.assertRaises(exceptions.InapplicableError):
                    metric_functions.cloud_vcpu(abstract_machine, provider=provider)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=None,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
                hyperthreading=None,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(
                'Cloud configuration hyperthreading and abstract machine number_of_logical_processors fields are '
                'not populated - use default values',
            ):
                quantity, grouper, errors = metric_functions.cloud_vcpu(abstract_machine, provider=provider)
                self.assertEqual(4, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_missing_data_errors=2, expected_potential_errors=1)
                else:
                    self.assert_errors(errors, expected_missing_data_errors=2)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=4,
            )
            cloud_configuration = infrastructure.ConsolidatedCloudConfiguration(
                provider=provider,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Cloud configuration hyperthreading field is not populated - use default value'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(abstract_machine, provider=provider)
                self.assertEqual(2, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_missing_data_errors=1, expected_potential_errors=1)
                else:
                    self.assert_errors(errors, expected_missing_data_errors=1)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=4,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
                hyperthreading=False,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Calculate number_of_logical_processors'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(abstract_machine, provider=provider)
                self.assertEqual(4, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_potential_errors=1)
                else:
                    self.assertEqual([], errors)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=4,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
                hyperthreading=True,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Calculate number_of_logical_processors / 2'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(abstract_machine, provider=provider)
                self.assertEqual(2, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_potential_errors=1)
                else:
                    self.assertEqual([], errors)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=15,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(
                'Abstract machine number_of_logical_processors is not compatible with the cloud machine name',
            ):
                with self.assertRaises(exceptions.InapplicableError):
                    metric_functions.cloud_vcpu(abstract_machine, provider=provider, max_number_of_logical_processors=8)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=9,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Calculate number_of_logical_processors / 4'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(
                    abstract_machine,
                    provider=provider,
                    max_number_of_logical_processors=16,
                )
                self.assertEqual(2.25, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_potential_errors=1)
                else:
                    self.assertEqual([], errors)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=8,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Calculate number_of_logical_processors / 4'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(
                    abstract_machine,
                    provider=provider,
                    max_number_of_logical_processors=8,
                )
                self.assertEqual(2, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_potential_errors=1)
                else:
                    self.assertEqual([], errors)

            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
                number_of_logical_processors=3,
            )
            cloud_configuration = infrastructure_factories.ConsolidatedCloudConfigurationFactory(
                provider=provider,
            )
            self.db.save_relation(cloud_configuration, relations.RefersTo(), abstract_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest('Calculate SE with minimum 1 PROC, number_of_logical_processors / 4'):
                quantity, grouper, errors = metric_functions.cloud_vcpu(
                    abstract_machine,
                    provider=provider,
                    max_number_of_logical_processors=8,
                )
                self.assertEqual(1, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                if provider == 'nonauthorised':
                    self.assert_errors(errors, expected_potential_errors=1)
                else:
                    self.assertEqual([], errors)

    def test_solaris_zone_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a Zone configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

        software_component_os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='bashir',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component_db = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sunos',
            type=SoftwareComponentType.DATABASE,
        )
        self.db.save_relation(software_component_os, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component_db, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component with correct name and type'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is not on an abstract machine'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('The abstract machine related to the software component is not physical'):
            quantity, grouper, errors = metric_functions.solaris_zone_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(software_component1, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is managed by multiple matching software components'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

        zone_configuration1 = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        self.db.save_relation(zone_configuration1, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is related to more than one Zone configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_standalone_host(abstract_machine)

    def test_solaris_capped_zone(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a Zone configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_capped_zone(abstract_machine)

        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_capped_zone(abstract_machine)

        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
        )
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component with type "operating system"'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_capped_zone(abstract_machine)

        zone_configuration1 = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        self.db.save_relation(zone_configuration1, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is related to more than one Zone configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component1, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is related to more than one zone configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration capped_cpu field is not populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is not related to an abstract machine'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is related to more than one abstract machine'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('The abstract machine related to the software component is not physical'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('There is no CPU related to the physical machine'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_capped_zone(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=8,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            manufacturer=None,
            threads_per_core=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Fields not populated for physical machine and cpu manufacturer - default values used'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine)
            self.assertEqual(8 / 2 * 0.5, quantity)
            self.assertEqual(zone_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2, expected_missing_lookup_value_errors=1)

        # Not SE edition
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
            threads_per_core=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate capped_cpus * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine)
            self.assertEqual(10 / 2 * 0.5, quantity)
            self.assertEqual(zone_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=None,
            threads_per_core=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('CPU number_of_cores field is not populated - default values are used'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(10 / 2 / 8, quantity)
            self.assertEqual(zone_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is greater than 2'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_capped_zone(abstract_machine, max_number_of_sockets=2)

        # SE edition, max_no_of_sockets=4
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            threads_per_core=2,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores / number_of_cores'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(10 / 2 / 2, quantity)
            self.assertEqual(zone_configuration._id, grouper)
            self.assertEqual([], errors)

        # SE1-2 edition, max_no_of_sockets=2
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=1,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            threads_per_core=2,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate max_cores / number_of_cores'):
            quantity, grouper, errors = metric_functions.solaris_capped_zone(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(10 / 2 / 2, quantity)
            self.assertEqual(zone_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_solaris_zone_pset(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a Zone configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine)

        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_configuration1 = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration1, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is related to more than one Zone configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=123,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration capped_cpu field is populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a Zone Pool Configuration'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        zone_pool_configuration1 = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is related to more than one Zone Pool Configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a Pset Configuration'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        pset_configuration1 = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration related to more than one Pset Configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='pippo',
            type=SoftwareComponentType.DATABASE,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Zone configuration is not related to a software component with type "operating system"'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component1, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is related to more than one zone configuration'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is not related to an abstract machine'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine2)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Software component is related to more than one abstract machine'):
            with self.assertRaises(exceptions.CardinalityError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('The abstract machine related to the software component is not physical'):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertEqual(1, len(errors))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('There is no CPU related to the physical machine'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=None,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Pset configuration max field is not populated'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=65536,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Pset configuration max field indicates that there is no pset size limit'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=2,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            manufacturer=None,
            threads_per_core=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Fields not populated for physical machine and cpu manufacturer and threads_per_core - default values used',
        ):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine)
            self.assertEqual((2 / 2) * 0.5, quantity)
            self.assertEqual(pset_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=8,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='ibm',
            model='spock',
            family='power5',
            number_of_cores=8,
            threads_per_core=2,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('(Calculate pset max / threads_per_core) * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine)
            self.assertEqual((8 / 2) * 0.75, quantity)
            self.assertEqual(pset_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=None,
            threads_per_core=None,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('CPU number_of_cores and threads_per_core fields are not populated - default values used'):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine, max_number_of_sockets=4)
            self.assertEqual((10 / 2) / 8, quantity)
            self.assertEqual(pset_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=5,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is greater than 4'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine, max_number_of_sockets=4)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=3,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is greater than 2'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.solaris_zone_pset(abstract_machine, max_number_of_sockets=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            threads_per_core=8,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate (max / threads_per_core) / number_of_cores'):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine, max_number_of_sockets=4)
            self.assertEqual((10 / 8) / 2, quantity)
            self.assertEqual(pset_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(
            capped_cpus=None,
        )
        zone_pool_configuration = infrastructure_factories.ConsolidatedZonePoolConfigurationFactory()
        pset_configuration = infrastructure_factories.ConsolidatedPsetConfigurationFactory(
            max=10,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='oracle',
            name='sunos',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        abstract_machine1 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=1,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            threads_per_core=8,
        )
        self.db.save_relation(zone_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(zone_configuration, relations.PointsTo(), zone_pool_configuration)
        self.db.save_relation(zone_pool_configuration, relations.PointsTo(), pset_configuration)
        self.db.save_relation(software_component, relations.Manages(), zone_configuration)
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine1)
        self.db.save_relation(abstract_machine1, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate (max / threads_per_core) / number_of_cores'):
            quantity, grouper, errors = metric_functions.solaris_zone_pset(abstract_machine, max_number_of_sockets=2)
            self.assertEqual((10 / 8) / 2, quantity)
            self.assertEqual(pset_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_ibm_lpar_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to an LPAR configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ibm_lpar_host(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not physical'):
            quantity, grouper, errors = metric_functions.ibm_lpar_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertIsNone(grouper)
            self.assert_errors(errors, expected_potential_errors=1)

    def test_ibm_lpar(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to an LPAR configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ibm_lpar(abstract_machine)

        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            type=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration field type is not populated'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            mode=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration field mode is not populated'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            mode='cupboard',
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration field mode is not in ["capped", "uncapped"]'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration field entitled_capacity is not populated'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration field online_virtual_cpus is not populated'):
            with self.assertRaises(exceptions.MissingDataError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            mode='capped',
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a physical machine'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine is not related to a CPU'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.ibm_lpar(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=4,
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            manufacturer=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU manufacturer - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=4,
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            number_of_cores=2,
            family=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU family - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=4,
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            number_of_cores=2,
            model=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU model - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            mode='capped',
            entitled_capacity=8,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='ibm',
            model='spock',
            family='power5',
            number_of_cores=4,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate entitled_capacity * oracle_core_factor - CPU manufacturer field is "amd"'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(8 * 0.75, quantity)  # 0.75 comes from Oracle Core Factor table
            self.assertEqual(lpar_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=8,
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='ibm',
            model='spock',
            family='power5',
            number_of_cores=6,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate entitled_capacity * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(8 * 0.75, quantity)  # 0.75 comes from Oracle Core Factor table
            self.assertEqual(lpar_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='sun',
            model='t2',
            family='ultrasparc',
            number_of_cores=6,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate online_virtual_cpus * oracle_core_factor'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine)
            self.assertEqual(16 * 0.75, quantity)  # 0.75 comes from Oracle Core Factor table
            self.assertEqual(lpar_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=4,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Physical machine number_of_cpus and number_of_sockets fields are not populated - default values used',
        ):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(16 / 4, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=None,
            number_of_cpus=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=6,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Physical machine number_of_sockets and number_of_cpus fields are not populated - default values used',
        ):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(16 / 6, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=8,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=6,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical Machine field number_of_sockets is higher than maximum'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=4)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('CPU number_of_cores field is not populated - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(16 / 8, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1)

        # SE edition, capped
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            entitled_capacity=16,
            mode='capped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=2,
            number_of_cpus=2,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=16,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate entitled_capacity / number_of_cores'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(1, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory(
            online_virtual_cpus=16,
            mode='uncapped',
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_sockets=2,
            number_of_cpus=2,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate online_virtual_cpus / number_of_cores'):
            quantity, grouper, errors = metric_functions.ibm_lpar(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(2, quantity)
            self.assertEqual(lpar_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_ibm_lpar_cpu_pool(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to an LPAR configuration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ibm_lpar_cpu_pool(abstract_machine)

        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('LPAR Configuration is not related to a CpuPoolConfiguration'):
            with self.assertRaises(exceptions.InapplicableError):
                metric_functions.ibm_lpar_cpu_pool(abstract_machine)

        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory()
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is not related to a physical machine'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine)
            self.assertEqual(0, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine is not related to a CPU'):
            with self.assertRaises(exceptions.MissingRelationError):
                metric_functions.ibm_lpar_cpu_pool(abstract_machine)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=8,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=2,
            manufacturer=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU manufacturer - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine)
            self.assertEqual(8 * 0.5, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=8,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            number_of_cores=2,
            manufacturer='spock',
            model=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU model - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine)
            self.assertEqual(8 * 0.5, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=8,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            _conflicts=[],
            number_of_cores=2,
            manufacturer='spock',
            model='officer',
            family=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Field not populated for CPU model - default values used'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine)
            self.assertEqual(8 * 0.5, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1, expected_missing_lookup_value_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=4,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='amd',
            model='7111',
            family='epyc',
            number_of_cores=4,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate entitled_capacity * oracle_core_factor - CPU manufacturer is AMD'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine)
            self.assertEqual(4 * 0.5, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_potential_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=4,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=None,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='amd',
            model='7111',
            family='epyc',
            number_of_cores=4,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Physical machine number_of_cpus and number_of_sockets fields are not populated - default values used',
        ):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(4 / 4, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=4,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=2,
            number_of_sockets=None,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=4,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Physical machine number_of_sockets field is not populated - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(4 / 4, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=4,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=6,
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=None,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('CPU number_of_cores field is not populated - default value used'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(4 / 8, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=1)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=8,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=6,
            number_of_sockets=4,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate active_cpu / number_of_cores'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine, max_number_of_sockets=4)
            self.assertEqual(1, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assertEqual([], errors)

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        lpar_configuration = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        cpu_pool_configuration = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory(
            active_cpus=4,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            number_of_cpus=6,
            number_of_sockets=2,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )
        self.db.save_relation(lpar_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(lpar_configuration, relations.PointsTo(), cpu_pool_configuration)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Calculate active_cpu / number_of_cores'):
            quantity, grouper, errors = metric_functions.ibm_lpar_cpu_pool(abstract_machine, max_number_of_sockets=2)
            self.assertEqual(0.5, quantity)
            self.assertEqual(cpu_pool_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_nup_per_client(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        quantity, grouper, errors = metric_functions.nup_per_client(abstract_machine, 5)
        self.assertEqual(5, quantity)
        self.assertEqual('client', grouper)
        self.assertEqual([], errors)

    def test_nup_per_processor(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            metric = metric_functions.npar_standalone_host
            quantity, grouper, errors = metric_functions.nup_per_processor(
                abstract_machine,
                metric=metric,
                minimum_nup=5,
            )
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine "is on" a Physical Machine, get minimum NUP quantity and no errors'):
            metric = metric_functions.npar_standalone_host
            quantity, grouper, errors = metric_functions.nup_per_processor(
                abstract_machine,
                metric=metric,
                minimum_nup=5,
            )
            self.assertEqual(20, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_nup_per_server(self):
        test_cases = {}
        test_cases['Abstract Machine is directly on Physical Machine'] = (None, None, None, None)

        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='oracle vm manager')
        abstract_machine2 = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        test_cases['OVM'] = (ovm_config, software_component, abstract_machine2, virtual_config)

        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='linux',
            publisher='oracle',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        test_cases['OLKVM'] = (kvm_config, software_component, managing_host, virtual_config)

        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        test_cases['VPAR'] = (vpar_config, software_component, managing_host, None)

        ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(
            cpu='whole-core',
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='ldom manager',
            version='2',
        )
        test_cases['LDOM'] = (ldom_config, software_component, None, None)

        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        test_cases['NPAR'] = (npar_config, None, None, None)

        for test_name, test_variables in test_cases.items():
            config, software_component, managing_host, virtual_config = test_variables
            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

            if config:
                # OVM, OLKVM
                if software_component and managing_host and virtual_config:
                    self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
                    self.db.save_relation(config, relations.IsA(), virtual_config)
                    self.db.save_relation(software_component, relations.Manages(), virtual_config)
                    self.db.save_relation(software_component, relations.IsOn(), managing_host)
                # VPAR
                elif software_component and managing_host:
                    self.db.save_relation(config, relations.RefersTo(), abstract_machine)
                    self.db.save_relation(software_component, relations.Manages(), config)
                    self.db.save_relation(software_component, relations.IsOn(), managing_host)
                # LDOM
                elif software_component:
                    self.db.save_relation(config, relations.RefersTo(), abstract_machine)
                    self.db.save_relation(software_component, relations.Manages(), config)
                    self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
                # NPAR
                else:
                    self.db.save_relation(config, relations.RefersTo(), abstract_machine)

            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(
                f'{test_name} - Abstract Machine not "is on" a Physical Machine returns a PotentialError',
            ):
                quantity, grouper, errors = metric_functions.nup_per_server(abstract_machine, minimum_nup=10)
                self.assertEqual(0, quantity)
                self.assert_errors(errors, expected_potential_errors=1)
                self.assertIn('is not related to a physical machine', str(errors[0]))

            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                number_of_cpus=1,
                number_of_sockets=4,
            )
            if managing_host:
                self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
            else:
                self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
            abstract_machine = self.get_related_and_clear_caches(abstract_machine)

            with self.subTest(f'{test_name} - Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
                quantity, grouper, errors = metric_functions.nup_per_server(abstract_machine, minimum_nup=10)
                self.assertEqual(10, quantity)
                self.assertEqual(abstract_machine._id, grouper)
                self.assertEqual([], errors)

    def test_floating_machine_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract machine is a floating machine - return default output and errors'):
            quantity, grouper, errors = metric_functions.floating_machine_host(abstract_machine)
            self.assertEqual(2 * 8 * 0.5, quantity)
            self.assertEqual(abstract_machine._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=5, expected_missing_lookup_value_errors=1)

        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest(
            'Abstract machine is a floating machine, maximum number of sockets is 4 - return default output and errors',
        ):
            quantity, grouper, errors = metric_functions.floating_machine_host(
                abstract_machine,
                max_number_of_sockets=4,
            )
            self.assertEqual(2, quantity)
            self.assertEqual(abstract_machine._id, grouper)
            self.assert_errors(errors, expected_missing_data_errors=2)

    def test_oracle_linux_kvm_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='linux',
            publisher='oracle',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)
        self.db.save_relation(software_component, relations.Manages(), virtual_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            quantity, grouper, errors = metric_functions.oracle_linux_kvm_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest('Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.oracle_linux_kvm_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_oracle_linux_kvm_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        kvm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='linux',
            publisher='oracle',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory(cpu_affinity='1-4,5,7-9')
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(kvm_manager, relations.Manages(), virtual_config)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)
        self.db.save_relation(kvm_manager, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError in errors'):
            quantity, _, errors = metric_functions.oracle_linux_kvm_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(cluster_name=None)
        kvm_manager = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='linux',
            publisher='oracle',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory(cpu_affinity=None)
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(kvm_manager, relations.Manages(), virtual_config)
        self.db.save_relation(kvm_config, relations.IsA(), virtual_config)
        self.db.save_relation(kvm_manager, relations.IsOn(), managing_host)
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('kvm_config.cpu_affinity is not populated raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError) as mde:
                metric_functions.oracle_linux_kvm_sub_capacity(abstract_machine)
                self.assertEqual(mde.field_name, 'cpu_affinity')

    def test_npar_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            quantity, grouper, errors = metric_functions.npar_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.npar_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_npar_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), abstract_machine)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError in errors'):
            quantity, _, errors = metric_functions.npar_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        npar_config = infrastructure_factories.ConsolidatedNparConfigurationFactory(cpu_ok=None, cpu_max=None)
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(npar_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('npar_config.cpu_ok and npar_config.cpu_max are not populated raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError) as mde:
                metric_functions.npar_sub_capacity(abstract_machine)
                self.assertEqual(mde.field_name, 'cpu_max')

    def test_vpar_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), vpar_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            quantity, grouper, errors = metric_functions.vpar_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest('Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.vpar_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_vpar_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), vpar_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError in errors'):
            quantity, _, errors = metric_functions.vpar_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        vpar_config = infrastructure_factories.ConsolidatedVparConfigurationFactory(cpu_max=None)
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='vpar application software',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(vpar_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), vpar_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('vpar_config.cpu_max is not populated raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError) as mde:
                metric_functions.vpar_sub_capacity(abstract_machine)
                self.assertEqual(mde.field_name, 'cpu_max')

    def test_ivm_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_config = infrastructure_factories.ConsolidatedIvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='integrity virtual machine',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(ivm_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ivm_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            quantity, grouper, errors = metric_functions.ivm_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest('Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.ivm_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_ivm_sub_capacity(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_config = infrastructure_factories.ConsolidatedIvmConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='integrity virtual machine',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(ivm_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ivm_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError in errors'):
            quantity, _, errors = metric_functions.ivm_sub_capacity(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ivm_config = infrastructure_factories.ConsolidatedIvmConfigurationFactory(cpu_max=None)
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='integrity virtual machine',
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory()
        self.db.save_relation(ivm_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(software_component, relations.Manages(), ivm_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('ivm_config.cpu_max is not populated raises MissingDataError'):
            with self.assertRaises(exceptions.MissingDataError) as mde:
                metric_functions.ivm_sub_capacity(abstract_machine)
                self.assertEqual(mde.field_name, 'cpu_max')

    def test_hyper_v_standalone_host(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        hyper_v_config = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OTHER,
            name='hyper-v',
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(hyper_v_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(hyper_v_config, relations.IsA(), virtual_config)
        self.db.save_relation(software_component, relations.Has(), virtual_config)
        self.db.save_relation(software_component, relations.Has(), hyper_v_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('Abstract Machine not "is on" a Physical Machine returns a PotentialError'):
            quantity, grouper, errors = metric_functions.hyper_v_standalone_host(abstract_machine)
            self.assertEqual(0, quantity)
            self.assert_errors(errors, expected_potential_errors=1)
            self.assertIn('is not physical', str(errors[0]))

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest('Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.hyper_v_standalone_host(abstract_machine)
            self.assertEqual(4, quantity)
            self.assertEqual(physical_machine._id, grouper)
            self.assertEqual([], errors)

    def test_hard_partitioned_vm(self):
        desired_allocated_cores = 6
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        virtual_config = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        generic_virtual_configuration = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory(
            oracle_classification=infrastructure.OracleClassification.HARD,
            allocated_cores=desired_allocated_cores,
        )
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.OTHER,
        )
        managing_host = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(virtual_config, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.IsA(), virtual_config)
        self.db.save_relation(software_component, relations.Has(), generic_virtual_configuration)
        self.db.save_relation(software_component, relations.Has(), virtual_config)
        self.db.save_relation(software_component, relations.IsOn(), managing_host)
        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(number_of_cpus=1, number_of_sockets=4)
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            manufacturer='intel',
            family='xeon',
            model='e5123',
        )
        self.db.save_relation(managing_host, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.get_related_and_clear_caches()

        with self.subTest('Hard Partitioned Abstract Machine "is on" a Physical Machine, get quantity and no errors'):
            quantity, grouper, errors = metric_functions.hard_partitioned_vm(abstract_machine)
            self.assertEqual(desired_allocated_cores * 0.5, quantity)
            self.assertEqual(abstract_machine._id, grouper)
            self.assertEqual([], errors)

    def test_soft_partitioned_vm(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        generic_virtual_configuration = infrastructure_factories.ConsolidatedGenericVirtualConfigurationFactory(
            oracle_classification=infrastructure.OracleClassification.SOFT,
        )
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()

        # 2 separate software_components that will be on each AM
        software_components = infrastructure_factories.ConsolidatedSoftwareComponentFactory.create_batch(
            2,
            name='generic hypervisor',
            type=SoftwareComponentType.OTHER,
        )
        host_abstract_machines = infrastructure_factories.ConsolidatedAbstractMachineFactory.create_batch(2)

        # 2 separate physical_machines that will host each AM
        physical_machines = tangible_factories.ConsolidatedPhysicalMachineFactory.create_batch(
            2,
            number_of_cpus=2,
            number_of_sockets=4,
        )

        cpus = tangible_factories.ConsolidatedCpuFactory.create_batch(
            2,
            manufacturer='intel',
            model='platinum 9211',
            family='xeon',
            number_of_cores=8,
        )

        self.db.save_relation(virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.RefersTo(), abstract_machine)
        self.db.save_relation(generic_virtual_configuration, relations.IsA(), virtual_configuration)
        self.db.save_relation(software_components[0], relations.Has(), generic_virtual_configuration)

        hosts = zip(software_components, host_abstract_machines, physical_machines, cpus, strict=True)
        for software_component, host_abstract_machine, physical_machine, cpu in hosts:
            self.db.save_relation(software_component, relations.Has(), virtual_configuration)
            self.db.save_relation(software_component, relations.IsOn(), host_abstract_machine)
            self.db.save_relation(host_abstract_machine, relations.IsOn(), physical_machine)
            self.db.save_relation(physical_machine, relations.Contains(), cpu)

        abstract_machine = self.get_related_and_clear_caches(abstract_machine)

        with self.subTest('All fields available - calculate output'):
            quantity, grouper, errors = metric_functions.soft_partitioned_vm(abstract_machine)
            # 2 physical machines * 2 cpus per machine * 8 cores * 0.5 core factor
            self.assertEqual(2 * 2 * 8 * 0.5, quantity)  # 0.5 comes from Oracle Core Factor table
            self.assertEqual(virtual_configuration._id, grouper)
            self.assertEqual([], errors)

    def test_individual(self):
        individual = tangible_factories.ConsolidatedIndividualFactory()

        quantity, grouper, errors = metric_functions.individual(individual)
        self.assertEqual(1, quantity)
        self.assertEqual(individual._id, grouper)
        self.assertEqual([], errors)
