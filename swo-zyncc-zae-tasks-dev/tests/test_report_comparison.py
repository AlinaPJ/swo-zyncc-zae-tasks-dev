# %%
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas

from openpyxl import Workbook

from taskrunner.test.utils import ZaeTestCase

from tests.report_comparison import compare_frames, compare_workbooks


def _write_sheet(path: Path, rows: list[dict[tuple[str, str], str]], sheet_name='Windows Server'):
    """Write a workbook whose header rows match Software Deployment Details."""
    columns = list(rows[0])
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    for column_index, (group, header) in enumerate(columns, start=1):
        worksheet.cell(3, column_index, group)
        worksheet.cell(4, column_index, header)
    for row_index, row in enumerate(rows, start=5):
        for column_index, column in enumerate(columns, start=1):
            worksheet.cell(row_index, column_index, row[column])
    workbook.save(path)


class ReportComparisonTest(ZaeTestCase):
    def test_matching_workbooks_have_no_differences(self):
        rows = [{('Hardware Inventory Details', 'Machine Name'): 'host-a', ('', 'Line Type'): 'Physical Machine'}]
        with TemporaryDirectory() as directory:
            actual = Path(directory) / 'actual.xlsx'
            variant = Path(directory) / 'variant.xlsx'
            _write_sheet(actual, rows)
            _write_sheet(variant, rows)
            self.assertEqual([], compare_workbooks(actual, variant))

    def test_reports_value_row_and_column_differences(self):
        actual_rows = [
            {('Hardware Inventory Details', 'Machine Name'): 'host-a', ('', 'Line Type'): 'Physical Machine'},
            {('Hardware Inventory Details', 'Machine Name'): 'host-b', ('', 'Line Type'): 'Physical Machine'},
        ]
        variant_rows = [
            {('Hardware Inventory Details', 'Machine Name'): 'host-a', ('', 'Line Type'): 'Cluster'},
        ]
        with TemporaryDirectory() as directory:
            actual = Path(directory) / 'actual.xlsx'
            variant = Path(directory) / 'variant.xlsx'
            _write_sheet(actual, actual_rows)
            _write_sheet(variant, variant_rows)
            differences = compare_workbooks(actual, variant)

        self.assertTrue(any('row count differs: actual=2 variant=1' in difference for difference in differences))
        self.assertTrue(any("actual='Physical Machine' variant='Cluster'" in difference for difference in differences))

    def test_frame_comparison_keeps_column_order_and_missing_columns(self):
        actual = pandas.DataFrame([['a', 'b']], columns=pandas.MultiIndex.from_tuples([('G', 'A'), ('G', 'B')]))
        variant = pandas.DataFrame([['x', 'b']], columns=pandas.MultiIndex.from_tuples([('G', 'B'), ('G', 'A')]))
        differences = compare_frames(actual, variant, 'Windows Server')
        self.assertTrue(any('column order differs' in difference for difference in differences))
        self.assertTrue(
            any("column ('G', 'A')" in difference and 'actual=' in difference for difference in differences),
        )
