# %%
from taskrunner.test.factories import (
    fnms_factories,
    oracle_db_factories,
    sccm_factories,
    snow_factories,
    unix_factories,
    weblogic_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase

from identification.reports import ignored_raw_data_models


class TestIgnoredRawDataModels(ArangoZaeTestCase):
    def test_get_ignored_raw_data_models(self):
        oracle_db_factories.DbaFeatureUsageStatisticsFactory()
        inventory_device = fnms_factories.InventoryDeviceFactory()

        with self.subTest(
            'Raw data models that are not ignored should not be grouped and expected grouping dict keys are returned',
        ):
            self.assertEqual(
                {'FNMS': [], 'SCCM': [], 'Snow': [], 'Oracle DB': [], 'CPU Queries': [], 'Other': []},
                ignored_raw_data_models.get_ignored_raw_data_models(),
            )

        self.db.update(inventory_device._id, {'_ignored': True})

        with self.subTest('Unignored model set to ignored is grouped properly'):
            self.assertEqual(
                {'FNMS': [inventory_device], 'SCCM': [], 'Snow': [], 'Oracle DB': [], 'CPU Queries': [], 'Other': []},
                ignored_raw_data_models.get_ignored_raw_data_models(),
            )

        startup_properties = weblogic_factories.StartupPropertiesFactory(_ignored=True)

        with self.subTest('Ignored model that does not belong to IGNORED_MODELS_CATALOG is grouped in Other'):
            self.assertEqual(
                {
                    'FNMS': [inventory_device],
                    'SCCM': [],
                    'Snow': [],
                    'Oracle DB': [],
                    'CPU Queries': [],
                    'Other': [startup_properties],
                },
                ignored_raw_data_models.get_ignored_raw_data_models(),
            )

        vgs_computer_system = sccm_factories.VGsComputerSystemFactory(_ignored=True)
        all_computers = snow_factories.AllComputersFactory(_ignored=True)
        dba_feature_usage_statistics = oracle_db_factories.DbaFeatureUsageStatisticsFactory(_ignored=True)
        unix_date = unix_factories.DateFactory(_ignored=True)

        with self.subTest('Raw data models that are ignored should be grouped correctly'):
            self.assertEqual(
                {
                    'FNMS': [inventory_device],
                    'SCCM': [vgs_computer_system],
                    'Snow': [all_computers],
                    'Oracle DB': [dba_feature_usage_statistics],
                    'CPU Queries': [unix_date],
                    'Other': [startup_properties],
                },
                ignored_raw_data_models.get_ignored_raw_data_models(),
            )
