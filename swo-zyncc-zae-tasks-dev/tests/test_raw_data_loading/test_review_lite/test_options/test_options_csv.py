# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.review_lite.options import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class OptionsCsvTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_partitioning_valid(self):
        results = self.process_test_file('PARTITIONING.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'Partitioning')
        # Subsections that are successful
        # self.assert_section_status(results, 'Parameter: Partitioning')
        # self.assert_section_status(results, 'Table: DBA Objects')
        # self.assert_section_status(results, 'Table: Recycle Bin empty')
        self.assert_section_status(results, 'PARTITIONING,PARTITIONED_SEGMENTS')

    def test_bad_data_invalid(self):
        results = self.process_test_file('bad_data.txt', 'txt', catalog.SECTIONS)
        self.assert_invalid_results(results)

    def test_empty_invalid(self):
        results = self.process_test_file('empty.txt', 'txt', catalog.SECTIONS)
        self.assert_invalid_results(results)
