# %%
import copy

from types import SimpleNamespace
from unittest import mock

from taskrunner.task_utils.impacts import Impact
from taskrunner.test.utils import ZaeTestCase

from transformations import utils
from transformations.exceptions import ValidationError
from transformations.microsoft.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class MicrosoftCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def test_mailbox_storage_scientific(self):
        section = next(section for section in TRANSFORMATIONS if section['model_class'].__name__ == 'MailboxUsage')
        validator = section['validators']['storage_used_byte']
        transformer = section['transformers']['storage_used_byte']

        for value, expected in [('1.00032E+11', 100032000000), ('1,00032e11', 100032000000), (None, None)]:
            with self.subTest(value=value):
                validator(value, None)
                self.assertEqual({'used_storage_bytes': expected}, transformer(value, None))

        for value in ['0', '0E+11', '1.23E+1', '']:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    validator(value, None)

    def test_onedrive_storage_remains_strict(self):
        section = next(
            section for section in TRANSFORMATIONS if section['model_class'].__name__ == 'OnedriveUsageAccount'
        )
        with self.assertRaises(ValidationError):
            section['validators']['storage_used_byte']('1.00032E+11', None)

    def test_mailbox_invalid_storage_does_not_stop_processing(self):
        section = copy.deepcopy(
            next(section for section in TRANSFORMATIONS if section['model_class'].__name__ == 'MailboxUsage'),
        )
        loader = mock.Mock()
        section['loader'] = loader
        fields = {
            'display_name': 'Julian Bashir',
            'has_archive': 'true',
            'last_activity_date': '2024-01-01',
            'recipient_type': 'user',
            'user_principal_name': 'julian.bashir@example.com',
        }
        with mock.patch('transformations.utils.db') as database:
            database.filter_iter.return_value = [
                SimpleNamespace(**fields, storage_used_byte='1.23E+1'),
                SimpleNamespace(**fields, storage_used_byte='1.00032E+11'),
            ]
            results = utils.process_raw_data([section])

        self.assertEqual('validation', results[0]['status'])
        self.assertEqual(Impact.ERROR, results[0]['impact'])
        self.assertEqual(2, results[0]['counts']['total_extracted_objects'])
        self.assertEqual(1, results[0]['counts']['validation_error'])
        self.assertEqual(1, results[0]['counts']['transformed'])
        self.assertIn('storage_used_byte', results[0]['messages'][0])
        self.assertIn('1.23E+1', results[0]['messages'][0])
        loader.assert_called_once()
        self.assertEqual({'used_storage_bytes': 100032000000}, loader.call_args.args[1]['storage_used_byte'])
