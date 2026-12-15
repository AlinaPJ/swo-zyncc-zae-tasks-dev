# %%
from taskrunner.test.utils import ZaeTestCase

from licensing import catalog_quantifications, metrics

from tests.test_licensing.utils import CatalogTestMixin


class LicensingMetricsTestCase(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_scenarios(metrics.METRICS)

    def test_catalog_individuals(self):
        self.assert_valid_scenarios(metrics.METRICS_INDIVIDUALS)


class LicensingQuantificationsTestCase(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_quantification_scenarios(catalog_quantifications.QUANTIFICATIONS)

    def test_catalog_individuals(self):
        self.assert_valid_quantification_scenarios(catalog_quantifications.QUANTIFICATIONS_INDIVIDUALS)
