# %%
from taskrunner.test.utils import ArangoZaeTestCase

from transformations import base_validators
from transformations.transactions import transformers


class TransformersTest(ArangoZaeTestCase):
    def test_make_datetime(self):
        valid_datetime_value = '01/01/2001'
        with self.subTest('returns field_name with parsed datetime for a valid datetime string'):
            self.assertEqual(
                {'bashir': base_validators.parse_datetime(valid_datetime_value)},
                transformers.make_datetime(valid_datetime_value, None, 'bashir'),
            )

        with self.subTest('Falsey value results in None as transformed value'):
            self.assertEqual(
                {'bashir': None},
                transformers.make_datetime('', None, 'bashir'),
            )

        with self.subTest('Non-datetime value raises ValueError'):
            with self.assertRaises(ValueError):
                transformers.make_datetime('jules', None, 'bashir')
