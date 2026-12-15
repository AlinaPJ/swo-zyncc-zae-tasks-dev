# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.middleware.domain_registry import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class DomainRegistryXmlTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_single_domain_valid(self):
        results = self.process_test_file('single_domain.xml', 'xml', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)
        self.assert_section_status(results, 'Domain')

    def test_no_children_valid(self):
        results = self.process_test_file('no_children.xml', 'xml', catalog.SECTIONS, test_path=__file__)
        self.assert_invalid_results(results)

    def test_bad_data_invalid(self):
        results = self.process_test_file('bad_data.txt', 'xml', catalog.SECTIONS)
        self.assert_invalid_results(results)

    def test_empty_invalid(self):
        results = self.process_test_file('empty.txt', 'xml', catalog.SECTIONS)
        self.assert_invalid_results(results)
