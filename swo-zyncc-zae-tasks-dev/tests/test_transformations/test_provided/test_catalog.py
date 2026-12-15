# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.provided.catalog import TRANSFORMATIONS
from transformations.provided.hardware_infrastructure.catalog import HARDWARE_TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class ProvidedCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        with self.subTest('Test provided tdv transformations.'):
            self.assert_valid_transformations(TRANSFORMATIONS)

        with self.subTest('Test provided hardware_infrastructure transformations.'):
            self.assert_valid_transformations(HARDWARE_TRANSFORMATIONS, description=True)
