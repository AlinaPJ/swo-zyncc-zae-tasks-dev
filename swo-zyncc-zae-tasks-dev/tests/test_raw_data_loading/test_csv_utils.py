# %%
from taskrunner.test.utils import ZaeTestCase

from raw_data_loading import csv_utils, exceptions

from tests.test_raw_data_loading.utils import TestDataMixin


class CSVUtilsTestCase(TestDataMixin, ZaeTestCase):
    def test_get_csv_lines(self):
        with self.subTest('empty file'):
            path = self.get_data_path('empty.txt')
            with self.assertRaises(exceptions.InvalidInputDataError):
                list(csv_utils.get_csv_lines(path))

        with self.subTest('CSV only header'):
            path = self.get_data_path('csv_only_header.csv')
            with self.assertRaises(exceptions.InvalidInputDataError):
                list(csv_utils.get_csv_lines(path))

        for filename in ['csv_valid.csv', 'csv_semicolon.csv']:
            with self.subTest('valid CSV file', filename=filename):
                path = self.get_data_path(filename)
                lines = csv_utils.get_csv_lines(path)
                expected_lines = [
                    {'COL_1': col1, 'COL_2': col2}
                    for col1, col2 in [
                        ('One', 'Two'),
                        ('U\r\no', 'Duo'),  # Multi line rows
                        ('Een', None),  # Empty columns as None
                        (None, '2'),  # Data read as strings
                    ]
                ]
                for expected_line, line in zip(expected_lines, lines, strict=True):
                    self.assertEqual(expected_line, line)

    def test_get_csv_header(self):
        with self.subTest('Unable to get header form empty file'):
            path = self.get_data_path('empty.txt')
            with self.assertRaises(exceptions.InvalidSyntaxError):
                header = csv_utils.get_csv_header(path)

        with self.subTest('Valid header, requires no transformations'):
            path = self.get_data_path('csv_valid.csv')
            header = csv_utils.get_csv_header(path)
            self.assertEqual(['COL_1', 'COL_2'], header)

        with self.subTest('Read header as-is even if values are invalid python identifiers'):
            path = self.get_data_path('csv_header_complex.csv')
            header = csv_utils.get_csv_header(path)
            self.assertEqual(['# COL_1', 'C%-L_2', '.X.X', 'H(ello)', 'm/s'], header)

        with self.subTest('Read header excluding the BOM'):
            path = self.get_data_path('csv_header_bom.csv')
            header = csv_utils.get_csv_header(path)
            self.assertEqual(['MOB'], header)

        with self.subTest('Invalid header'):
            path = self.get_data_path('csv_header_duplicates.csv')
            with self.assertRaises(exceptions.InvalidSyntaxError):
                csv_utils.get_csv_header(path)

        with self.subTest('Remove empty string in header'):
            path = self.get_data_path('csv_empty_string_in_header.csv')
            header = csv_utils.get_csv_header(path)
            self.assertEqual(['COL_1', 'COL_2'], header)

        with self.subTest('Include empty string in header'):
            path = self.get_data_path('csv_empty_string_in_header.csv')
            header = csv_utils.get_csv_header(path, remove_empty=False)
            self.assertEqual(['COL_1', 'COL_2', ''], header)

    def test_get_doublequoted_value(self):
        path = self.get_data_path('csv_doublequoted_values.csv')
        lines = csv_utils.get_csv_lines(path)
        self.assertEqual(
            [
                {
                    'COL_1': 'One',
                    'COL_2': '<Two, "2", Three="3">',
                    'COL_3': 'Column three',
                },
            ],
            list(lines),
        )
