# %%
from taskrunner.test.utils import ZaeTestCase

from augmentation import machine_type_classification, utils
from transformations import base_validators

from tests.test_transformations.test_lookup_tables import tuple_key

MACHINE_TYPE_CLASSIFICATION_TUPLES = [
    (
        'machine_type_classification.MACHINE_TYPE_CLASSIFICATION',
        machine_type_classification.MACHINE_TYPE_CLASSIFICATION,
    ),
    ('machine_type_classification.SERVER_OS', machine_type_classification.SERVER_OS),
    ('machine_type_classification.SERVER_MACHINES', machine_type_classification.SERVER_MACHINES),
    ('machine_type_classification.SERVER_CPUS', machine_type_classification.SERVER_CPUS),
    ('machine_type_classification.WORKSTATION_OS', machine_type_classification.WORKSTATION_OS),
    ('machine_type_classification.WORKSTATION_MACHINES', machine_type_classification.WORKSTATION_MACHINES),
    ('machine_type_classification.WORKSTATION_CPUS', machine_type_classification.WORKSTATION_CPUS),
]


class MachineTypeClassificationTest(ZaeTestCase):
    maxDiff = None

    def assert_key_is_valid_lookup_key(self, key):
        if isinstance(key, tuple):
            for sub_key in key:
                self.assert_key_is_valid_lookup_key(sub_key)
        elif isinstance(key, str):
            self.assertEqual(base_validators.make_lookup_key(key), key)

    def test_tuple_sorted(self):
        for name, lookup_table in MACHINE_TYPE_CLASSIFICATION_TUPLES:
            with self.subTest(name=name):
                self.assertEqual(sorted(lookup_table, key=tuple_key), list(lookup_table))

    def test_tuple_length(self):
        for name, lookup_table in MACHINE_TYPE_CLASSIFICATION_TUPLES:
            with self.subTest(name=name):
                tuple_lengths = {len(key) for key in lookup_table}
                self.assertEqual(1, len(tuple_lengths), f'Found tuples with different lengths: {tuple_lengths}')

    def test_keys_are_valid(self):
        for name, lookup_table in MACHINE_TYPE_CLASSIFICATION_TUPLES:
            with self.subTest(name=name):
                for key in lookup_table:
                    self.assert_key_is_valid_lookup_key(key)

    def test_overlap(self):
        for key_tuple in machine_type_classification.MACHINE_TYPE_CLASSIFICATION:
            key = utils.Machine(*key_tuple)
            with self.subTest(key_tuple=key_tuple):
                if (
                    (key.os_name, key.os_edition) in machine_type_classification.SERVER_OS
                    and (key.physical_machine_manufacturer, key.physical_machine_family)
                    in machine_type_classification.SERVER_MACHINES
                    and (key.cpu_manufacturer, key.cpu_family) in machine_type_classification.SERVER_CPUS
                ):
                    self.fail('Key already matched through the SERVER_* tables')
                elif (
                    (key.os_name, key.os_edition) in machine_type_classification.WORKSTATION_OS
                    and (key.physical_machine_manufacturer, key.physical_machine_family)
                    in machine_type_classification.WORKSTATION_MACHINES
                    and (key.cpu_manufacturer, key.cpu_family) in machine_type_classification.WORKSTATION_CPUS
                ):
                    self.fail('Key already matched through the WORKSTATION_* tables')
