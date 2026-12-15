# %%
from types import SimpleNamespace

from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.rv_tools import transformers, validators
from transformations.utils import has_numeric_domain_suffix


class HasNumericDomainSuffixTest(ZaeTestCase):
    def test_matches_names_with_numeric_suffix(self):
        for value in ['NATTMP-UBUNTU22.04', 'NATTMP-UBUNTU24.04', 'cceadmin3.0']:
            with self.subTest(value=value):
                self.assertTrue(has_numeric_domain_suffix(value))

    def test_does_not_match_other_values(self):
        for value in ['host.corp.net', 'host', '10.0.0.1', '10.0.0', 'host.', '', None, '::ffff:192.0.2.1']:
            with self.subTest(value=value):
                self.assertFalse(has_numeric_domain_suffix(value))


class DnsNameTest(ZaeTestCase):
    raw_data_model = SimpleNamespace(vm_name='vm-name')

    def test_validator_accepts_names_with_numeric_suffix(self):
        for value in ['NATTMP-UBUNTU22.04', 'NATTMP-UBUNTU24.04', 'cceadmin3.0']:
            with self.subTest(value=value):
                validators.dns_name(value, self.raw_data_model)

    def test_validator_accepts_regular_values(self):
        for value in ['host', 'host.corp.net', '10.0.0.1']:
            with self.subTest(value=value):
                validators.dns_name(value, self.raw_data_model)

    def test_validator_rejects_invalid_values(self):
        for value in ['-bashir', '10.0.0']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validators.dns_name(value, self.raw_data_model)

    def test_validator_falls_back_to_vm_name(self):
        validators.dns_name(None, SimpleNamespace(vm_name='NATTMP-UBUNTU22.04'))

    def test_transformer_keeps_numeric_suffix_in_name(self):
        self.assertEqual(
            {'name': 'nattmp-ubuntu22.04'},
            transformers.process_dns_name('NATTMP-UBUNTU22.04', self.raw_data_model),
        )
        self.assertEqual({'name': 'cceadmin3.0'}, transformers.process_dns_name('cceadmin3.0', self.raw_data_model))

    def test_transformer_still_splits_domain(self):
        self.assertEqual(
            {'name': 'host', 'domain_name': 'corp.net'},
            transformers.process_dns_name('HOST.corp.net', self.raw_data_model),
        )

    def test_transformer_keeps_ip_literals_as_ip_address(self):
        for value in ['10.0.0.1', '::ffff:192.0.2.1']:
            with self.subTest(value=value):
                self.assertEqual({'ip_address': value}, transformers.process_dns_name(value, self.raw_data_model))

    def test_validator_accepts_mixed_notation_ipv6(self):
        validators.dns_name('::ffff:192.0.2.1', self.raw_data_model)

    def test_transformer_falls_back_to_vm_name(self):
        self.assertEqual(
            {'name': 'cceadmin3.0'},
            transformers.process_dns_name('None', SimpleNamespace(vm_name='cceadmin3.0')),
        )
