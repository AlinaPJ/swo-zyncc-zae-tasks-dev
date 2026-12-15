# %%
from zae_data_models import generic
from zae_data_models.base_models import RawDataRecord

from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.generic.catalog import TRANSFORMATIONS

ABSTRACT_MACHINE = next(
    transformation for transformation in TRANSFORMATIONS if transformation['model_class'] is generic.RawAbstractMachine
)


class HostNameOrBlankTest(ZaeTestCase):
    validator = staticmethod(ABSTRACT_MACHINE['validators']['hostname'])
    transformer = staticmethod(ABSTRACT_MACHINE['transformers']['hostname'])

    def test_validator_accepts_blank_values(self):
        for value in (None, '', '   '):
            with self.subTest(value=value):
                self.assertIsNone(self.validator(value, RawDataRecord()))

    def test_validator_accepts_valid_host_name(self):
        for value in ('machine1.work', 'BASHIR-', 'BASHIR--', 'BASHIR-.example.test', 'host.example.test-'):
            with self.subTest(value=value):
                self.assertIsNone(self.validator(value, RawDataRecord()))

    def test_validator_rejects_invalid_host_name(self):
        for value in ('-', '-bashir'):
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    self.validator(value, RawDataRecord())

    def test_transformer_blank_values_give_no_data(self):
        for value in (None, '', '   '):
            with self.subTest(value=value):
                self.assertEqual({}, self.transformer(value, RawDataRecord()))

    def test_transformer_splits_host_name_and_domain(self):
        for value, expected in (
            ('Machine1.work', {'name': 'machine1', 'domain_name': 'work'}),
            (' Machine1.work ', {'name': 'machine1', 'domain_name': 'work'}),
            ('BASHIR-', {'name': 'bashir'}),
            ('BASHIR-.example.test', {'name': 'bashir', 'domain_name': 'example.test'}),
            ('host-.example.test-', {'name': 'host', 'domain_name': 'example.test'}),
        ):
            with self.subTest(value=value):
                self.assertEqual(expected, self.transformer(value, RawDataRecord()))


class IpAddressOrBlankTest(ZaeTestCase):
    validator = staticmethod(ABSTRACT_MACHINE['validators']['ip_address'])
    transformer = staticmethod(ABSTRACT_MACHINE['transformers']['ip_address'])

    def test_blank_values_are_valid_and_give_no_data(self):
        for value in (None, '', '   '):
            with self.subTest(value=value):
                self.assertIsNone(self.validator(value, RawDataRecord()))
                self.assertEqual({}, self.transformer(value, RawDataRecord()))

    def test_single_address(self):
        self.assertIsNone(self.validator('10.1.2.3', RawDataRecord()))
        self.assertEqual({'ip_address': '10.1.2.3'}, self.transformer(' 10.1.2.3 ', None))

    def test_multiple_addresses_prefer_first_usable_ipv4(self):
        for value in ('fe80::1, 2001:db8::5; 10.1.2.3, 10.9.9.9', '2001:db8::5 127.0.0.1 10.1.2.3'):
            with self.subTest(value=value):
                self.assertEqual({'ip_address': '10.1.2.3'}, self.transformer(value, None))

    def test_ipv6_used_when_no_ipv4(self):
        self.assertEqual({'ip_address': '2001:db8::5'}, self.transformer('fe80::1,2001:db8::5', None))

    def test_unusable_values_are_reported_without_skipping_the_record(self):
        for value in ('not-an-ip', '127.0.0.1', '169.254.1.1', '0.0.0.0', '10.1.2'):
            with self.subTest(value=value):
                self.assertEqual(1, len(self.validator(value, RawDataRecord())))
                self.assertEqual({}, self.transformer(value, None))
