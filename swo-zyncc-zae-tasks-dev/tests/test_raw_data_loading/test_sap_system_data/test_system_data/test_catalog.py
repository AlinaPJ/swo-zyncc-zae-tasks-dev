# %%
from taskrunner.test.utils import ZaeTestCase

from tests.test_raw_data_loading.utils import CatalogTestMixin


class CatalogTest(CatalogTestMixin, ZaeTestCase):
    evidence_set_type = 'sap_system_data'
    evidence_file_type = 'system_data'
