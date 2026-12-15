# %%
from datetime import UTC, datetime, timedelta, timezone
from functools import partial
from io import StringIO

from zae_data_models import relations, snow, unix
from zae_data_models.base_models import RawDataRecord

from taskrunner.task_utils.utils import LazyRegex
from taskrunner.test.factories import files_factories, oracle_db_factories, snow_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from raw_data_loading import xml_utils
from transformations import base_validators
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.utils import ANY_VALUE, IGNORED

LOOKUP_TABLE = {
    'julian bashir': {'faction': 'Defiant'},
    'jules bashir': IGNORED,
}
LOOKUP_TABLE_PARTIAL = {
    'crusher': {
        LazyRegex(r'wes.* crusher$'): IGNORED,
        LazyRegex(r'y crusher$'): {'ship': 'Enterprise'},
    },
    '': {
        LazyRegex(r'bashir$'): {'ship': 'Defiant'},
    },
}
LOOKUP_TABLE_TUPLE = {
    ('defiant', 'bashir'): {'ship': 'USS Defiant', 'rank': 10},
    ('voyager', 'emh'): {'ship': 'USS Voyager', 'rank': 10},
    ('enterprise', 'pulaski'): IGNORED,
    ('enterprise', ANY_VALUE): {'ship': 'USS Enterprise', 'rank': 35},
}


