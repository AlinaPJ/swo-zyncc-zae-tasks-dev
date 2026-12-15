# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.oracle_db.catalog import FEATURES_TRANSFORMATIONS, TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class OracleDbCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def test_catalog_features(self):
        self.assert_valid_transformations(FEATURES_TRANSFORMATIONS)
