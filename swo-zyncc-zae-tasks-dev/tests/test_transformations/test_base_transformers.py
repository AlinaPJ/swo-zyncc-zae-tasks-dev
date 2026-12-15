# %%
import copy
import math
import sys

from datetime import UTC, datetime, timedelta
from functools import partial
from io import StringIO
from typing import NamedTuple
from unittest import mock

from zae_data_models import relations, snow, unix
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.task_utils.utils import LazyRegex
from taskrunner.test.factories import files_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from inventory.bibliography import Bib
from raw_data_loading import xml_utils
from transformations import base_transformers, exceptions
from transformations.lookup_tables import versioning_systems_reliability
from transformations.utils import ANY_VALUE, IGNORED


class Key(NamedTuple):
    faction: str
    name: str


class BaseTransformersTest(ZaeTestCase):
    def test_make_integer(self):
        transformer = partial(base_transformers.make_integer, raw_data_model=None, field_name='number_of_cpus')

        with self.subTest('Valid value transformed using partial transformer'):
            self.assertEqual(
                {'number_of_cpus': 9001},
                transformer('9001'),
            )

        with self.subTest('None is not allowed'):
            with self.assertRaises(TypeError):
                transformer(None)

        with self.subTest('Different field name'):
            self.assertEqual(
                {'speed': 42},
                base_transformers.make_integer('42', None, field_name='speed'),
            )

        with self.subTest('None is allowed'):
            self.assertEqual(
                {'speed': None},
                base_transformers.make_integer(None, None, field_name='speed', allow_none=True),
            )

    def test_make_integer_scientific(self):
        values = {
            '1.00032E+11': 100_032_000_000,
            '1.00055E+11': 100_055_000_000,
            '1.00076E+11': 100_076_000_000,
            '1.0008E+11': 100_080_000_000,
            '1,00032e11': 100_032_000_000,
            '1E11': 100_000_000_000,
            '100E-2': 1,
            '9.007199254740993E+15': 9_007_199_254_740_993,
            '1.234567890123456789012345678901E+30': 1_234_567_890_123_456_789_012_345_678_901,
            '0E+1000000000': 0,
            '-1.2E+2': -120,
            '00012': 12,
        }
        for value, expected in values.items():
            with self.subTest(value=value):
                self.assertEqual(
                    {'size': expected},
                    base_transformers.make_integer(value, None, field_name='size', allow_scientific=True),
                )

        for value in [None, '']:
            with self.subTest(value=value):
                self.assertEqual(
                    {'size': None},
                    base_transformers.make_integer(
                        value,
                        None,
                        field_name='size',
                        allow_none=True,
                        allow_scientific=True,
                    ),
                )

    def test_make_integer_scientific_invalid(self):
        for value in ['1.23E+1', '1.2.3E+4', '1E+1000000000', '1E+999999999999999999999999999999']:
            with self.subTest(value=value):
                with self.assertRaises(exceptions.TransformerError):
                    base_transformers.make_integer(value, None, field_name='size', allow_scientific=True)

        with self.assertRaises(ValueError):
            base_transformers.make_integer('1.00032E+11', None, field_name='size')

    def test_make_integer_scientific_digit_limit(self):
        for configured_limit in [640, 0]:
            with self.subTest(configured_limit=configured_limit):
                digit_limit = configured_limit or sys.int_info.default_max_str_digits
                with mock.patch(
                    'transformations.base_validators.sys.get_int_max_str_digits',
                    return_value=configured_limit,
                ):
                    self.assertEqual(
                        {'size': 10 ** (digit_limit - 1)},
                        base_transformers.make_integer(
                            f'1E+{digit_limit - 1}',
                            None,
                            field_name='size',
                            allow_scientific=True,
                        ),
                    )
                    with self.assertRaises(exceptions.TransformerError):
                        base_transformers.make_integer(
                            f'1E+{digit_limit}',
                            None,
                            field_name='size',
                            allow_scientific=True,
                        )

    def test_make_float(self):
        transformer = partial(base_transformers.make_float, raw_data_model=None, field_name='enabled_capacity')

        with self.subTest('Valid value transformed using partial transformer'):
            self.assertEqual(
                {'enabled_capacity': 0.20},
                transformer('0.20'),
            )

        with self.subTest('Different locale has different decimal separator'):
            self.assertEqual(
                {'enabled_capacity': 0.20},
                transformer('0,20'),
            )

        with self.subTest('None is not allowed and does not have replace attribute'):
            with self.assertRaises(AttributeError):
                transformer(None)

        with self.subTest('Different field name'):
            self.assertEqual(
                {'fraction': 1.1},
                base_transformers.make_float('1.1', None, field_name='fraction'),
            )

        with self.subTest('None is allowed'):
            self.assertEqual(
                {'fraction': None},
                base_transformers.make_float(None, None, field_name='fraction', allow_none=True),
            )

    def test_get_make_lowercase(self):
        transformer = partial(base_transformers.make_lowercase, raw_data_model=None, field_name='name')
        with self.subTest('Text converted to lower case'):
            self.assertEqual(
                {'name': 'optimus primal'},
                transformer('Optimus Primal'),
            )

        with self.subTest('None is not allowed'):
            with self.assertRaises(AttributeError):
                transformer(None)

        with self.subTest('None is allowed'):
            self.assertEqual(
                {'name': None},
                transformer(None, allow_none=True),
            )

    def test_process_host_name(self):
        with self.subTest('None not allowed'):
            with self.assertRaises(TypeError):
                base_transformers.process_host_name(None, None)

        with self.subTest('None allowed'):
            self.assertEqual(
                {},
                base_transformers.process_host_name(None, None, allow_none=True),
            )

        with self.subTest('IPv4'):
            values = [
                ('192.1.1.1', '192.1.1.1'),
                ('12.123.12.123', '12-123-12-123'),
            ]
            for expected, value in values:
                with self.subTest(value=value):
                    self.assertEqual(
                        {'ip_address': expected},
                        base_transformers.process_host_name(value, None),
                    )

        with self.subTest('IPv6'):
            self.assertEqual(
                {'ip_address': '2001:db8::'},
                base_transformers.process_host_name('2001:db8::', None),
            )

        with self.subTest('Host name without domain'):
            self.assertEqual(
                {'name': 'zyncc'},
                base_transformers.process_host_name('zyncc', None),
            )

        with self.subTest('Host name with domain'):
            self.assertEqual(
                {'name': 'zyncc', 'domain_name': 'com'},
                base_transformers.process_host_name('zyncc.com', None),
            )

        with self.subTest('Trailing hyphen not stripped by default'):
            self.assertEqual(
                {'name': 'flexsorter-hmc-'},
                base_transformers.process_host_name('FLEXSORTER-HMC-', None),
            )

        with self.subTest('Trailing hyphen stripped'):
            self.assertEqual(
                {'name': 'flexsorter-hmc'},
                base_transformers.process_host_name('FLEXSORTER-HMC-', None, strip_trailing_hyphen=True),
            )

        with self.subTest('Trailing hyphen stripped with domain'):
            self.assertEqual(
                {'name': 'foo', 'domain_name': 'corp'},
                base_transformers.process_host_name('foo-.corp', None, strip_trailing_hyphen=True),
            )

        with self.subTest('Trailing hyphen stripped before hyphenated IP address conversion'):
            self.assertEqual(
                {'ip_address': '10.0.0.1'},
                base_transformers.process_host_name('10-0-0-1-', None, strip_trailing_hyphen=True),
            )

        with self.subTest('Trailing hyphens stripped from name and end of domain'):
            self.assertEqual(
                {'name': 'foo', 'domain_name': 'corp.local'},
                base_transformers.process_host_name('foo-.corp.local-', None, strip_trailing_hyphen=True),
            )

        with self.subTest('Blank as None'):
            for value in [None, '', '   ']:
                with self.subTest(value=value):
                    self.assertEqual(
                        {},
                        base_transformers.process_host_name(value, None, allow_none=True, blank_as_none=True),
                    )

        with self.subTest('Blank as None strips surrounding whitespace'):
            self.assertEqual(
                {'name': 'zyncc', 'domain_name': 'com'},
                base_transformers.process_host_name(' zyncc.com ', None, blank_as_none=True),
            )

        with self.subTest('Numeric suffix kept in name'):
            for value, expected in [
                ('NATTMP-UBUNTU22.04', {'name': 'nattmp-ubuntu22.04'}),
                ('HOST.corp.net', {'name': 'host', 'domain_name': 'corp.net'}),
                ('10.0.0.1', {'ip_address': '10.0.0.1'}),
            ]:
                with self.subTest(value=value):
                    self.assertEqual(
                        expected,
                        base_transformers.process_host_name(value, None, numeric_suffix_as_name=True),
                    )

        with self.subTest('Numeric suffix is a domain by default'):
            self.assertEqual(
                {'name': 'nattmp-ubuntu22', 'domain_name': '04'},
                base_transformers.process_host_name('NATTMP-UBUNTU22.04', None),
            )

    def test_process_usable_ip_address(self):
        for value, expected in [
            (None, {}),
            ('   ', {}),
            ('not-an-ip', {}),
            ('127.0.0.1', {}),
            (' 10.1.2.3 ', {'ip_address': '10.1.2.3'}),
            ('fe80::1, 2001:db8::5; 10.1.2.3', {'ip_address': '10.1.2.3'}),
            ('fe80::1 2001:db8::5', {'ip_address': '2001:db8::5'}),
            ('2001:db8::5%eth0', {'ip_address': '2001:db8::5'}),
        ]:
            with self.subTest(value=value):
                self.assertEqual(expected, base_transformers.process_usable_ip_address(value, None))

        self.assertEqual({'host': '10.1.2.3'}, base_transformers.process_usable_ip_address('10.1.2.3', None, 'host'))

    def test_process_host_name_domain_field(self):
        transformer = partial(
            base_transformers.process_host_name,
            strip_trailing_hyphen=True,
            domain_field='domain_name',
        )

        for value, domain_name, expected in [
            ('IB-', 'corp.local', {'name': 'ib', 'domain_name': 'corp.local'}),
            ('IB-PC', 'corp.local', {'name': 'ib-pc', 'domain_name': 'corp.local'}),
            ('IB-', 'CORP', {'name': 'ib'}),
            ('IB-', None, {'name': 'ib'}),
            ('pc.sub', 'corp.local', {'name': 'pc', 'domain_name': 'sub'}),
            ('10-0-0-1-', 'corp.local', {'ip_address': '10.0.0.1'}),
        ]:
            with self.subTest(value=value, domain_name=domain_name):
                self.assertEqual(
                    expected,
                    transformer(value, snow.AllComputers(computer_name=value, domain_name=domain_name)),
                )

    def test_uuid(self):
        transformer = partial(base_transformers.uuid, raw_data_model=None, field_name='bashir')

        with self.subTest('None not allowed'):
            with self.assertRaises(TypeError):
                transformer(None)

        with self.subTest('None allowed'):
            self.assertEqual(
                {'bashir': None},
                transformer(None, allow_none=True),
            )

        values = [
            '12345678123456781234567812345678',
            '12345678-1234-5678-1234-567812345678',
            '00000000-0000-0000-0000-000000000000',
            'ffffffff-ffff-ffff-ffff-ffffffffffff',
        ]
        for value in values:
            expected = value.replace('-', '')
            with self.subTest(value=value):
                self.assertEqual(
                    {'bashir': expected},
                    transformer(value),
                )

    @mock.patch('transformations.base_transformers.add_os_version_relative_reliability')
    def test_lookup(self, mock_add_os_version_relative_reliability):
        lookup = partial(
            base_transformers.lookup,
            raw_data_model=None,
            table={
                'megatron': {'faction': 'Decepticons'},
                'optimus prime': {
                    'faction': 'Autobots',
                    '_references': 'https://en.wikipedia.org/wiki/Autobot',
                },
                'waspinator': IGNORED | [Bib.APACHE_HTTP_SERVER],
                'hal-9000': {
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                },
            },
        )
        mock_add_os_version_relative_reliability.return_value = {'_reliability_per_field': None}

        with self.subTest('Value is in lookup table'):
            self.assertEqual(
                {'faction': 'Autobots'},
                lookup('Optimus Prime'),
            )

        with self.subTest('Stripped value is in lookup table'):
            self.assertEqual(
                {'faction': 'Decepticons'},
                lookup('   Megatron    '),
            )

        with self.subTest('Value is in lookup table, but ignored'):
            self.assertEqual(
                IGNORED,
                lookup('Waspinator'),
            )

        with self.subTest('None value is allowed'):
            self.assertEqual(
                {},
                lookup(None, allow_none=True),
            )

        with self.subTest('Value is not in lookup table'):
            with self.assertRaises(KeyError):
                lookup('Bumblebee')

        with self.subTest('None can not be stripped'):
            with self.assertRaises(AttributeError):
                lookup(None)

        with self.subTest('References are removed'):
            self.assertNotIn('_references', lookup('optimus prime'))

        # Test OS version relative reliability
        with self.subTest(
            'Operating system lookup with os_relative_reliability=False prevents call to add_os_version_relative_reliability',
        ):
            lookup('HAL-9000', os_relative_reliability=False)
            mock_add_os_version_relative_reliability.assert_not_called()

        with self.subTest('Operating system lookup causes call to add_os_version_relative_reliability'):
            lookup('HAL-9000')
            mock_add_os_version_relative_reliability.assert_called_once()

        with self.subTest('Operating system lookup returns result with _reliability_per_field'):
            self.assertIn('_reliability_per_field', lookup('HAL-9000'))

    def test_lookup_or_empty(self):
        lookup = partial(
            base_transformers.lookup_or_empty,
            raw_data_model=None,
            table={
                'megatron': {'faction': 'Decepticons'},
                'optimus prime': {
                    'faction': 'Autobots',
                    '_references': 'https://en.wikipedia.org/wiki/Autobot',
                },
                'waspinator': IGNORED | [Bib.APACHE_HTTP_SERVER],
                'hal-9000': {
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                },
            },
        )

        with self.subTest('Value None returns empty dict'):
            self.assertEqual({}, lookup(None))

        with self.subTest('Value not present in table returns empty dict'):
            self.assertEqual({}, lookup('Bumblebee'))

        with self.subTest('Value is in lookup table, but ignored'):
            self.assertEqual(
                IGNORED,
                lookup('Waspinator'),
            )

        with self.subTest('Value is in lookup table'):
            self.assertEqual(
                {'faction': 'Autobots'},
                lookup('Optimus Prime'),
            )

    def test_lookup_regex(self):
        lookup = partial(
            base_transformers.lookup_regex,
            table={
                'mega': {
                    LazyRegex(r'mega.*y$'): IGNORED,
                    LazyRegex(r'^mega'): {'faction': 'Decepticons'},
                },
                '': {
                    LazyRegex(r'prime$'): {
                        'faction': 'Autobots',
                        '_references': 'https://en.wikipedia.org/wiki/Autobot',
                    },
                },
            },
        )

        with self.subTest('Value is in lookup table'):
            self.assertEqual(
                {'faction': 'Autobots'},
                lookup('Optimus Prime', None),
            )

        with self.subTest('Stripped value is in lookup table'):
            self.assertEqual(
                {'faction': 'Decepticons'},
                lookup('   Megatron    ', None),
            )

        with self.subTest('Value is in lookup table, but ignored'):
            self.assertEqual(
                IGNORED,
                lookup('Megan Delaney', None),
            )

        with self.subTest('Value is not in lookup table'):
            with self.assertRaises(KeyError):
                lookup('Bumblebee', None)

        with self.subTest('None can not be stripped'):
            with self.assertRaises(AttributeError):
                lookup(None, None)

    def test_lookup_or_partial(self):
        lookup = partial(
            base_transformers.lookup_or_partial,
            table={
                'megatron': {'faction': 'Decepticons'},
                'optimus prime': {
                    'faction': 'Autobots',
                    '_references': 'https://en.wikipedia.org/wiki/Autobot',
                },
                'waspinator': IGNORED,
            },
            partial_table={
                'mega': {
                    LazyRegex(r'mega.*y$'): IGNORED,
                    LazyRegex(r'^mega'): {'faction': 'Decepticons'},
                },
                '': {
                    LazyRegex(r'prime$'): {
                        'faction': 'Autobots',
                        '_references': 'https://en.wikipedia.org/wiki/Autobot',
                    },
                },
            },
        )

        with self.subTest('Value is in lookup table'):
            self.assertEqual(
                {'faction': 'Autobots'},
                lookup('Optimus Prime', None),
            )

        with self.subTest('Stripped value is in lookup table'):
            self.assertEqual(
                {'faction': 'Decepticons'},
                lookup('Megatron/Galvatron', None),
            )

        with self.subTest('Value is in lookup table, but ignored'):
            self.assertEqual(
                IGNORED,
                lookup('Megan Delaney', None),
            )

        with self.subTest('Value is not in lookup table'):
            with self.assertRaises(KeyError):
                lookup('Bumblebee', None)

        with self.subTest('None can not be stripped'):
            with self.assertRaises(AttributeError):
                lookup(None, None)

    def test_lookup_tuple(self):
        lookup_table_tuple = {
            ('decepticons', 'megatron'): {'faction': 'Decepticons', 'rank': 10},
            ('autobots', 'optimus prime'): {
                'faction': 'Autobots',
                'rank': 10,
                '_references': 'https://en.wikipedia.org/wiki/Autobot',
            },
            ('insecticons', ANY_VALUE): {'faction': 'Decepticons', 'subfaction': 'Insecticons', 'rank': 35},
        }
        lookup_tuple = partial(
            base_transformers.lookup_tuple,
            table=lookup_table_tuple,
            fields=['manufacturer', 'product_name'],
        )
        model_class = unix.DmiType1DecodedValues

        with self.subTest('Exactly matching tuple is in lookup table'):
            self.assertEqual(
                {'faction': 'Autobots', 'rank': 10},
                lookup_tuple(None, model_class(manufacturer='Autobots', product_name='Optimus Prime')),
            )

        with self.subTest('Tuple with stripped values are in lookup table'):
            self.assertEqual(
                {'faction': 'Decepticons', 'rank': 10},
                lookup_tuple(None, model_class(manufacturer='   Decepticons', product_name='Megatron   ')),
            )

        with self.subTest('Partially matching tuple is in lookup table, matches due to ANY_VALUE'):
            self.assertEqual(
                {'faction': 'Decepticons', 'subfaction': 'Insecticons', 'rank': 35},
                lookup_tuple(None, model_class(manufacturer='Insecticons', product_name='Shrapnel')),
            )

        with self.subTest('Partially matching tuple is in copy of lookup table, matches due to ANY_VALUE'):
            self.assertEqual(
                {'faction': 'Decepticons', 'subfaction': 'Insecticons', 'rank': 35},
                base_transformers.lookup_tuple(
                    None,
                    model_class(manufacturer='Insecticons', product_name='Shrapnel'),
                    table=copy.deepcopy(lookup_table_tuple),
                    fields=['manufacturer', 'product_name'],
                ),
            )

        with self.subTest('Tuple is not in lookup table'):
            with self.assertRaises(KeyError):
                lookup_tuple(None, model_class(manufacturer='Autobots', product_name='Galvatron'))

        with self.subTest('Tuple with missing field (interpreted as empty string) is not in lookup table'):
            with self.assertRaises(KeyError):
                lookup_tuple(None, model_class(manufacturer='Autobots'))

        with self.subTest('Tuple with missing field is in lookup table due to ANY_VALUE replacement'):
            self.assertEqual(
                {'faction': 'Decepticons', 'subfaction': 'Insecticons', 'rank': 35},
                lookup_tuple(None, model_class(manufacturer='Insecticons')),
            )

    def test_lookup_tuple_xpaths(self):
        lookup = partial(
            base_transformers.lookup_tuple_xpaths,
            raw_data_model=None,
            table={
                ('gamma', ANY_VALUE): {'faction': 'Dominion'},
                ('alpha', ANY_VALUE): {'faction': 'Federation'},
                ('alpha', 'deep space 9'): {'faction': 'Federation', 'station': 'DS-9'},
                ('beta', 'deep space k-7'): {'faction': 'Federation', 'station': 'K-7'},
            },
            fields=['./@quadrant', './name/text()'],
        )

        with self.subTest('Exact match exists'):
            root = xml_utils.get_root(StringIO("<location quadrant='alpha'><name>Deep Space 9 </name></location>"))
            self.assertEqual({'faction': 'Federation', 'station': 'DS-9'}, lookup(root))

        with self.subTest('Partial match exists'):
            root = xml_utils.get_root(StringIO("<location quadrant='alpha'><name>Deep Space 4</name></location>"))
            self.assertEqual({'faction': 'Federation'}, lookup(root))

        with self.subTest('Partial match with missing element'):
            root = xml_utils.get_root(StringIO("<location quadrant='gamma'></location>"))
            self.assertEqual({'faction': 'Dominion'}, lookup(root))

        with self.subTest('Combination does not exist'):
            root = xml_utils.get_root(StringIO("<location quadrant='delta'><name>Caretaker array</name></location>"))
            with self.assertRaises(KeyError):
                lookup(root)

    def test_perform_tuple_lookup(self):
        lookup = partial(
            base_transformers.perform_tuple_lookup,
            table={
                ('autobots', 'optimus prime'): 1,
                ('decepticons', 'megatron'): 2,
                ('insecticons', ANY_VALUE): 3,
                (ANY_VALUE, 'hardshell'): 4,
                (ANY_VALUE, ANY_VALUE): 5,  # This is never matched, always one of the original fields is used.
            },
        )

        with self.subTest('Exact match exists'):
            self.assertEqual(1, lookup(Key('autobots', 'optimus prime')))

        with self.subTest('Matched with ANY_VALUE for name'):
            self.assertEqual(3, lookup(Key('insecticons', 'shockwave')))

        with self.subTest('Matched with ANY_VALUE for faction'):
            self.assertEqual(4, lookup(Key('', 'hardshell')))

        with self.subTest('First field is replaced by ANY_VALUE first, so that combination matches'):
            self.assertEqual(4, lookup(Key('insecticons', 'hardshell')))

        with self.subTest('Combination does not exist'):
            with self.assertRaises(KeyError):
                lookup(Key('', ''))

        with self.subTest('Combination does not exist'):
            with self.assertRaises(KeyError):
                lookup(Key('decepticons', ''))

    def test_lookup_datetime_range_table(self):
        lookup = partial(
            base_transformers.lookup_datetime_range_table,
            raw_data_model=None,
            table={
                0: 1,
                12: 2,
                300: 3,
                math.inf: 4,
            },
            field_name='_reliability',
        )
        values = [
            (1, 'NULL'),
            (1, None),
            (2, datetime.now(UTC).strftime('%Y-%m-%d_%H:%M:%S')),
            (2, (datetime.now(UTC) - timedelta(days=5)).strftime('%Y-%m-%d_%H:%M:%S')),
            (2, (datetime.now(UTC) - timedelta(days=5)).strftime('%d-%b-%y')),
            (3, (datetime.now(UTC) - timedelta(days=200)).strftime('%Y-%m-%d_%H:%M:%S')),
            (4, (datetime.now(UTC) - timedelta(days=600)).strftime('%Y-%m-%d_%H:%M:%S')),
            (4, (datetime.now(UTC) - timedelta(days=600)).strftime('%d-%b-%y')),
        ]
        for expected, value in values:
            with self.subTest(value=value):
                self.assertEqual(
                    {'_reliability': expected},
                    lookup(value),
                )

    def test_lookup_datetime_range_table_invalid(self):
        with self.subTest('Value outside table range'):
            with self.assertRaises(exceptions.TransformerError):
                base_transformers.lookup_datetime_range_table(
                    (datetime.now(UTC) - timedelta(days=200)).strftime('%Y-%m-%d_%H:%M:%S'),
                    None,
                    table={0: 1, 10: 2},
                    field_name='_reliability',
                )

        with self.subTest('Empty table raises exception'):
            with self.assertRaises(exceptions.TransformerError):
                base_transformers.lookup_datetime_range_table(
                    None,
                    None,
                    table={},
                    field_name='_reliability',
                )

    def test_make_boolean(self):
        transformer = partial(base_transformers.make_boolean, raw_data_model=None, field_name='foo')

        false_values = ['false', 'False', 'FALSE', 'fAlSe', '0', 'no', 'No', 'NO']
        for value in false_values:
            with self.subTest('Falsy value', value=value):
                self.assertEqual(
                    {'foo': False},
                    transformer(value),
                )

        true_values = ['true', 'True', 'TRUE', 'TrUe', '1', 'yes', 'Yes', 'YES']
        for value in true_values:
            with self.subTest('Truthy value', value=value):
                self.assertEqual(
                    {'foo': True},
                    transformer(value),
                )

        invalid_values = [None, 'something else', 'si']
        for value in invalid_values:
            with self.subTest('Invalid value raises error', value=value):
                with self.assertRaises((KeyError, AttributeError)):
                    transformer(value)

        with self.subTest('None can be allowed'):
            self.assertEqual(
                {'foo': None},
                transformer(None, allow_none=True),
            )

    def test_add_os_version_relative_reliability(self):
        mock_raw_data_model = mock.Mock(__reliability__=50)
        os_table = versioning_systems_reliability.OPERATING_SYSTEMS
        sample_os_no_version = {'publisher': 'michaelsoft', 'name': 'binbows'}
        sample_os_with_version = {'version': '2001 r1'}
        sample_os_with_version.update(sample_os_no_version)

        with self.subTest('No version in value returns unmodified value'):
            result = base_transformers.add_os_version_relative_reliability(
                sample_os_no_version,
                mock_raw_data_model,
            )
            self.assertEqual(sample_os_no_version, result)

        with self.subTest('Unknown publisher returns unmodified value'):
            result = base_transformers.add_os_version_relative_reliability(
                sample_os_with_version,
                mock_raw_data_model,
            )
            self.assertEqual(sample_os_with_version, result)

        for publisher in os_table:
            with self.subTest(
                f'Publisher "{publisher}" from lookup table results in _reliability_per_field being populated',
            ):
                result = base_transformers.add_os_version_relative_reliability(
                    {'publisher': publisher, 'version': 'does not matter here'},
                    mock_raw_data_model,
                )
                self.assertIn('_reliability_per_field', result)

    def test_adjust_reliability_dict(self):
        original = {
            'somevalue': 50,
            'something_else': 50,
        }
        adjustments = {
            'somevalue': 1,
        }

        with self.subTest('Without provided adjustments the original is returned unchanged'):
            self.assertEqual(
                original,
                base_transformers.adjust_reliability_dict(original, None),
            )

        with self.subTest('With empty provided adjustments the original is returned unchanged'):
            self.assertEqual(
                original,
                base_transformers.adjust_reliability_dict(original, {}),
            )

        with self.subTest('Value already in original is updated with value from adjustments'):
            self.assertEqual(
                {'somevalue': 51, 'something_else': 50},
                base_transformers.adjust_reliability_dict(original, adjustments),
            )

        with self.subTest('Adjusting value not in original results in default realibility with adjustment'):
            self.assertEqual(
                adjustments,
                base_transformers.adjust_reliability_dict({}, adjustments),
            )

        with self.subTest('Adjusting value not in original results in provided default realibility with adjustment'):
            self.assertEqual(
                {'somevalue': 26},
                base_transformers.adjust_reliability_dict({}, adjustments, default_reliability=25),
            )

    def test_version_number_reliability(self):
        value = '6.5'
        mock_raw_data_model = mock.Mock(__reliability__=50)

        with self.subTest('relative_reliability_function is not a callable raises Exception'):
            with self.assertRaises(TypeError):
                base_transformers.version_number_reliability(value, mock_raw_data_model, 'asdf')

        mock_callable = mock.Mock(return_value=1)

        with self.subTest('Returns transformed value when called with sensible args'):
            result = base_transformers.version_number_reliability(
                '6.5',
                mock_raw_data_model,
                mock_callable,
            )
            mock_callable.assert_called_once()
            self.assertEqual(
                result,
                {
                    'version': '6.5',
                    '_reliability_per_field': {'version': 51},
                },
            )

    def test_lookup_machine_model_and_vendor(self):
        with self.subTest('Is in lookup table'):
            self.assertEqual(
                {},
                base_transformers.lookup_machine_model_and_vendor(
                    '',
                    unix.DmiType1DecodedValues(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='unknown',
                ),
            )

        with self.subTest('Wrong table type raises exception'):
            with self.assertRaises(ValueError):
                base_transformers.lookup_machine_model_and_vendor(
                    '',
                    unix.DmiType1DecodedValues(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='bashir',
                )

    def test_make_tag(self):
        key = 'corporate_structure'
        value = 'bashir'

        with self.subTest('Default value for provided'):
            self.assertEqual(
                {'key': key, 'value': value, 'provided': False},
                base_transformers.make_tag(value, None, key),
            )

        with self.subTest('Value given for provided'):
            self.assertEqual(
                {'key': key, 'value': value, 'provided': True},
                base_transformers.make_tag(value, None, key, provided=True),
            )

        with self.subTest('Value is None which is not allowed'):
            with self.assertRaises(exceptions.TransformerError):
                base_transformers.make_tag(None, None, key, allow_none=False)

        with self.subTest('Value is None which is allowed'):
            self.assertEqual({}, base_transformers.make_tag(None, None, key, allow_none=True))

    def test_reconstruct_ip_address(self):
        with self.subTest('Unique reconstruction returns the IP in the named field'):
            self.assertEqual(
                {'ip_address': '100.200.150.250'},
                base_transformers.reconstruct_ip_address('100200150250', None, field_name='ip_address'),
            )

        with self.subTest('Multiple possible matches for string returns empty dictionary'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address('10101210', None, field_name='ip_address'),
            )

        with self.subTest('Different field name is respected'):
            self.assertEqual(
                {'host': '255.255.255.255'},
                base_transformers.reconstruct_ip_address('255255255255', None, field_name='host'),
            )

        with self.subTest('Ambiguous reconstruction returns empty dict'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address('1234567890', None, field_name='ip_address'),
            )

        with self.subTest('No valid reconstruction returns empty dict'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address('256256256256', None, field_name='ip_address'),
            )

        with self.subTest('Non-digit string returns empty dict'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address('not-an-ip', None, field_name='ip_address'),
            )

        with self.subTest('None with allow_none=True returns field set to None'):
            self.assertEqual(
                {'ip_address': None},
                base_transformers.reconstruct_ip_address(None, None, field_name='ip_address', allow_none=True),
            )

        with self.subTest('None with allow_none=False returns empty dict'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address(None, None, field_name='ip_address', allow_none=False),
            )

        with self.subTest('Already-dotted IP string returns empty dict (dots are non-digits)'):
            self.assertEqual(
                {},
                base_transformers.reconstruct_ip_address('10.10.12.10', None, field_name='ip_address'),
            )


class DatabaseTransformersTest(ArangoZaeTestCase):
    def test_count_records_in_same_evidence_set(self):
        transformer = partial(base_transformers.count_records_in_same_evidence_set, value=None, field_name='count')

        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id)
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
        self.db.save_relation(instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Single record in evidence set'):
            self.assertEqual({'count': 1}, transformer(raw_data_model=instance))

        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id),
            relations.FoundIn(),
            evidence_file,
        )
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id),
            relations.FoundIn(),
            evidence_file,
        )

        self.clear_caches()
        with self.subTest('Three records in same evidence set'):
            self.assertEqual({'count': 3}, transformer(raw_data_model=instance))

        evidence_file2 = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file2)
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id),
            relations.FoundIn(),
            evidence_file2,
        )

        self.clear_caches()
        with self.subTest('Four records in same evidence set'):
            self.assertEqual({'count': 4}, transformer(raw_data_model=instance))

        alt_evidence_file = files_factories.EvidenceFileFactory()
        alt_evidence_set = files_factories.EvidenceSetFactory()
        alt_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=alt_evidence_set._id)
        self.db.save_relation(alt_evidence_set, relations.Contains(), alt_evidence_file)
        self.db.save_relation(alt_instance, relations.FoundIn(), alt_evidence_file)

        self.clear_caches()
        with self.subTest('Still four records in same evidence set and one in other'):
            self.assertEqual({'count': 4}, transformer(raw_data_model=instance))
            self.assertEqual({'count': 1}, transformer(raw_data_model=alt_instance))

    def test_count_distinct_values_in_same_evidence_set(self):
        transformer = partial(
            base_transformers.count_distinct_values_in_same_evidence_set,
            value=None,
            field_name='count',
        )

        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        instance = oracle_db_factories.VInstanceFactory(
            _evidence_set_id=evidence_set._id,
            host_name='foo',
            instance_name='foo',
        )
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
        self.db.save_relation(instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Single set of unique values in evidence set'):
            self.assertEqual({'count': 1}, transformer(raw_data_model=instance, fields=['host_name']))
            self.assertEqual({'count': 1}, transformer(raw_data_model=instance, fields=['host_name', 'instance_name']))

        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(
                _evidence_set_id=evidence_set._id,
                host_name='foo',
                instance_name='bar',
            ),
            relations.FoundIn(),
            evidence_file,
        )
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(
                _evidence_set_id=evidence_set._id,
                host_name='bar',
                instance_name='foo',
            ),
            relations.FoundIn(),
            evidence_file,
        )

        self.clear_caches()
        with self.subTest('Two set of unique value in same evidence set'):
            self.assertEqual({'count': 2}, transformer(raw_data_model=instance, fields=['host_name']))

        with self.subTest('Three set of unique values in same evidence set'):
            self.assertEqual({'count': 3}, transformer(raw_data_model=instance, fields=['host_name', 'instance_name']))

        evidence_file2 = files_factories.EvidenceFileFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file2)
        self.db.save_relation(
            oracle_db_factories.VInstanceFactory(
                _evidence_set_id=evidence_set._id,
                host_name='baz',
                instance_name='foo',
            ),
            relations.FoundIn(),
            evidence_file2,
        )

        self.clear_caches()
        with self.subTest('Three (host) / two (instance) sets of unique value in same evidence set'):
            self.assertEqual({'count': 3}, transformer(raw_data_model=instance, fields=['host_name']))
            self.assertEqual({'count': 2}, transformer(raw_data_model=instance, fields=['instance_name']))

        alt_evidence_file = files_factories.EvidenceFileFactory()
        alt_evidence_set = files_factories.EvidenceSetFactory()
        alt_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=alt_evidence_set._id)
        self.db.save_relation(alt_evidence_set, relations.Contains(), alt_evidence_file)
        self.db.save_relation(alt_instance, relations.FoundIn(), alt_evidence_file)

        self.clear_caches()
        with self.subTest('Still four sets of unique values in same evidence set and one in other'):
            self.assertEqual({'count': 3}, transformer(raw_data_model=instance, fields=['host_name']))
            self.assertEqual({'count': 1}, transformer(raw_data_model=alt_instance, fields=['host_name']))
