# %%
from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import infrastructure_factories, tangible_factories
from taskrunner.test.utils import SimpleArangoZaeTestCase

from augmentation import utils


class UtilsTest(SimpleArangoZaeTestCase):
    def test_machine_classifier_unclassified(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        with self.subTest('Machine without related objects'):
            self.assertEqual('unclassified', utils.machine_classifier(machine))

        os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(type=SoftwareComponentType.OPERATING_SYSTEM)
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory()
        cpu = tangible_factories.ConsolidatedCpuFactory()

        self.db.save_relation(machine, relations.IsOn(), physical_machine)
        self.db.save_relation(os, relations.IsOn(), machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)

        self.assertEqual('unclassified', utils.machine_classifier(machine))

    def test_machine_classifier(self):
        with self.subTest('Machine classified as server'):
            machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='linux',
                edition='enterprise server',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                manufacturer='hp',
                family='proliant',
                model='bl460c gen9',
            )
            cpu = tangible_factories.ConsolidatedCpuFactory(
                manufacturer='intel',
                family='xeon e5',
                model='2637 v3',
            )

            self.db.save_relation(machine, relations.IsOn(), physical_machine)
            self.db.save_relation(os, relations.IsOn(), machine)
            self.db.save_relation(physical_machine, relations.Contains(), cpu)

            self.assertEqual('server', utils.machine_classifier(machine))

        with self.subTest('Machine classified as workstation'):
            machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
                name='windows',
                edition='business',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
            physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
                manufacturer='dell',
                family='latitude',
                model='',
            )
            cpu = tangible_factories.ConsolidatedCpuFactory(
                manufacturer='intel',
                family='core',
                model='',
            )

            self.db.save_relation(machine, relations.IsOn(), physical_machine)
            self.db.save_relation(os, relations.IsOn(), machine)
            self.db.save_relation(physical_machine, relations.Contains(), cpu)

            self.assertEqual('workstation', utils.machine_classifier(machine))
