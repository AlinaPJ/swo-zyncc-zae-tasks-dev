# %%
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading.hyperion.provisioning_report import catalog

from tests.test_raw_data_loading.utils import ProcessFileTestMixin


class ProvisioningReportTxtTest(ProcessFileTestMixin, SimpleArangoZaeTestCase):
    def test_catalog_valid(self):
        results = self.process_test_file('valid.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_valid_results(results)

    def test_catalog_invalid(self):
        results = self.process_test_file('invalid.csv', 'txt', catalog.SECTIONS, test_path=__file__)
        self.assert_invalid_results(results)
