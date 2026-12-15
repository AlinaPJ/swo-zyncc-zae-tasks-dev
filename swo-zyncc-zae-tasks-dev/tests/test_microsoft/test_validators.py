# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.microsoft import validators


class ValidatorsTest(ZaeTestCase):
    def test_in_shared_computer_activation_product_type(self):
        validators.in_shared_computer_activation_product_type('Microsoft 365 Apps for Enterprise', None)

        with self.assertRaisesRegex(
            ValidationError,
            'NoneType product type is not supported, please escalate for support.',
        ):
            validators.in_shared_computer_activation_product_type(None, None)

        with self.assertRaisesRegex(ValidationError, "Value 'unsupported product type' is a new product type"):
            validators.in_shared_computer_activation_product_type('Unsupported Product Type', None)