class BaseValidatorsTest(ZaeTestCase):
    def test_normalize_special_chars(self):
        value = ' \u200bAbC\t'
        self.assertEqual('AbC', base_validators.normalize_special_chars(value))

    def test_host_name(self):
        values = [None, '192.1.1.1', 'foo', 'foo.bar.baz', 'foo1.bar2', '12-123-12-123', 'machine-1.domain']
        for value in values:
            with self.subTest(value=value):
                base_validators.host_name(value, RawDataRecord(), allow_none=True)

    def test_host_name_invalid(self):
        values = [None, '', '1.1', 'foo.1', '-bashir.domain', 'bashir-.domain']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.host_name(value, RawDataRecord())

    def test_host_name_strip_trailing_hyphen(self):
        for value in ['FLEXSORTER-HMC-', 'bashir-.domain', 'foo--', '10-0-0-1-', 'host-.domain-']:
            with self.subTest(value=value):
                base_validators.host_name(value, RawDataRecord(), strip_trailing_hyphen=True)

    def test_host_name_strip_trailing_hyphen_invalid(self):
        for value in ['-', '-bashir', '1.1']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.host_name(value, RawDataRecord(), strip_trailing_hyphen=True)

    def test_host_name_ignore_empty(self):
        for value in [None, '']:
            with self.subTest(value=value):
                with self.assertRaises(IgnoranceError):
                    base_validators.host_name(value, RawDataRecord(), ignore_empty=True)

    def test_host_name_blank_as_none(self):
        for value in [None, '', '   ', ' foo.bar ']:
            with self.subTest(value=value):
                base_validators.host_name(value, RawDataRecord(), allow_none=True, blank_as_none=True)

        with self.subTest('Blank is not None by default'):
            with self.assertRaises(ValidationError):
                base_validators.host_name('   ', RawDataRecord(), allow_none=True)

        with self.subTest('Blank is still rejected when None is not allowed'):
            with self.assertRaises(ValidationError):
                base_validators.host_name('   ', RawDataRecord(), blank_as_none=True)

    def test_has_usable_ip_address(self):
        for value in [None, '', '   ', '10.1.2.3', '127.0.0.1, 10.1.2.3', 'fe80::1 2001:db8::5']:
            with self.subTest(value=value):
                self.assertIsNone(base_validators.has_usable_ip_address(value, RawDataRecord()))

        for value in ['not-an-ip', '127.0.0.1', 'fe80::1', '10.1.2']:
            with self.subTest(value=value):
                (message,) = base_validators.has_usable_ip_address(value, RawDataRecord())
                self.assertIn(f"No usable IP address found in '{value}'", message)

    def test_host_name_numeric_suffix_as_name(self):
        for value in ['NATTMP-UBUNTU22.04', 'cceadmin3.0', 'host.corp.net', '10.0.0.1']:
            with self.subTest(value=value):
                base_validators.host_name(value, RawDataRecord(), numeric_suffix_as_name=True)

        for value in ['-bashir', '10.0.0', '-ubuntu22.04']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.host_name(value, RawDataRecord(), numeric_suffix_as_name=True)

        with self.subTest('Numeric suffix is a domain by default'):
            with self.assertRaises(ValidationError):
                base_validators.host_name('NATTMP-UBUNTU22.04', RawDataRecord())

    def test_host_name_domain_field(self):
        validator = partial(base_validators.host_name, strip_trailing_hyphen=True, domain_field='domain_name')

        for value, domain_name in [
            ('IB-', 'corp.local'),
            ('ib-pc', 'corp.local'),
            ('IB-', 'CORP'),
            ('IB-', None),
            ('pc.sub', 'corp.local'),
            ('10-0-0-1-', 'corp.local'),
        ]:
            with self.subTest(value=value, domain_name=domain_name):
                validator(value, snow.AllComputers(computer_name=value, domain_name=domain_name))

        for value in ['-', '-ib']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validator(value, snow.AllComputers(computer_name=value, domain_name='corp.local'))

    def test_is_ipaddress(self):
        values = [None, '192.1.1.1', '2001:db8::']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_ipaddress(value, RawDataRecord(), allow_none=True)

    def test_is_ipaddress_invalid(self):
        values = [None, '', '1.1', 'foo.1', 'foo', 'foo.bar.baz', 'foo1.bar2']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_ipaddress(value, RawDataRecord())

    def test_is_not_none(self):
        values = ['', '1234', 'null', 'None', 'something']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_not_none(value, RawDataRecord())

    def test_is_not_none_invalid(self):
        with self.assertRaises(ValidationError):
            base_validators.is_not_none(None, RawDataRecord())

    def test_is_none(self):
        with self.subTest(value=None):
            base_validators.is_none(None, RawDataRecord())

    def test_is_none_invalid(self):
        values = ['', '1234', 'null', 'None', 'something']
        for value in values:
            with self.assertRaises(ValidationError):
                base_validators.is_none(value, RawDataRecord())

    def test_is_integer(self):
        values = ['0', '12']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_integer(value, RawDataRecord())

    def test_is_integer_invalid(self):
        values = ['1.21', ' 12', 'foo', 'nul', 'three', '-12']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none):
                    with self.assertRaises(ValidationError):
                        base_validators.is_integer(value, RawDataRecord(), allow_none=allow_none)

        for allow_negative in [True, False]:
            with self.subTest(value=None, allow_none=False, allow_negative=allow_negative):
                with self.assertRaises(ValidationError):
                    base_validators.is_integer(
                        None,
                        RawDataRecord(),
                        allow_none=False,
                        allow_negative=allow_negative,
                    )

    def test_is_integer_negative_allowed(self):
        values = ['-0', '-1', '-12']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none, allow_negative=True):
                    base_validators.is_integer(value, RawDataRecord(), allow_none=allow_none, allow_negative=True)

    def test_is_integer_negative_allowed_invalid(self):
        values = ['-', '--1', '+4', '-1.3', 'x', '0o755']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none, allow_negative=True):
                    with self.assertRaises(ValidationError):
                        base_validators.is_integer(
                            value,
                            RawDataRecord(),
                            allow_none=allow_none,
                            allow_negative=True,
                        )

    def test_is_integer_none_allowed(self):
        values = [None, '']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_integer(value, RawDataRecord(), allow_none=True)

    def test_is_integer_scientific(self):
        for value in ['1.00032E+11', '1,00032e11', '1E11', '100E-2', '0E+11', '0E+1000000000']:
            with self.subTest(value=value):
                base_validators.is_integer(value, RawDataRecord(), allow_scientific=True)
                with self.assertRaises(ValidationError):
                    base_validators.is_integer(value, RawDataRecord())

        for value in ['-1.2E+2', '-0E+1']:
            with self.subTest(value=value):
                base_validators.is_integer(value, RawDataRecord(), allow_negative=True, allow_scientific=True)
                with self.assertRaises(ValidationError):
                    base_validators.is_integer(value, RawDataRecord(), allow_scientific=True)

        for value in [None, '', '00012']:
            with self.subTest(value=value):
                base_validators.is_integer(value, RawDataRecord(), allow_none=True, allow_scientific=True)

    def test_is_integer_scientific_invalid(self):
        values = [
            '1.23E+1',
            '1E-1',
            '1.00000000000000000000000000001E+1',
            '1.2.3E+4',
            '1,234,567E+1',
            '1_000E+1',
            '1E+',
            '1E2suffix',
            ' 1E2',
            '1E2\n',
            '+1E2',
            'NaN',
            'Infinity',
            '12.0',
            '1E+1000000000',
            '1E+999999999999999999999999999999999999999999999999',
        ]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_integer(value, RawDataRecord(), allow_scientific=True)

    def test_is_uuid(self):
        values = [
            '12345678123456781234567812345678',
            '12345678-1234-5678-1234-567812345678',
            '00000000-0000-0000-0000-000000000000',
            'ffffffff-ffff-ffff-ffff-ffffffffffff',
        ]
        for value in values:
            with self.subTest(value=value):
                base_validators.is_uuid(value, RawDataRecord())

    def test_is_uuid_invalid(self):
        values = [
            'foo',
            '',
            'nul',
            '--1',
            '100.000.000',
            'gggggggg-gggg-gggg-gggg-gggggggggggg',
        ]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_uuid(value, RawDataRecord())

    def test_is_float(self):
        values = ['0', '12', '1.2', '0.0', '001.3', '1,2', 'nan', 'inf', '1.3']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_float(value, RawDataRecord())

    def test_is_float_invalid(self):
        values = ['foo', '', 'nul', '--1', '--1.1', '100.000.000', '1 1', '1.000,3']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_float(value, RawDataRecord())

    def test_is_processor_speed(self):
        values = ['1', '-12', '123.456', '9001 MHz']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_processor_speed(value, RawDataRecord())

    def test_is_processor_speed_invalid(self):
        values = ['1.1.1.1', 'MHz 9000', '5656MHz']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_processor_speed(value, RawDataRecord())

    def test_is_positive_integer(self):
        values = ['1', '12', '123456']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none):
                    base_validators.is_positive_integer(value, RawDataRecord(), allow_none=allow_none)

        with self.subTest(value=None, allow_none=True):
            base_validators.is_positive_integer(None, RawDataRecord(), allow_none=True)

    def test_is_positive_integer_invalid(self):
        values = ['-12', '0', '-0', '1.2']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none):
                    with self.assertRaises(ValidationError):
                        base_validators.is_positive_integer(value, RawDataRecord(), allow_none=allow_none)

        with self.subTest(value=None, allow_none=False):
            with self.assertRaises(ValidationError):
                base_validators.is_positive_integer(None, RawDataRecord(), allow_none=False)

    def test_is_positive_integer_scientific(self):
        for value in ['1.00032E+11', '1,00032e11', '100E-2', '12', None]:
            with self.subTest(value=value):
                base_validators.is_positive_integer(value, RawDataRecord(), allow_none=True, allow_scientific=True)

        for value in ['1.00032E+11', '0E+11', '-1E+2', '1.23E+1', '']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_positive_integer(value, RawDataRecord(), allow_none=True)

        for value in ['0', '0E+11', '-0E+11', '-1E+2', '1.23E+1', '', None]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_positive_integer(value, RawDataRecord(), allow_scientific=True)

    def test_is_boolean(self):
        values = ['true', 'false', 'TRUE', 'FALSE', 'True', 'faLSE', '0', '1', 'Yes', 'yes', 'No', 'no', 'YES', 'NO']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none):
                    base_validators.is_boolean(value, RawDataRecord(), allow_none=allow_none)

        with self.subTest(value=None, allow_none=True):
            base_validators.is_boolean(None, RawDataRecord(), allow_none=True)

    def test_is_boolean_invalid(self):
        values = ['y', 'n', 't', 'ja']
        for value in values:
            for allow_none in [True, False]:
                with self.subTest(value=value, allow_none=allow_none):
                    with self.assertRaises(ValidationError):
                        base_validators.is_boolean(value, RawDataRecord(), allow_none=allow_none)

        with self.subTest(value=None, allow_none=False):
            with self.assertRaises(ValidationError):
                base_validators.is_boolean(None, RawDataRecord(), allow_none=False)

    def test_make_lookup_key(self):
        values = [
            ('bashir', '    bashir    '),
            ('emh', 'EMH'),
            ('beverly  crusher', 'beverly\xa0 crusher'),
            ('julian bashir', '  \xa0 Julian\xa0Bashir  '),
            ('bashir', '\u200fbashir'),
            ('bashir', '       \u200fbashir'),
            ('bashir crusher', 'bashir\ncrusher\n'),
            ('bashir    crusher', 'bashir\t\t\t\tcrusher\t'),
        ]
        for expected, value in values:
            with self.subTest(value=value):
                self.assertEqual(expected, base_validators.make_lookup_key(value))

    def test_make_tuple_lookup_key(self):
        model_class = unix.DmiType1DecodedValues
        raw_data_model = model_class(manufacturer='   defiant   ', product_name='Julian Bashir')
        key = base_validators.make_tuple_lookup_key(raw_data_model, fields=['manufacturer', 'product_name'])

        with self.subTest('Values are stripped'):
            self.assertEqual('defiant', key.manufacturer)

        with self.subTest('Values are lower cased'):
            self.assertEqual('julian bashir', key.product_name)

        with self.subTest('Keys can be compared to tuples'):
            self.assertEqual(('defiant', 'julian bashir'), key)

        key = base_validators.make_tuple_lookup_key(model_class(), fields=['manufacturer', 'product_name'])
        with self.subTest('Missing fields are replaced by empty string'):
            self.assertEqual(('', ''), key)

    def test_is_in_lookup_table(self):
        is_in_lookup = partial(
            base_validators.is_in_lookup_table,
            table=LOOKUP_TABLE,
        )

        with self.subTest('Is in lookup table'):
            is_in_lookup('Julian Bashir', None)

        with self.subTest('A stripped version is in lookup table'):
            is_in_lookup('   Julian Bashir   ', None)

        with self.subTest('None is allowed, but not looked up'):
            is_in_lookup(None, None, allow_none=True)

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Jules Bashir', None)

        with self.subTest('Is not in lookup table'):
            with self.assertRaises(ValidationError):
                is_in_lookup('Beverly Crusher', None)

        with self.subTest('None is not a valid key'):
            with self.assertRaises(ValidationError):
                is_in_lookup(None, None)

    def test_is_in_lookup_table_regex(self):
        is_in_lookup = partial(
            base_validators.is_in_lookup_table_regex,
            table=LOOKUP_TABLE_PARTIAL,
        )

        with self.subTest('Is in lookup table'):
            is_in_lookup('Julian Bashir', None)

        with self.subTest('A stripped version is in lookup table'):
            is_in_lookup('   Beverly Crusher   ', None)

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Wesley Crusher', None)

        with self.subTest('Is not in lookup table'):
            with self.assertRaises(ValidationError):
                is_in_lookup('Jack Crusher', None)

        with self.subTest('None is not a valid key'):
            with self.assertRaises(ValidationError):
                is_in_lookup(None, None)

    def test_is_in_lookup_or_partial(self):
        is_in_lookup = partial(
            base_validators.is_in_lookup_or_partial,
            table=LOOKUP_TABLE,
            partial_table=LOOKUP_TABLE_PARTIAL,
        )

        with self.subTest('Is in lookup table'):
            is_in_lookup('Julian Bashir', None)

        with self.subTest('Is in partial lookup table'):
            self.assertIsNotNone(is_in_lookup('Bashir', None))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Jules Bashir', None)

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Wesley Crusher', None)

        with self.subTest('Is not in either lookup table'):
            with self.assertRaises(ValidationError):
                is_in_lookup('Jack Crusher', None)

        with self.subTest('None is not a valid key'):
            with self.assertRaises(ValidationError):
                is_in_lookup(None, None)

    def test_tuple_string(self):
        with self.subTest('Double quotes are escaped and back slashes kept'):
            key = ('"auto"bots', 'c:\\program\\ie')
            self.assertEqual("('\"auto\"bots', 'c:\\program\\ie')", base_validators.tuple_string(key))

        with self.subTest('Single quotes are escaped'):
            key = ('autobots', "optimu's prime")
            self.assertEqual("('autobots', 'optimu\\'s prime')", base_validators.tuple_string(key))

    def test_is_in_lookup_table_tuple(self):
        is_in_lookup_tuple = partial(
            base_validators.is_in_lookup_table_tuple,
            table=LOOKUP_TABLE_TUPLE,
            fields=['manufacturer', 'product_name'],
        )
        model_class = unix.DmiType1DecodedValues

        with self.subTest('Exactly matching tuple is in lookup table'):
            is_in_lookup_tuple(None, model_class(manufacturer='Voyager', product_name='EMH'))

        with self.subTest('Tuple with stripped values are in lookup table'):
            is_in_lookup_tuple(None, model_class(manufacturer='   Defiant', product_name='Bashir   '))

        with self.subTest('Partially matching tuple is in lookup table, matches due to ANY_VALUE'):
            is_in_lookup_tuple(None, model_class(manufacturer='Enterprise', product_name='Crusher'))

        with self.subTest('Tuple is not in lookup table'):
            with self.assertRaises(ValidationError):
                is_in_lookup_tuple(None, model_class(manufacturer='Cerritos', product_name="T'Ana"))

        with self.subTest('Missing keys interpreted as empty string, no match here'):
            with self.assertRaises(ValidationError):
                is_in_lookup_tuple(None, model_class(manufacturer='Defiant'))

        with self.subTest('Missing keys interpreted as empty string, matches due to ANY_VALUE'):
            is_in_lookup_tuple(None, model_class(manufacturer='Enterprise'))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup_tuple(None, model_class(manufacturer='Enterprise', product_name='Pulaski'))

    def test_is_in_lookup_table_tuple_xml(self):
        is_in_lookup_tuple = partial(
            base_validators.is_in_lookup_table_tuple,
            raw_data_model=RawDataRecord(),
            table=LOOKUP_TABLE_TUPLE,
            fields=['./@manufacturer', './@product_name'],
            xpaths=True,
        )

        with self.subTest('Exactly matching tuple is in lookup table'):
            is_in_lookup_tuple(
                xml_utils.get_root(StringIO('<transformer manufacturer="Voyager" product_name="EMH" />')),
            )

        with self.subTest('Tuple with stripped values are in lookup table'):
            is_in_lookup_tuple(
                xml_utils.get_root(StringIO('<transformer manufacturer="Defiant  " product_name="  Bashir" />')),
            )

        with self.subTest('Partially matching tuple is in lookup table, matches due to ANY_VALUE'):
            is_in_lookup_tuple(
                xml_utils.get_root(StringIO('<transformer manufacturer="Enterprise" product_name="Crusher" />')),
            )

        with self.subTest('Tuple is not in lookup table'):
            with self.assertRaises(ValidationError):
                is_in_lookup_tuple(
                    xml_utils.get_root(StringIO('<transformer manufacturer="Cerritos" product_name="T\'Ana" />')),
                )

        with self.subTest('Missing keys interpreted as empty string, no match here'):
            with self.assertRaises(ValidationError):
                is_in_lookup_tuple(xml_utils.get_root(StringIO('<transformer manufacturer="Defiant" />')))

        with self.subTest('Missing keys interpreted as empty string, matches due to ANY_VALUE'):
            is_in_lookup_tuple(xml_utils.get_root(StringIO('<transformer manufacturer="Enterprise" />')))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup_tuple(
                    xml_utils.get_root(StringIO('<transformer manufacturer="Enterprise" product_name="Pulaski" />')),
                )

    def test_is_in_lookup_table_soft(self):
        is_in_lookup = partial(
            base_validators.is_in_lookup_table_soft,
            table=LOOKUP_TABLE,
        )

        with self.subTest('Is in lookup table'):
            self.assertIsNone(is_in_lookup('Julian Bashir', None))

        with self.subTest('A stripped version is in lookup table'):
            self.assertIsNone(is_in_lookup('   Julian Bashir   ', None))

        with self.subTest('Do not complain about missing None'):
            self.assertIsNone(is_in_lookup(None, None))

        with self.subTest('Do not complain about missing empty string'):
            self.assertIsNone(is_in_lookup('', None))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Jules Bashir', None)

        with self.subTest('Is not in lookup table'):
            self.assertIsNotNone(is_in_lookup('Beverly Crusher', None))

    def test_is_in_lookup_or_partial_soft(self):
        is_in_lookup = partial(
            base_validators.is_in_lookup_or_partial_soft,
            table=LOOKUP_TABLE,
            partial_table=LOOKUP_TABLE_PARTIAL,
        )

        with self.subTest('Is in lookup table'):
            self.assertIsNone(is_in_lookup('Julian Bashir', None))

        with self.subTest('Is in partial lookup table'):
            self.assertIsNotNone(is_in_lookup('Bashir', None))

        with self.subTest('None is not a valid key'):
            self.assertIsNone(is_in_lookup(None, None))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Jules Bashir', None)

        with self.subTest('Is in partial lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup('Wesley Crusher', None)

        with self.subTest('Is not in either lookup table'):
            self.assertIsNotNone(is_in_lookup('Jack Crusher', None))

    def test_is_in_lookup_table_tuple_soft(self):
        is_in_lookup_tuple = partial(
            base_validators.is_in_lookup_table_tuple_soft,
            table=LOOKUP_TABLE_TUPLE,
            fields=['manufacturer', 'product_name'],
        )
        model_class = unix.DmiType1DecodedValues

        with self.subTest('Exactly matching tuple is in lookup table'):
            self.assertIsNone(is_in_lookup_tuple(None, model_class(manufacturer='Voyager', product_name='EMH')))

        with self.subTest('Tuple with stripped values are in lookup table'):
            self.assertIsNone(
                is_in_lookup_tuple(None, model_class(manufacturer='   Defiant', product_name='Bashir   ')),
            )

        with self.subTest('Partially matching tuple is in lookup table, matches due to ANY_VALUE'):
            self.assertIsNone(is_in_lookup_tuple(None, model_class(manufacturer='Enterprise', product_name='Crusher')))

        with self.subTest('Tuple is not in lookup table'):
            self.assertIsNotNone(is_in_lookup_tuple(None, model_class(manufacturer='Cerritos', product_name="T'Ana")))

        with self.subTest('Missing keys interpreted as empty string, no match here'):
            self.assertIsNotNone(is_in_lookup_tuple(None, model_class(manufacturer='Defiant')))

        with self.subTest('Missing keys interpreted as empty string, matches due to ANY_VALUE'):
            self.assertIsNone(is_in_lookup_tuple(None, model_class(manufacturer='Enterprise')))

        with self.subTest('Is in lookup table, but ignored'):
            with self.assertRaises(IgnoranceError):
                is_in_lookup_tuple(None, model_class(manufacturer='Enterprise', product_name='Pulaski'))

    def test_is_one_of(self):
        allowed_options = {'foo', 'bar', '123', ''}
        values = ['foo', 'bar', '123', 'Foo', 'bAR    ', '']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_one_of(value, RawDataRecord(), values=allowed_options)

        with self.subTest(value=None):
            base_validators.is_one_of(None, RawDataRecord(), values=allowed_options, allow_none=True)

    def test_is_one_of_invalid(self):
        allowed_options = {'foo', 'bar', '123'}
        values = ['food', 'Bashir', 'Baz', '1', '', None]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_one_of(value, RawDataRecord(), values=allowed_options)

    def test_is_date(self):
        values = [
            '2010-10-10_10:10:10',
            '10/10/2010 10:10:10',
            '2010-1-1_1:1:1',
            '2010-10-10',
            '20101010',
            '10.10.2010',
        ]
        for value in values:
            with self.subTest(value=value):
                base_validators.is_date(value, None)

        with self.subTest(value=None, allow_none=True):
            base_validators.is_date(value, None, allow_none=True)

    def test_is_date_invalid(self):
        values = ['', None]
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_date(value, None)

    def test_is_date_or_null(self):
        values = [
            '2010-10-10_10:10:10',
            '10/10/2010 10:10:10',
            '2010-1-1_1:1:1',
            '',
            'NULL',
            '10-MAY-17',
            '2010-10-10',
            '20101010',
            '10.10.2010',
            '2024/04/09 07:16',
        ]
        for value in values:
            with self.subTest(value=value):
                base_validators.is_date_or_null(value, None)

    def test_is_date_or_null_invalid(self):
        values = ['NOPE', 'None', 'Nada']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_date_or_null(value, None)

    def test_is_date_in_the_past(self):
        values = ['2010-10-10_10:10:10', '']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_date_in_the_past(value, None)

    def test_is_date_in_the_past_invalid(self):
        values = ['2310-10-10_10:10:10']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_date_in_the_past(value, None)

    def test_parse_datetime(self):
        values = [
            (datetime(2010, 10, 10, 10, 10, 10, tzinfo=UTC), '2010-10-10_10:10:10'),
            (datetime(2000, 10, 10, 10, 10, 10, tzinfo=UTC), '2000-10-10T10:10:10'),
            (datetime(2000, 1, 2, 3, 4, 5, tzinfo=UTC), '2000-01-02_03:04:05'),
            (datetime(2022, 7, 14, 7, 11, 50, tzinfo=UTC), '14-7-2022 07:11:50'),
            (datetime(2000, 1, 2, 3, 4, 5, tzinfo=UTC), '2000-1-2_3:4:5'),
            (datetime(2000, 1, 2, 0, 0, 0, tzinfo=UTC), '02-Jan-00'),
            (datetime(2000, 1, 2, 0, 0, 0, tzinfo=UTC), '2-JAN-00'),
            (datetime(2023, 1, 13, 0, 0, 0, tzinfo=UTC), '13-1-2023'),
            (datetime(2023, 1, 13, 0, 0, 0, tzinfo=UTC), '1-13-2023'),
            (datetime(2023, 1, 2, 0, 0, 0, tzinfo=UTC), '1-2-2023'),
            (datetime(2023, 1, 13, 0, 0, 0, tzinfo=UTC), '13/1/2023'),
            (datetime(2023, 1, 13, 0, 0, 0, tzinfo=UTC), '1/13/2023'),
            (datetime(2023, 1, 2, 0, 0, 0, tzinfo=UTC), '1/2/2023'),
            (datetime(2023, 1, 2, 0, 0, 0, tzinfo=UTC), '20230102'),
            (datetime(2023, 7, 9, 7, 9, 5, tzinfo=UTC), '2023-07-09 07:09:05+00:00'),
            (datetime(2023, 7, 9, 7, 9, 5, tzinfo=timezone(timedelta(hours=5))), '2023-7-9_7:9:5+05:00'),
            (
                datetime(2023, 7, 9, 7, 9, 5, tzinfo=timezone(timedelta(hours=5, minutes=9))),
                '2023-07-09T07:09:05+05:09',
            ),
            (datetime(2023, 7, 9, 7, 9, 5, tzinfo=UTC), '2023-07-09T07:09:05Z'),
            (datetime(2023, 7, 9, 7, 9, 5, tzinfo=timezone(timedelta(hours=1))), '2023-07-09 07:09:05 MEZ'),
            (datetime(2023, 7, 9, 7, 9, 5, tzinfo=timezone(timedelta(hours=13))), '2023-07-09 07:09:05 NZDT'),
        ]
        for expected, value in values:
            with self.subTest(value=value):
                self.assertEqual(expected, base_validators.parse_datetime(value))

    def test_is_alphanumeric(self):
        values = ['bashir', 'ds9', '1701']
        for value in values:
            with self.subTest(value=value):
                base_validators.is_alphanumeric(value, None)

    def test_is_alphanumeric_invalid(self):
        values = ['', '-', '_', 'bashir.julian']
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    base_validators.is_alphanumeric(value, None)

    def test_lookup_machine_model_and_vendor(self):
        with self.subTest('Is in lookup table'):
            base_validators.lookup_machine_model_and_vendor(
                '',
                unix.DmiType1DecodedValues(manufacturer=''),
                vendor_attribute='manufacturer',
                table_type='unknown',
            )

        with self.subTest('Raise ValidationError if model is None'):
            with self.assertRaises(ValidationError):
                base_validators.lookup_machine_model_and_vendor(
                    None,
                    unix.DmiType1DecodedValues(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='unknown',
                )

        with self.subTest('Raise ValidationError if vendor is None'):
            with self.assertRaises(ValidationError):
                base_validators.lookup_machine_model_and_vendor(
                    '',
                    unix.DmiType1DecodedValues(manufacturer=None),
                    vendor_attribute='manufacturer',
                    table_type='unknown',
                )

        with self.subTest('Is in other type lookup table, so ignored'):
            with self.assertRaises(IgnoranceError):
                base_validators.lookup_machine_model_and_vendor(
                    '',
                    unix.DmiType1DecodedValues(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='physical',
                )

        with self.subTest('Invalid table_type, raises KeyError'):
            with self.assertRaises(KeyError):
                base_validators.lookup_machine_model_and_vendor(
                    '',
                    unix.DmiType1DecodedValues(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='bashir',
                )

        with self.subTest('None model is not physical machine, raises IgnoranceError'):
            with self.assertRaises(IgnoranceError):
                base_validators.lookup_machine_model_and_vendor(
                    None,
                    snow.AllComputers(manufacturer=''),
                    vendor_attribute='manufacturer',
                    table_type='physical',
                    report_none=False,
                )

    def test_raise_validation_error_custom(self):
        evidence_set = files_factories.EvidenceSetFactory()
        virtual_server = snow_factories.AllVirtualServersFactory(_evidence_set_id=evidence_set._id)
        values = [
            'bashir',
            1701,
            None,
            '',
        ]
        for value in values:
            with self.subTest('Value not supported', value=value):
                with self.assertRaisesRegex(
                    ValidationError,
                    f'{value} is not supported. Please investigate this scenario and extend the transformations',
                ):
                    base_validators.raise_validation_error_custom(
                        value,
                        virtual_server,
                        message='is not supported. Please investigate this scenario and extend the transformations',
                    )

    def test_is_reconstructable_ip_address_soft(self):
        with self.subTest('Unique reconstruction returns None (success)'):
            self.assertIsNone(
                base_validators.is_reconstructable_ip_address_soft('10101210', RawDataRecord()),
            )

        with self.subTest('Ambiguous reconstruction still returns None (at least one valid parse)'):
            self.assertIsNone(
                base_validators.is_reconstructable_ip_address_soft('11111', RawDataRecord()),
            )

        with self.subTest('No valid reconstruction returns a set with error message'):
            result = base_validators.is_reconstructable_ip_address_soft('256256256256', RawDataRecord())
            self.assertIsInstance(result, set)
            self.assertEqual(1, len(result))

        with self.subTest('Empty string returns a set'):
            result = base_validators.is_reconstructable_ip_address_soft('', RawDataRecord())
            self.assertIsInstance(result, set)

        with self.subTest('Non-digit string returns a set'):
            result = base_validators.is_reconstructable_ip_address_soft('abc', RawDataRecord())
            self.assertIsInstance(result, set)

        with self.subTest('None with allow_none=True returns None'):
            self.assertIsNone(
                base_validators.is_reconstructable_ip_address_soft(None, RawDataRecord(), allow_none=True),
            )

        with self.subTest('None with allow_none=False returns a set (cannot reconstruct "None")'):
            result = base_validators.is_reconstructable_ip_address_soft(None, RawDataRecord(), allow_none=False)
            self.assertIsInstance(result, set)

    def test_is_ipaddress_with_attempt_reconstruction(self):
        with self.subTest('Valid real IP still passes with attempt_reconstruction=True'):
            base_validators.is_ipaddress('192.168.1.1', RawDataRecord(), attempt_reconstruction=True)

        with self.subTest('Stripped IP with unique reconstruction passes'):
            base_validators.is_ipaddress('10101210', RawDataRecord(), attempt_reconstruction=True)

        with self.subTest('Stripped IP with ambiguous reconstruction returns None (soft validator accepts any parse)'):
            self.assertIsNone(
                base_validators.is_ipaddress('11111', RawDataRecord(), attempt_reconstruction=True),
            )

        with self.subTest('Non-reconstructable value returns a set of messages'):
            result = base_validators.is_ipaddress('256256256256', RawDataRecord(), attempt_reconstruction=True)
            self.assertIsInstance(result, set)

        with self.subTest('Non-IP non-reconstructable string returns a set of messages'):
            result = base_validators.is_ipaddress('not-an-ip', RawDataRecord(), attempt_reconstruction=True)
            self.assertIsInstance(result, set)

        with self.subTest('None with allow_none=True returns None regardless of flag'):
            self.assertIsNone(
                base_validators.is_ipaddress(None, RawDataRecord(), allow_none=True, attempt_reconstruction=True),
            )

        with self.subTest('attempt_reconstruction=False retains original behaviour'):
            with self.assertRaises(ValidationError):
                base_validators.is_ipaddress('10101210', RawDataRecord(), attempt_reconstruction=False)


class DatabaseValidatorsTest(ArangoZaeTestCase):
    def test_this_objects_values_are_only_combination_in_evidence_set(self):
        for _ in range(2):
            evidence_set = files_factories.EvidenceSetFactory()
            evidence_file = files_factories.EvidenceFileFactory()
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
            instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id, host_name='foo')
            self.db.save_relation(instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('No other host_names in this evidence set is ok'):
            base_validators.this_objects_values_are_only_combination_in_evidence_set(None, instance, ('host_name',))

        similar_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id, host_name='foo')
        self.db.save_relation(similar_instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Another object from same evidence set with same value for host_name is ok'):
            base_validators.this_objects_values_are_only_combination_in_evidence_set(None, instance, ('host_name',))

        different_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id, host_name='bar')
        self.db.save_relation(different_instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Another object from same evidence set but different value for host_name is bad'):
            with self.assertRaises(ValidationError):
                base_validators.this_objects_values_are_only_combination_in_evidence_set(None, instance, ('host_name',))

    def test_one_per_evidence_set(self):
        evidence_set = files_factories.EvidenceSetFactory()
        evidence_file = files_factories.EvidenceFileFactory()
        instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id)
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
        self.db.save_relation(instance, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Single raw data instance with a related evidence set is ok'):
            base_validators.one_per_evidence_set(None, instance)

        other_evidence_file = files_factories.EvidenceFileFactory()
        other_evidence_set = files_factories.EvidenceSetFactory()
        other_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=other_evidence_set._id)
        self.db.save_relation(other_evidence_set, relations.Contains(), other_evidence_file)
        self.db.save_relation(other_instance, relations.FoundIn(), other_evidence_file)

        self.clear_caches()
        with self.subTest('Still single raw data instance in same evidence set is ok'):
            base_validators.one_per_evidence_set(None, instance)

        instance2 = oracle_db_factories.VInstanceFactory(_evidence_set_id=evidence_set._id)
        self.db.save_relation(instance2, relations.FoundIn(), evidence_file)

        self.clear_caches()
        with self.subTest('Multiple raw data instances with a related evidence set is bad'):
            with self.assertRaises(ValidationError):
                base_validators.one_per_evidence_set(None, instance)

    def test_is_equal(self):
        raw_data_model = unix.Lscpu(model_name='test model')
        with self.subTest('Values exactly match'):
            base_validators.is_equal(
                'test model',
                raw_data_model,
                comparison_field='model_name',
                allow_none=True,
            )

        with self.subTest('Value match case-insensitively'):
            base_validators.is_equal(
                'Test MODEL',
                raw_data_model,
                comparison_field='model_name',
                allow_none=True,
            )

        with self.subTest('Ok if value is None'):
            base_validators.is_equal(
                None,
                raw_data_model,
                comparison_field='model_name',
                allow_none=True,
            )

        with self.subTest('Ok if comparison field is None'):
            base_validators.is_equal(
                'test model',
                raw_data_model,
                comparison_field='virtualization_type',
                allow_none=True,
            )

        with self.subTest('Invalid if value is None and None is not allowed'):
            with self.assertRaises(ValidationError):
                base_validators.is_equal(
                    None,
                    raw_data_model,
                    comparison_field='model_name',
                )

        with self.subTest('Invalid if comparison field is None and None is not allowed'):
            with self.assertRaises(ValidationError):
                base_validators.is_equal(
                    'test model',
                    raw_data_model,
                    comparison_field='virtualization_type',
                )
