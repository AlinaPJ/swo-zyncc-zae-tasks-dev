# %%

from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.transactions import validators


class ValidatorsTest(ZaeTestCase):
    def test_is_valid_metric(self):
        with self.subTest('valid metric returns True'):
            validators.is_valid_metric('dummy unit', None)

        with self.subTest('invalid metric raises ValidationError'):
            with self.assertRaisesRegex(
                ValidationError,
                "Entitlement metric 'invalid metric' does not match any supported metric categories",
            ):
                validators.is_valid_metric('invalid metric', None)

        with self.subTest('None value raises ValidationError'):
            with self.assertRaisesRegex(ValidationError, r'Value is None \(i\.e\. null\)'):
                validators.is_valid_metric(None, None)

    def test_is_valid_license_type(self):
        with self.subTest('known license type passes'):
            validators.is_valid_license_type('new', None)

        with self.subTest('expired license type passes'):
            validators.is_valid_license_type('expired', None)

        with self.subTest('unknown license type raises ValidationError'):
            with self.assertRaisesRegex(ValidationError, "Value 'unknown type' is not one of"):
                validators.is_valid_license_type('unknown type', None)
