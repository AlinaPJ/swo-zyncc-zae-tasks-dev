# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.rv_tools.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class RvToolsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
