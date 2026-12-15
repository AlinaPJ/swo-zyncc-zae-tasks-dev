# %%
from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import exceptions, xlsx_utils

from tests.test_raw_data_loading.utils import TestDataMixin


class XLSXUtilsTestCase(TestDataMixin, ZaeTestCase):
    def test_get_excel_file(self):
        test_file_path = self.get_data_path('xlsx_empty.xlsx')

        with self.subTest('Test valid excel file using contextmanager'):
            with xlsx_utils.ExcelFileReader(test_file_path):
                pass

        test_file_path = self.get_data_path('xlsx_broken.xlsx')

        with self.subTest('Test invalid excel file using contextmanager'):
            with self.assertRaises(exceptions.InvalidSyntaxError):
                with xlsx_utils.ExcelFileReader(test_file_path):
                    pass
