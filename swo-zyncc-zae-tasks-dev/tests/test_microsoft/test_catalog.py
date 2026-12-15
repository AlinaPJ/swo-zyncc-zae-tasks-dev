# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.microsoft.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class MicrosoftCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
