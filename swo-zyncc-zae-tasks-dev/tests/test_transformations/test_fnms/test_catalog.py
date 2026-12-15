# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.fnms.catalog import OSW_TRANSFORMATIONS, TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class FnmsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def test_catalog_osw(self):
        self.assert_valid_transformations(OSW_TRANSFORMATIONS)
