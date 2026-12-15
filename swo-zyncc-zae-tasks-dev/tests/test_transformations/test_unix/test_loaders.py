# %%
from zae_data_models import infrastructure, tangible, unix

from taskrunner.test.factories import unix_factories
from taskrunner.test.utils import ArangoZaeTestCase

from shared import raw_paths as paths
from transformations.unix import loaders


class LoadersTest(ArangoZaeTestCase):
    def test_dmidecode_type_1_physical_information(self):
        raw_data = unix_factories.DmiType1DecodedValuesFactory()

        merged_data = {
            'manufacturer': 'skynet',
            'model': 't-800',
        }
        loaders.store_abstract_machine_ghost_on_physical_machine(merged_data, {}, raw_data)

        with self.subTest('Physical machine with merged data and ghost abstract machine'):
            self.db.get(
                tangible.PhysicalMachine,
                **merged_data,
                **{paths.compose_field(paths.proves_from(unix.DmiType1DecodedValues), '_id'): raw_data._id},
                **{paths.compose_field(paths.PhysicalMachine.to_abstract_machine, '_reliability'): 0},
            )

    def test_dmidecode_type_1_virtual_information(self):
        raw_data = unix_factories.DmiType1DecodedValuesFactory()

        loaders.dmidecode_type_1_virtual_information({}, {}, raw_data)

        with self.subTest('Virtual configuration and ghost abstract machine if no merged data is available'):
            self.db.get(
                infrastructure.VirtualConfiguration,
                **{paths.compose_field(paths.proves_from(unix.DmiType1DecodedValues), '_id'): raw_data._id},
                **{paths.compose_field(paths.VirtualConfiguration.to_abstract_machine, '_reliability'): 0},
            )

    def test_dmidecode_type_1_cloud_information(self):
        raw_data = unix_factories.DmiType1DecodedValuesFactory()

        data_by_field = {
            'product_name': {
                'provider': 'skynet',
                'family': 'terminators',
                'instance_type': 't-800',
            },
        }
        merged_data = {
            'provider': 'skynet',
            'family': 'terminators',
            'instance_type': 't-800',
        }
        loaders.dmidecode_type_1_cloud_information(merged_data, data_by_field, raw_data)

        cloud_configuration_merged_data = {
            'provider': 'skynet',
            'family': 'terminators',
            'instance_type': 't-800',
        }
        with self.subTest('Cloud configuration machine with merged data and ghost abstract machine'):
            self.db.get(
                infrastructure.CloudConfiguration,
                **cloud_configuration_merged_data,
                **{paths.compose_field(paths.proves_from(unix.DmiType1DecodedValues), '_id'): raw_data._id},
                **{paths.compose_field(paths.VirtualConfiguration.to_abstract_machine, '_reliability'): 0},
            )

    def test_store_cpuinfo(self):
        raw_data = unix_factories.CpuinfoFactory()

        data_by_field = {
            'cpu_mhz': {'speed': 10},
            'physical_id': {'number_of_cpus': 3},
            'vendor_id': {
                'manufacturer': 'ibm',
                'family': 'power6',
            },
        }

        loaders.store_cpuinfo({}, data_by_field, raw_data)

        self.db.get(
            tangible.PhysicalMachine,
            **data_by_field['physical_id'],
            **{paths.compose_field(paths.proves_from(unix.Cpuinfo), '_id'): raw_data._id},
            **{paths.compose_field(paths.PhysicalMachine.to_abstract_machine, '_reliability'): 0},
            **{paths.compose_field(paths.PhysicalMachine.to_cpu, 'speed'): 10},
            **{paths.compose_field(paths.PhysicalMachine.to_cpu, 'manufacturer'): 'ibm'},
            **{paths.compose_field(paths.PhysicalMachine.to_cpu, 'family'): 'power6'},
        )
