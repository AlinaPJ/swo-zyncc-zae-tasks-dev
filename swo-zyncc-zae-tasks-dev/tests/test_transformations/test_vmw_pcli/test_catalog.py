# %%
from taskrunner.test.utils import ZaeTestCase

from transformations.vmw_pcli.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class VmwPcliCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)
