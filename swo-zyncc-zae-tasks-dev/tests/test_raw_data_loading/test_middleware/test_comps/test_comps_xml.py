# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.middleware.comps import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class CompsXmlTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_catalog_valid(self):
        results = self.process_test_file('valid.xml', 'xml', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_catalog_invalid(self):
        results = self.process_test_file('invalid.xml', 'xml', catalog.SECTIONS, test_path=__file__)
        self.assert_invalid_results(results)
