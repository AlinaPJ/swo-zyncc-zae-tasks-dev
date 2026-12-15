# %%
from collections import defaultdict
from collections.abc import Sequence
from difflib import unified_diff
from enum import Enum
from textwrap import dedent
from typing import Any

from zae_data_models import infrastructure

from taskrunner.task_utils.utils import LazyRegex
from taskrunner.test.utils import ZaeTestCase

from inventory.bibliography import Bib
from transformations import base_validators, lookup_tables, utils


def diff_msg(expected: Sequence[Any], actual: Sequence[Any]) -> str:
    """Take two sequences of anything and produce a diff using string __repr__esentations of them.

    This will treat each item as if it were a line in a file.
    """
    expected_strings = [string_key(key) for key in expected]
    actual_strings = [string_key(key) for key in actual]
    return '\n'.join(unified_diff(expected_strings, actual_strings))


def get_key_repr(key):
    if isinstance(key, str):
        escaped_quote = r'\''
        return f"""'{key.replace("'", escaped_quote)}'"""
    elif isinstance(key, tuple):
        return f'({", ".join(str(get_key_repr(key_part)) for key_part in key)})'
    elif key == utils.ANY_VALUE:
        return 'ANY_VALUE: '
    elif isinstance(key, int | float):
        return key
    elif key is None:
        return repr(key)
    elif isinstance(key, Enum):
        return f'{key.__class__.__name__}.{key.name}'
    else:
        raise TypeError(f'unexpected key type: {type(key)}')


def string_key(key):
    """Add context to keys to more closely match appearance in source.

    This is used to make the value being compared more closely match that in the source code,
    which is what a code editor would see when using a naive 'Sort lines' function.

    """
    return f'{get_key_repr(key)}: '


def tuple_key(key):
    """Convert a tuple key into its string representation.

    Each element is converted and then joined together and wrapped into brackets.

    """
    if not isinstance(key, tuple):
        raise TypeError(f'unexpected key type: {type(key)}')

    combined_key = ', '.join(str(get_key_repr(subkey)) for subkey in key)
    return f'({combined_key}): '


