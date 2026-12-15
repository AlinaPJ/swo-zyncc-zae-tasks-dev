# %%
from taskrunner.test.utils import ZaeTestCase

from tests.test_raw_data_loading.utils import CatalogTestMixin


class CatalogTest(CatalogTestMixin, ZaeTestCase):
    evidence_set_type = 'power_cli'
    evidence_file_type = 'vms_information_txt'
