# %%
from zae_data_models import snow

from taskrunner.test.utils import ZaeTestCase

from transformations.exceptions import ValidationError
from transformations.snow import validators


class ValidatorsTest(ZaeTestCase):
    def test_all_computers_operating_system(self):
        for normalized, original, warning in [
            ('VMware ESXi 7.0', 'Unrecognized OS', False),
            (None, 'VMware ESXi 7.0', False),
            ('', 'VMware ESXi 7.0', False),
            ('Unrecognized OS', 'VMware ESXi 7.0', True),
            (None, 'Unrecognized OS', True),
            (None, None, False),
        ]:
            with self.subTest(normalized=normalized, original=original):
                raw_data = snow.AllComputers(
                    operating_system=original,
                    operating_system_normalized=normalized,
                )
                messages = validators.all_computers_operating_system(normalized, raw_data)
                self.assertEqual(warning, bool(messages))
                if messages:
                    self.assertIn('unrecognized os', ' '.join(messages))
                    self.assertIn('operating_system.OPERATING_SYSTEMS', ' '.join(messages))
                self.assertEqual(normalized, raw_data.operating_system_normalized)
                self.assertEqual(original, raw_data.operating_system)

    def test_cores_per_processor(self):
        with self.subTest('Value present is validated as an integer'):
            validators.cores_per_processor('4', snow.AllComputers())

        with self.subTest('Value missing, falls back to total_cores/processors'):
            validators.cores_per_processor(
                None,
                snow.AllComputers(total_cores='8', processors='2'),
            )

        with self.subTest('Value missing, fallback also missing, raises ValidationError'):
            with self.assertRaises(ValidationError):
                validators.cores_per_processor(
                    None,
                    snow.AllComputers(computer_name='host1', total_cores=None, processors=None),
                )

        with self.subTest('Value missing, fallback also missing, allow_none=True passes'):
            validators.cores_per_processor(
                None,
                snow.AllComputers(total_cores=None, processors=None),
                allow_none=True,
            )