class LookupTableTest(ZaeTestCase):
    def assert_sorted_by_key(self, lookup_table, keyfunc):
        keys = list(lookup_table.keys())
        sorted_keys = sorted(keys, key=keyfunc)
        self.assertEqual(sorted_keys, keys, msg=diff_msg(sorted_keys, keys))

    def assert_key_is_valid_lookup_key(self, key):
        if isinstance(key, tuple):
            for sub_key in key:
                self.assert_key_is_valid_lookup_key(sub_key)
        elif isinstance(key, str):
            self.assertEqual(base_validators.make_lookup_key(key), key)

    def test_lookup_table_sorted(self):
        tables_to_check = [
            *lookup_tables.LOOKUP_TABLES,
            *lookup_tables.LOOKUP_TABLES_CPU,
            *lookup_tables.LOOKUP_TABLES_GENERIC,
            *lookup_tables.LOOKUP_TABLES_MANUAL,
        ]
        table_names_to_check = {name for name, _ in tables_to_check}
        for name, lookup_table in tables_to_check:
            if name == 'cpu.MODELS' or ('._'.join(name.rsplit('.', 1)) in table_names_to_check):
                # Ignore lookup tables which are a combination of multiple tables.
                continue
            with self.subTest(name=name):
                self.assert_sorted_by_key(lookup_table, string_key)

    def test_lookup_table_float_sorted(self):
        for name, lookup_table in lookup_tables.LOOKUP_TABLES_FLOAT:
            with self.subTest(name=name):
                self.assert_sorted_by_key(lookup_table, get_key_repr)

    def test_lookup_table_tuple_sorted(self):
        tables_to_check = [
            *lookup_tables.LOOKUP_TABLES_TUPLES,
            *lookup_tables.LOOKUP_TABLES_TUPLES_CPU,
            *lookup_tables.LOOKUP_TABLES_TUPLES_GENERIC,
        ]
        table_names_to_check = {name for name, _ in tables_to_check}
        for name, lookup_table in tables_to_check:
            if name == 'cpu.MODELS_MANUFACTURERS' or (
                '.' in name and '._'.join(name.rsplit('.', 1)) in table_names_to_check
            ):
                # Ignore lookup tables which are a combination of multiple tables
                continue
            with self.subTest(name=name):
                self.assert_sorted_by_key(lookup_table, tuple_key)

    def test_lookup_table_tuple_length(self):
        for name, lookup_table in lookup_tables.LOOKUP_TABLES_TUPLES:
            with self.subTest(name=name):
                lengths_and_counts = defaultdict(list)
                for key in lookup_table:
                    lengths_and_counts[len(key)].append(key)
                # get the most common length, that is the preferred
                preferred_length = max(
                    lengths_and_counts.keys(),
                    key=lambda k: len(lengths_and_counts[k]),
                )
                del lengths_and_counts[preferred_length]

                self.assertEqual(
                    0,
                    len(lengths_and_counts),
                    msg=dedent(f"""
                    Found tuple keys with different lengths
                    -----
                    Lookup table: {name}
                    Detected that tuples should have {preferred_length} elements
                    Tuples with wrong lengths:
                    {'\n'.join(get_key_repr(key) for keys in lengths_and_counts.values() for key in keys)}
                    -----
                    """),
                )

    def test_lookup_table_choices(self):
        for name, lookup_table in lookup_tables.LOOKUP_TABLES_CHOICES:
            with self.subTest(name=name):
                self.assertIsInstance(lookup_table, set)

    def test_lookup_table_partial_hints_and_regexes(self):
        for name, lookup_table in lookup_tables.LOOKUP_TABLES_PARTIAL:
            with self.subTest(name=name):
                for hint, regexes in lookup_table.items():
                    self.assertIsInstance(hint, str)
                    for regex in regexes:
                        self.assertIsInstance(regex, LazyRegex)

            with self.subTest('Regexes in same table have unique patterns', name=name):
                all_regexes = sorted(str(regex) for regexes in lookup_table.values() for regex in regexes)
                unique_regexes = sorted(set(all_regexes))
                self.assertEqual(unique_regexes, all_regexes, msg=diff_msg(unique_regexes, all_regexes))

    def test_generic_and_manual_lookup_table_no_matching_key_in_extended_table(self):
        combinations = [
            ('generic.cpu._MODELS', 'cpu.MODELS'),
            ('generic.machine._PHYSICAL_MODELS', 'machine_models.PHYSICAL_MODELS'),
            ('generic.machine._PHYSICAL_VENDORS', 'machine_models.PHYSICAL_VENDORS'),
            ('generic.operating_system._OPERATING_SYSTEMS', 'operating_system.OPERATING_SYSTEMS'),
            ('manual.cpu._MODELS', 'cpu.MODELS'),
            ('manual.machine._CLOUD_MODELS', 'machine_models.CLOUD_MODELS'),
            ('manual.machine._CLOUD_VENDORS', 'machine_models.CLOUD_VENDORS'),
            ('manual.machine._PHYSICAL_MODELS', 'machine_models.PHYSICAL_MODELS'),
            ('manual.machine._PHYSICAL_VENDORS', 'machine_models.PHYSICAL_VENDORS'),
            ('manual.operating_system._OPERATING_SYSTEMS', 'operating_system.OPERATING_SYSTEMS'),
            ('manual.oracle_database._VERSIONS', 'database.ORACLE_DATABASE_VERSIONS'),
            (
                'generic.installed_software_components._SOFTWARE_COMPONENTS',
                'installed_software_components.SOFTWARE_COMPONENTS',
            ),
            (
                'generic.installed_software_components_version._SOFTWARE_COMPONENTS_VERSION',
                'sccm.sccm_software.SCCM_INSTALLED_SOFTWARE',
            ),
        ]

        for additional_entries, extended_table in combinations:
            with self.subTest(additional_entries=additional_entries, extended_table=extended_table):
                duplicate_entries = set(lookup_tables.extending_lookup_table_lookup[additional_entries]).intersection(
                    lookup_tables.lookup_table_lookup[extended_table],
                )
                if duplicate_entries:
                    self.fail(f'Key(s) {duplicate_entries} from {additional_entries} are already in {extended_table}')

    def test_keys_are_normalized(self):
        tables_to_check = [
            *lookup_tables.LOOKUP_TABLES,
            *lookup_tables.LOOKUP_TABLES_TUPLES,
            *lookup_tables.LOOKUP_TABLES_PARTIAL,  # Only the hints, not the regexes
        ]
        for name, lookup_table in tables_to_check:
            if name != 'hardware_configurations.PSR_INFO_THREAD_COUNTS':
                with self.subTest(name=name):
                    for key in lookup_table:
                        self.assert_key_is_valid_lookup_key(key)

    def test_normalized_values_are_stripped(self):
        """Ensure that the normalized values, if strings, are stripped."""
        tables_to_check = [
            *lookup_tables.LOOKUP_TABLES,
            *lookup_tables.LOOKUP_TABLES_TUPLES,
        ]
        for name, lookup_table in tables_to_check:
            with self.subTest(name=name):
                for lookup_table_key, value in lookup_table.items():
                    if isinstance(value, dict):
                        for normalized_value_key, normalized_value in value.items():
                            if isinstance(normalized_value, str):
                                self.assertEqual(
                                    normalized_value.strip(),
                                    normalized_value,
                                    msg=f"For table key '{lookup_table_key}' and normalized value key '{normalized_value_key}'",
                                )

        for name, partial_lookup_table in lookup_tables.LOOKUP_TABLES_PARTIAL:
            with self.subTest(name=name):
                for lookup_table in partial_lookup_table.values():
                    for lookup_table_key, value in lookup_table.items():
                        if isinstance(value, dict):
                            for normalized_value_key, normalized_value in value.items():
                                if isinstance(normalized_value, str):
                                    self.assertEqual(
                                        normalized_value.strip(),
                                        normalized_value,
                                        msg=f"For table key '{lookup_table_key}' and normalized value key '{normalized_value_key}'",
                                    )

    def test_references_are_list_of_bibs(self):
        """Ensure that values for _references are a list of Bibs."""
        tables_to_check = [
            *lookup_tables.LOOKUP_TABLES,
            *lookup_tables.LOOKUP_TABLES_TUPLES,
        ]
        for name, lookup_table in tables_to_check:
            with self.subTest(name=name):
                for value in lookup_table.values():
                    if isinstance(value, dict) and '_references' in value:
                        if not isinstance(value['_references'], list):
                            raise TypeError('References must be lists')
                        elif any(not isinstance(item, Bib) for item in value['_references']):
                            raise TypeError('All items in references must be Bibs')

        for name, partial_lookup_table in lookup_tables.LOOKUP_TABLES_PARTIAL:
            with self.subTest(name=name):
                for lookup_table in partial_lookup_table.values():
                    for value in lookup_table.values():
                        if isinstance(value, dict) and '_references' in value:
                            if not isinstance(value['_references'], list):
                                raise TypeError('References must be lists')
                            elif any(not isinstance(item, Bib) for item in value['_references']):
                                raise TypeError('All items in references must be Bibs')


