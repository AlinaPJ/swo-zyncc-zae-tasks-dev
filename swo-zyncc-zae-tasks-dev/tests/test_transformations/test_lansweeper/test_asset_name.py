# %%
from functools import partial
from types import SimpleNamespace

from taskrunner.test.utils import ZaeTestCase

from transformations import base_transformers, base_validators
from transformations.exceptions import IgnoranceError


class AllDevicesHostNameTest(ZaeTestCase):
    validator = staticmethod(
        partial(base_validators.host_name, strip_trailing_hyphen=True, domain_field='domain', ignore_empty=True),
    )
    transformer = staticmethod(
        partial(base_transformers.process_host_name, strip_trailing_hyphen=True, domain_field='domain'),
    )

    def test_validator_accepts_trailing_dash(self):
        self.validator('BASHIR-', SimpleNamespace(domain=None))

    def test_validator_accepts_trailing_dash_with_domain(self):
        self.validator('BASHIR-', SimpleNamespace(domain='example.test'))

    def test_validator_ignores_empty(self):
        with self.assertRaises(IgnoranceError):
            self.validator('', SimpleNamespace(domain=None))

    def test_transformer_strips_trailing_dash(self):
        self.assertEqual(
            {'name': 'bashir'},
            self.transformer('BASHIR-', SimpleNamespace(domain=None)),
        )

    def test_transformer_strips_trailing_dash_with_domain(self):
        self.assertEqual(
            {'name': 'bashir', 'domain_name': 'example.test'},
            self.transformer('BASHIR-', SimpleNamespace(domain='example.test')),
        )
