# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.windows.catalog import PROCESSES_TRANSFORMATIONS, TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class WindowsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def test_catalog_processes(self):
        self.assert_valid_transformations(PROCESSES_TRANSFORMATIONS)