class InfrastructureLookupTableTest(ZaeTestCase):
    def test_users(self):
        """Validate that the users lookup table contains either a DbFeature or a SoftwareComponent.

        And that the others keys also match.

        """
        allowed_keys = {
            infrastructure.SoftwareComponent: {'name', 'publisher', 'type'},
            infrastructure.DbFeature: {'name'},
        }
        for username, lookup_value in lookup_tables.users.USERS.items():
            with self.subTest(username):
                self.assertEqual({'data', 'generates', 'model_class'}, lookup_value.keys())
                self.assertEqual(allowed_keys[lookup_value['model_class']], lookup_value['data'].keys())


class HierarchyLookupTableTest(ZaeTestCase):
    def get_all_children(self, children, all_children, license_id, lookup_table):
        """Retrieve all descendants in a hierarchy."""
        if license_id in children:
            raise RuntimeError(f'Hierarchy is cyclic for license: {license_id}')

        for child_id in children:
            if child_id in all_children:
                continue

            all_children.add(child_id)
            next_children = lookup_table.get(child_id, set())
            self.get_all_children(next_children, all_children, child_id, lookup_table)

    def assert_hierarchy(self, lookup_table):
        """Ensure all descendants are also direct children and no cyclic hierarchy."""
        for license_id, children in lookup_table.items():
            with self.subTest('License contains ALL children', license_id=license_id):
                found_children = set()

                self.get_all_children(children, found_children, license_id, lookup_table)

                self.assertEqual(children, found_children, msg=diff_msg(children, found_children))

    def test_sap_license_hierarchy(self):
        self.assert_hierarchy(lookup_tables.ebs.license_hierarchy.LICENSE_HIERARCHY)

    def test_ebs_license_hierarchy(self):
        self.assert_hierarchy(lookup_tables.sap.license_hierarchy.LICENSE_HIERARCHY)
