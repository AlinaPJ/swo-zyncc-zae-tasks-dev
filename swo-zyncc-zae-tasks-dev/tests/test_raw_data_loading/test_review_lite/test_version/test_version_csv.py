# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.review_lite.version import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class VersionCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_version_only_valid(self):
        results = self.process_test_file('version_only.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_single_row_valid(self):
        results = self.process_test_file('single_row.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_bad_data_invalid(self):
        results = self.process_test_file('bad_data.txt', 'txt', catalog.SECTIONS)
        self.assert_invalid_results(results)

    def test_empty_invalid(self):
        results = self.process_test_file('empty.txt', 'txt', catalog.SECTIONS)
        self.assert_invalid_results(results)
