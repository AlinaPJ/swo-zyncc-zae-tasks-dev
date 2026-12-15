# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.sccm.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class SccmCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
