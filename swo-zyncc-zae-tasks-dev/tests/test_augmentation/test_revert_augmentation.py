from unittest import mock

from zae_data_models.infrastructure import ConsolidatedAbstractMachine
from zae_data_models.tangible import ConsolidatedPhysicalMachine

from taskrunner.test.utils import ZaeTestCase

from augmentation import clear


class RevertAugmentationTest(ZaeTestCase):
    def test_revert_augmentation(self):
        # This test exists purely to prevent people from seeing the logic in revert_augmentation
        # and thinking to themselves "that should be a nested list comprehenstion". It shouldn't.
        with mock.patch.object(clear.db, 'bulk_update') as mock_bulk_update:
            clear.revert_augmentation([ConsolidatedAbstractMachine, ConsolidatedPhysicalMachine])
            self.assertEqual(
                2,
                mock_bulk_update.call_count,
                msg=(
                    'ArangoConnection.bulk_update is being called only once, '
                    'despite having multiple model classes passed to revert_augmentation. '
                    'ArangoConnection.bulk_update should only be passed '
                    'records of one model class at a time. '
                    'If you were trying to optimise revert_augmentation, then you have failed.'
                ),
            )
