# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.middleware.db_list_csv import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class DbListCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_catalog_valid_unix(self):
        results = self.process_test_file('valid_unix.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_catalog_valid_windows(self):
        results = self.process_test_file('valid_windows.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_catalog_invalid(self):
        results = self.process_test_file('invalid.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_invalid_results(results)
