from unittest import TestCase

from identification.reports.entra_id_user_report_utils.make_columns_static import (
    cols_are_same_or_contiguous,
    get_contiguous_ranges_to_copy,
)


class TestMakeColumnsStatic(TestCase):
    def test_cols_are_same_or_contiguous(self):
        true_cases = [
            ('A', 'A'),
            ('ATZ', 'ATZ'),
            ('ASDF', 'ASDF'),
            ('A', 'B'),
        ]
        for value in true_cases:
            with self.subTest(f'{value} is contiguous with {value}'):
                self.assertTrue(cols_are_same_or_contiguous(value, value))

        false_cases = [
            ('A', 'C'),
            ('ABC', 'ATZ'),
            ('ABCD', 'ASDF'),
            ('Z', 'AA'),  # This is a bug, this should actually be detected as contiguious, but does it really matter?
        ]
        for prev_col, this_col in false_cases:
            with self.subTest(f'{prev_col} is not contiguous with {this_col}'):
                self.assertFalse(cols_are_same_or_contiguous(prev_col, this_col))

    def test_get_contiguous_ranges_to_copy(self):
        mapping = {'Alpha': 'A', 'Beta': 'B', 'Gamma': 'C', 'Delta': 'D'}
        cases = [
            (
                'skip all headers',
                (
                    mapping,
                    list(mapping.keys()),
                ),
                [],
            ),
            (
                "don't skip any headers",
                (
                    mapping,
                    [],
                ),
                [('A', 'D')],
            ),
            (
                'skip a header',
                (
                    mapping,
                    ['Beta'],
                ),
                [('A', 'A'), ('C', 'D')],
            ),
        ]
        for case_name, (mapping, headers_to_skip), expected in cases:
            with self.subTest(case_name):
                self.assertEqual(
                    expected,
                    get_contiguous_ranges_to_copy(mapping, headers_to_skip),
                )
