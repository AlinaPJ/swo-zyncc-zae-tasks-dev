# %%
from zae_data_models import oracle_db

from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading.oracle_lms.options import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class OptionsCsvTest(ProcessFileTestMixin, ArangoZaeTestCase):
    def test_options_valid(self):
        results = self.process_test_file('options.csv', 'csv', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'OPTIONS')

        # There are 5 lines for DbaFeatureUsageStatistics, some are for the same object, resulting in 3 saved objects
        self.assertEqual(3, len(self.db.all(oracle_db.DbaFeatureUsageStatistics)))

        # One of the DbaFeatureUsageStatistics entries contains data extracted from multiple lines
        self.db.get(
            oracle_db.DbaFeatureUsageStatistics,
            _reference_key={
                'MACHINE_ID': 'bashir',
                'DB_NAME': 'zimmerman',
                'TIMESTAMP': '2020-11-11_11:11:11',
                'INSTANCE_NAME': 'ZIMMERMAN',
            },
            currently_used='FALSE',
            dbid='111111111',
            detected_usages='0',
            feature_info='Deep Space 9',
            last_sample_date='2020-11-11_11:11:11',
            name='Spatial',
            sample_interval='111111',
            total_samples='111',
            version='11.2.0.1.0',
        )

    def test_partitioning_valid(self):
        results = self.process_test_file('unknown_options.csv', 'csv', catalog.SECTIONS, test_path=__file__)
        self.assert_invalid_results(results)
        self.assert_section_status(results, 'OPTIONS', status='mapping_key_not_found')

    def test_bad_data_invalid(self):
        results = self.process_test_file('bad_data.txt', 'csv', catalog.SECTIONS)
        self.assert_invalid_results(results)

    def test_empty_invalid(self):
        results = self.process_test_file('empty.txt', 'csv', catalog.SECTIONS)
        self.assert_invalid_results(results)
