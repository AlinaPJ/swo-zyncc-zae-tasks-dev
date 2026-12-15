# %%
from zae_data_models import consolidation_model_list, files, infrastructure, relations, tag

from taskrunner.test.factories import hardware_models_factories, infrastructure_factories, tangible_factories
from taskrunner.test.utils import ArangoZaeTestCase

from licensing import defaults
from licensing.publishers import Publisher


class GetDefaultsTestCase(ArangoZaeTestCase):
    def test_get_defaults(self):
        for model_class in consolidation_model_list:
            if model_class in tag.consolidated_model_list:
                # The Tag model only has required fields, so defaults would not apply
                continue

            with self.subTest(f'Defaults have valid fields and values for the {model_class.__name__} model'):
                model_class(**defaults.get_defaults(model_class()))

        with self.subTest('Empty defaults for objects for which there are no defaults'):
            evidence_file = files.EvidenceFile()
            self.assertEqual(
                {},
                defaults.get_defaults(evidence_file),
            )

        with self.subTest('Defaults for empty AbstractMachine instance'):
            abstract_machine = infrastructure.ConsolidatedAbstractMachine()
            self.assertEqual(
                {
                    'number_of_logical_processors': 8,
                },
                defaults.get_defaults(abstract_machine),
            )

        with self.subTest('Defaults for AbstractMachine with random values'):
            abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
            self.assertEqual(
                {
                    'number_of_logical_processors': 8,
                },
                defaults.get_defaults(abstract_machine),
            )

        with self.subTest('No defaults for most SoftwareComponent'):
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory.build()
            self.assertEqual(
                {},
                defaults.get_defaults(software_component),
            )

        with self.subTest('Defaults depend on the name of the SoftwareComponent'):
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory.build(
                name='ldom manager',
            )
            self.assertEqual(
                {
                    'version': '2.0',
                },
                defaults.get_defaults(software_component, publisher=Publisher.ORACLE),
            )

        with self.subTest('Defaults depend on the publisher of the SoftwareComponent'):
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory.build(publisher='vmware')
            self.assertEqual(
                {
                    'version': '6.0',
                },
                defaults.get_defaults(software_component, publisher=Publisher.VMWARE),
            )

        with self.subTest('Defaults for unidentified Cpu'):
            cpu = tangible_factories.ConsolidatedCpuFactory.build()
            self.assertEqual(
                {
                    'family': 'unknown',
                    'manufacturer': 'unknown',
                    'model': 'unknown',
                    'number_of_cores': 8,
                    'threads_per_core': 2,
                },
                defaults.get_defaults(cpu),
            )

        with self.subTest('Defaults from related CpuModel'):
            cpu_model = hardware_models_factories.CpuModelFactory()
            cpu = tangible_factories.ConsolidatedCpuFactory()
            self.db.save_relation(cpu_model, relations.Identifies(), cpu)
            self.assertEqual(
                cpu_model.dict(),
                defaults.get_defaults(cpu),
            )

        with self.subTest('Defaults for unidentified PhysicalMachine with unknown number of cpus'):
            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory.build(number_of_cpus=None)
            self.assertEqual(
                {
                    'number_of_cpus': 2,
                    'number_of_sockets': 2,
                },
                defaults.get_defaults(physical_machine),
            )

        with self.subTest('Defaults for unidentified PhysicalMachine can depend on other values on the model'):
            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory.build()
            self.assertEqual(
                {
                    'number_of_sockets': physical_machine.number_of_cpus,
                },
                defaults.get_defaults(physical_machine),
            )

        with self.subTest('Defaults from related PhysicalMachineModel'):
            physical_machine_model = hardware_models_factories.PhysicalMachineModelFactory()
            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
            self.db.save_relation(physical_machine_model, relations.Identifies(), physical_machine)
            self.assertEqual(
                physical_machine_model.dict(),
                defaults.get_defaults(physical_machine),
            )
