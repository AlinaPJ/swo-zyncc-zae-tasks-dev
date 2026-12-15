# %%
from zae_data_models import hardware_models, tangible

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import ArangoZaeTestCase

from augmentation import identify_hardware
from inventory import cpus, physical_machines
from shared import consolidated_paths as paths


class IdentifyHardwareTest(ArangoZaeTestCase):
    def test_get_name(self):
        with self.subTest('Cpu without any data'):
            self.assertEqual('UNKNOWN_UNKNOWN_UNKNOWN', identify_hardware.get_name(tangible.ConsolidatedCpu()))

        with self.subTest('Cpu with data'):
            cpu = tangible.ConsolidatedCpu(manufacturer='amd', family='opteron', model='6348')
            self.assertEqual('AMD_OPTERON_6348', identify_hardware.get_name(cpu))

        with self.subTest('PhysicalMachine with data'):
            machine = tangible.ConsolidatedPhysicalMachine(
                manufacturer='nutanix',
                family='x11 multi-node',
                model='8035-g7',
            )
            self.assertEqual('NUTANIX_X11_MULTI_NODE_8035_G7', identify_hardware.get_name(machine))

    def test_create_cpus(self):
        identify_hardware.create_cpus()
        cpu_models = self.db.all(hardware_models.CpuModel)
        self.assertEqual(len(cpus.CpuRepo), len(cpu_models))

    def test_create_physical_machines(self):
        identify_hardware.create_physical_machines()
        physical_machines_models = self.db.all(hardware_models.PhysicalMachineModel)
        self.assertEqual(len(physical_machines.PhysicalMachineRepo), len(physical_machines_models))

    def test_identify_hardware(self):
        first_cpu_model = next(iter(cpus.CpuRepo)).value
        cpu = tangible.ConsolidatedCpu(
            manufacturer=first_cpu_model['manufacturer'],
            family=first_cpu_model['family'],
            model=first_cpu_model['model'],
        )
        self.db.save(cpu)

        unknown_cpu = tangible.ConsolidatedCpu()
        self.db.save(unknown_cpu)

        first_physical_machine_model = next(iter(physical_machines.PhysicalMachineRepo)).value
        physical_machine = tangible.ConsolidatedPhysicalMachine(
            manufacturer=first_physical_machine_model['manufacturer'],
            family=first_physical_machine_model['family'],
            model=first_physical_machine_model['model'],
        )
        self.db.save(physical_machine)

        unknown_physical_machine = tangible.ConsolidatedPhysicalMachine()
        self.db.save(unknown_physical_machine)

        identify_hardware.identify_hardware()

        path_to_cpu_model = paths.ConsolidatedCpu.to_cpu_model
        path_to_physical_machine_model = paths.ConsolidatedPhysicalMachine.to_physical_machine_model

        with self.subTest('Relation to CpuModel exists'):
            self.db.get_one_related(cpu, path_to_cpu_model)

        with self.subTest('No relation to CpuModel exists'):
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get_one_related(unknown_cpu, path_to_cpu_model)

        with self.subTest('Relation to PhysicalMachineModel exists'):
            self.db.get_one_related(physical_machine, path_to_physical_machine_model)

        with self.subTest('No relation to PhysicalMachineModel exists'):
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get_one_related(unknown_physical_machine, path_to_physical_machine_model)
