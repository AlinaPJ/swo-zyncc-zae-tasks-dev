# %%
from zae_data_models import infrastructure, relations, tangible

from taskrunner.test.factories import infrastructure_factories, tangible_factories
from taskrunner.test.utils import ArangoZaeTestCase

from augmentation import automatic_augmentation


class AutomaticAugmentationTest(ArangoZaeTestCase):
    def test_augment_machine(self):
        sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='ldom_manager')

        self.db.save_relation(ldom_config, relations.RefersTo(), sparc_machine)
        self.db.save_relation(software_component, relations.IsOn(), sparc_machine)

        with self.subTest(
            'SPARC machine with zero physical machines updates unaugmented_machines and no update to unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                sparc_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='SPARC',
            )

            self.assertEqual(set(), unknown_lookup_values)
            self.assertEqual({sparc_machine}, unaugmented_machines)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='unaugmented',
            model='foo',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='foo',
            model='bar',
            speed=1000,
        )

        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(sparc_machine, relations.IsOn(), physical_machine)

        with self.subTest('Unaugmented machine updates unaugmented_machines and unknown_lookup_values'):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                sparc_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='SPARC',
            )

            self.assertEqual({sparc_machine}, unaugmented_machines)
            self.assertEqual(
                {((physical_machine.family, physical_machine.model, cpu.family, cpu.model, cpu.speed))},
                unknown_lookup_values,
            )

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='unaugmented',
            model='bar',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='enterprise',
            model='voyager',
            speed=2000,
        )

        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(sparc_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'More than one machine updates unaugmented_machines and no update to unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                sparc_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='SPARC',
            )

            self.assertEqual(set(), unknown_lookup_values)
            self.assertEqual({sparc_machine}, unaugmented_machines)

        self.db.clear_all()

        sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='ldom manager')
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='sparc t-series',
            model='enterprise t5440',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='ultrasparc',
            model='t2+',
            speed=1580,
        )

        self.db.save_relation(ldom_config, relations.RefersTo(), sparc_machine)
        self.db.save_relation(software_component, relations.IsOn(), sparc_machine)
        self.db.save_relation(software_component, relations.Manages(), ldom_config)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(sparc_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'Augmented machine updates cpu with no update to unaugmented_machines and unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                sparc_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='SPARC',
            )

            self.assertEqual(set(), unaugmented_machines)
            self.assertEqual(set(), unknown_lookup_values)

            updated_cpu = self.db.get(tangible.ConsolidatedCpu, _id=cpu._id)

            self.assertEqual((8, 8), (updated_cpu.number_of_cores, updated_cpu.threads_per_core))

        self.db.clear_all()

        aix_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='aix',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
        )

        self.db.save_relation(software_component, relations.IsOn(), aix_machine)

        with self.subTest(
            'AIX machine with zero physical machines updates unaugmented_machines and no update to unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                aix_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='AIX',
            )

            self.assertEqual(set(), unknown_lookup_values)
            self.assertEqual({aix_machine}, unaugmented_machines)

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='unaugmented',
            model='foo',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='foo',
            speed=1000,
            number_of_cores=8,
        )

        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(aix_machine, relations.IsOn(), physical_machine)

        with self.subTest('Unaugmented machine updates unaugmented_machines and unknown_lookup_values'):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                aix_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='AIX',
            )

            self.assertEqual({aix_machine}, unaugmented_machines)
            self.assertEqual(
                {((physical_machine.family, physical_machine.model, cpu.family, cpu.number_of_cores, cpu.speed))},
                unknown_lookup_values,
            )

        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='unaugmented',
            model='bar',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='enterprise',
            speed=2000,
            number_of_cores=8,
        )

        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(aix_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'More than one machine updates unaugmented_machines and no update to unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                aix_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='AIX',
            )

            self.assertEqual(set(), unknown_lookup_values)
            self.assertEqual({aix_machine}, unaugmented_machines)

        self.db.clear_all()

        aix_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='aix',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='power9',
            model='9009-42a',
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            family='power9',
            number_of_cores=16,
            speed=3300,
        )

        self.db.save_relation(software_component, relations.IsOn(), aix_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(aix_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'Augmented machine updates cpu with no update to unaugmented_machines and unknown_lookup_values',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                aix_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='AIX',
            )

            self.assertEqual(set(), unaugmented_machines)
            self.assertEqual(set(), unknown_lookup_values)

            updated_cpu = self.db.get(tangible.ConsolidatedCpu, _id=cpu._id)
            updated_physical_machine = self.db.get(tangible.ConsolidatedPhysicalMachine, _id=physical_machine._id)

            self.assertEqual(
                (2, 8, 8),
                (updated_physical_machine.number_of_cpus, updated_cpu.number_of_cores, updated_cpu.threads_per_core),
            )

        self.db.clear_all()

        aix_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='aix',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
        )
        # Provided hardware_infrastructure LPAR rows create a PhysicalMachine without a Cpu.
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='power9',
            model='9009-42a',
        )

        self.db.save_relation(software_component, relations.IsOn(), aix_machine)
        self.db.save_relation(aix_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'AIX machine whose physical machine has no Cpu is recorded as unaugmented with a '
            'None-pinned lookup tuple instead of crashing',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                aix_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='AIX',
            )

            self.assertEqual({aix_machine}, unaugmented_machines)
            self.assertEqual(
                {(physical_machine.family, physical_machine.model, None, None, None)},
                unknown_lookup_values,
            )

        self.db.clear_all()

        sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='ldom manager')
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            family='sparc t-series',
            model='enterprise t5440',
        )

        self.db.save_relation(ldom_config, relations.RefersTo(), sparc_machine)
        self.db.save_relation(software_component, relations.IsOn(), sparc_machine)
        self.db.save_relation(sparc_machine, relations.IsOn(), physical_machine)

        with self.subTest(
            'SPARC machine whose physical machine has no Cpu is recorded as unaugmented with a '
            'None-pinned lookup tuple instead of crashing',
        ):
            unaugmented_machines = set()
            unknown_lookup_values = set()
            automatic_augmentation.augment_machine(
                sparc_machine,
                unaugmented_machines,
                unknown_lookup_values,
                hw_type='SPARC',
            )

            self.assertEqual({sparc_machine}, unaugmented_machines)
            self.assertEqual(
                {(physical_machine.family, physical_machine.model, None, None, None)},
                unknown_lookup_values,
            )

    def test_queried_machines(self):
        with self.subTest('Test if LDOM Zone machines are queried'):
            sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='primary')

            self.db.save_relation(ldom_config, relations.RefersTo(), sparc_machine)

            sparc_machines = automatic_augmentation.get_sparc_machines()

            self.assertEqual({sparc_machine}, sparc_machines)

        with self.subTest('Test if Managed LDOM Zone machines are queried'):
            self.db.clear_all()

            sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory()
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(name='ldom manager')

            self.db.save_relation(ldom_config, relations.RefersTo(), sparc_machine)
            self.db.save_relation(software_component, relations.IsOn(), sparc_machine)
            self.db.save_relation(software_component, relations.Manages(), ldom_config)

            sparc_machines = automatic_augmentation.get_sparc_machines()

            self.assertEqual({sparc_machine}, sparc_machines)

        with self.subTest('Test if Non-LDOM Zone machines are queried'):
            self.db.clear_all()

            sparc_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            zone_configuration = infrastructure_factories.ConsolidatedZoneConfigurationFactory(zone_name='global')

            self.db.save_relation(zone_configuration, relations.RefersTo(), sparc_machine)
            self.db.save_relation(software_component, relations.IsOn(), sparc_machine)

            sparc_machines = automatic_augmentation.get_sparc_machines()

            self.assertEqual({sparc_machine}, sparc_machines)

        with self.subTest('Test if AIX machines are queried'):
            aix_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='aix',
                type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
            )

            self.db.save_relation(software_component, relations.IsOn(), aix_machine)

            aix_machines = automatic_augmentation.get_aix_machines()

            self.assertEqual({aix_machine}, aix_machines)
