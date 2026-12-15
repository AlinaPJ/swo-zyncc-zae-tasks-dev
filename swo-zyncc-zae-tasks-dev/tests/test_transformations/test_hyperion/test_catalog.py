# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.hyperion.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class HyperionCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
