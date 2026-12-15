# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.hp_ud.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class HpUdCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
