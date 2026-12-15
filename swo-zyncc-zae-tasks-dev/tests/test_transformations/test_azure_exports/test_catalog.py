# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.azure_exports.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class AzureExportsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
