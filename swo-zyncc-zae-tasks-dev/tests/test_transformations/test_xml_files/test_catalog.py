# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.xml_files.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class XmlCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
