# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.transactions.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class TransactionsCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
