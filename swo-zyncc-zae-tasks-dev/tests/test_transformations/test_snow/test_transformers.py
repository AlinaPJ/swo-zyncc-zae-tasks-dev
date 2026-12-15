# %%
from zae_data_models import snow

from taskrunner.test.utils import ZaeTestCase

from transformations.snow import transformers


class TransformersTest(ZaeTestCase):
    def test_all_computers_operating_system(self):
        for normalized, original, recognized in [
            ('VMware ESXi 7.0', 'Oracle Solaris 11.4', True),
            (None, 'VMware ESXi 7.0', True),
            ('', 'VMware ESXi 7.0', True),
            ('Unrecognized OS', 'VMware ESXi 7.0', False),
            (None, 'Unrecognized OS', False),
            (None, None, False),
        ]:
            with self.subTest(normalized=normalized, original=original):
                raw_data = snow.AllComputers(
                    operating_system=original,
                    operating_system_normalized=normalized,
                )
                result = transformers.all_computers_operating_system(normalized, raw_data)
                if recognized:
                    self.assertEqual('vmware', result['publisher'])
                    self.assertEqual('esxi', result['name'])
                    self.assertEqual('7.0', result['version'])
                else:
                    self.assertEqual({}, result)
                self.assertEqual(normalized, raw_data.operating_system_normalized)
                self.assertEqual(original, raw_data.operating_system)

    def test_cores_per_processor(self):
        with self.subTest('Value present is used directly'):
            self.assertEqual(
                {'number_of_cores': 4},
                transformers.cores_per_processor('4', snow.AllComputers()),
            )

        with self.subTest('Value missing, falls back to total_cores/processors'):
            self.assertEqual(
                {'number_of_cores': 4},
                transformers.cores_per_processor(
                    None,
                    snow.AllComputers(total_cores='8', processors='2'),
                ),
            )

        with self.subTest('Value missing, fallback also missing, returns empty dict'):
            self.assertEqual(
                {},
                transformers.cores_per_processor(
                    None,
                    snow.AllComputers(total_cores=None, processors=None),
                ),
            )

    def test_azure_cloud_model(self):
        with self.subTest('Generic Azure model only sets the provider'):
            self.assertEqual(
                {'provider': 'microsoft'},
                transformers.azure_cloud_model('Azure', snow.AllComputers(model='Azure')),
            )

        with self.subTest('Known Azure size adds instance details'):
            self.assertEqual(
                {
                    'provider': 'microsoft',
                    'family': 'basic a',
                    'instance_type': 'a1',
                    'number_of_logical_processors': 1,
                    'hyperthreading': False,
                },
                transformers.azure_cloud_model('Basic_A1', snow.AllComputers(model='Basic_A1')),
            )

        with self.subTest('Unknown Azure model only sets the provider'):
            self.assertEqual(
                {'provider': 'microsoft'},
                transformers.azure_cloud_model('Azure Unknown Size', snow.AllComputers(model='Azure Unknown Size')),
            )
