# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.ebs.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class EbsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
