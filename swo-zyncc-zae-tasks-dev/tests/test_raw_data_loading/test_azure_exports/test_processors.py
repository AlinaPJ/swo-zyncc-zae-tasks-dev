# %%
from unittest.mock import MagicMock, patch

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.azure_exports import processors


class ProcessorsTest(ZaeTestCase):
    @patch('raw_data_loading.azure_exports.processors.db')
    @patch('raw_data_loading.azure_exports.processors.base_processors')
    def test_process_csv_data_creates_models(self, mock_base_processors, mock_db):
        from zae_data_models import azure_exports

        mock_batch = MagicMock()
        mock_db.create_batch.return_value.__enter__ = MagicMock(return_value=mock_batch)
        mock_db.create_batch.return_value.__exit__ = MagicMock(return_value=False)

        model_mappings = [
            (azure_exports.Subscription, ['subscription_name', 'subscription_id']),
            (azure_exports.Resource, ['name', 'type']),
        ]

        csv_data = [
            {
                'subscription_name': 'test-sub',
                'subscription_id': 'abc-123',
                'name': 'test-vm',
                'type': 'microsoft.sql/servers',
            },
        ]

        evidence_file = MagicMock()
        processors.process_csv_data(csv_data, evidence_file, model_mappings)

        # Should call save_raw_model for each model class per row
        self.assertEqual(mock_base_processors.save_raw_model.call_count, 2)

    @patch('raw_data_loading.azure_exports.processors.db')
    @patch('raw_data_loading.azure_exports.processors.base_processors')
    def test_process_csv_data_skips_empty_models(self, mock_base_processors, mock_db):
        from zae_data_models import azure_exports

        mock_batch = MagicMock()
        mock_db.create_batch.return_value.__enter__ = MagicMock(return_value=mock_batch)
        mock_db.create_batch.return_value.__exit__ = MagicMock(return_value=False)

        model_mappings = [
            (azure_exports.Subscription, ['subscription_name', 'subscription_id']),
            (azure_exports.Resource, ['name', 'type']),
        ]

        # Row with no values for Resource fields
        csv_data = [
            {
                'subscription_name': 'test-sub',
                'subscription_id': 'abc-123',
            },
        ]

        evidence_file = MagicMock()
        processors.process_csv_data(csv_data, evidence_file, model_mappings)

        # Only Subscription should be saved
        self.assertEqual(mock_base_processors.save_raw_model.call_count, 1)
