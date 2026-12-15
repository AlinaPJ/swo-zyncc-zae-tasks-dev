# %%
from taskrunner.test.utils import ZaeTestCase

from identification.catalog import IDENTIFICATIONS

from tests.test_identification.utils import CatalogTestMixin


class IdentificationScenariosTestCase(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_scenarios(IDENTIFICATIONS)
