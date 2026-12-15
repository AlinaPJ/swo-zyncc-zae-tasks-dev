# %%
import tempfile

from pathlib import Path
from unittest.mock import MagicMock

import openpyxl
import pandas

from taskrunner.test.utils import ZaeTestCase

from raw_data_loading.transactions.software_entitlement_overview.processors import normalize_entitlement_headers

from tests.test_raw_data_loading.utils import CatalogTestMixin


def _make_test_workbook(merged_ranges, header_rows_data, path):
    """Write a minimal xlsx workbook to *path* with given merged ranges and header row values.

    Args:
        merged_ranges: list of range strings to merge, e.g. ['A1:C1'].
        header_rows_data: list of lists; each inner list is the values for one row (row 1, 2, ...).
        path: Path where the workbook will be saved.
    """
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = 'Sheet1'

    for row_idx, row_values in enumerate(header_rows_data, start=1):
        for col_idx, value in enumerate(row_values, start=1):
            worksheet.cell(row=row_idx, column=col_idx, value=value)

    for merged_range in merged_ranges:
        worksheet.merge_cells(merged_range)

    workbook.save(path)
    workbook.close()


def _make_evidence_file(path):
    evidence_file = MagicMock()
    evidence_file.path = str(path)
    return evidence_file


class NormalizeEntitlementHeadersTestCase(ZaeTestCase):
    """Unit tests for normalize_entitlement_headers."""

    def _run(self, merged_ranges, header_rows_data, header_rows):
        """Helper: build a temp xlsx, build a DataFrame with pandas forward-fill, run normalization."""
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
            tmp_path = Path(tmp.name)

        excel_file = None
        try:
            _make_test_workbook(merged_ranges, header_rows_data, tmp_path)
            excel_file = pandas.ExcelFile(tmp_path, engine='calamine')
            section_data = excel_file.parse(
                sheet_name='Sheet1',
                header=header_rows,
                na_values=['', 'NULL'],
                keep_default_na=False,
                na_filter=True,
                dtype=str,
            )
            evidence_file = _make_evidence_file(tmp_path)
            return normalize_entitlement_headers(
                section_data,
                evidence_file,
                sheet_name='Sheet1',
                header_rows=header_rows,
            )
        finally:
            if excel_file is not None:
                excel_file.close()
            tmp_path.unlink(missing_ok=True)

    def test_merged_group_cell_spans_three_columns(self):
        """Columns inside a merged group cell all receive the group value."""
        # Row 0 (header row 0): 'Group' merged over columns A-C, then empty D
        # Row 1 (header row 1): 'Col1', 'Col2', 'Col3', 'Col4'
        header_rows_data = [
            ['Group', None, None, None],
            ['Col1', 'Col2', 'Col3', 'Col4'],
        ]
        result = self._run(
            merged_ranges=['A1:C1'],
            header_rows_data=header_rows_data,
            header_rows=[0, 1],
        )
        columns = list(result.columns)
        self.assertEqual(('Group', 'Col1'), columns[0])
        self.assertEqual(('Group', 'Col2'), columns[1])
        self.assertEqual(('Group', 'Col3'), columns[2])

    def test_genuinely_empty_cell_after_merge_gets_empty_string(self):
        """A column whose group-header cell is genuinely empty (not part of a merge) gets ''."""
        # Row 0: 'Group' merged over A-C; D is empty (not merged)
        # Row 1: 'Col1', 'Col2', 'Col3', 'Col4'
        header_rows_data = [
            ['Group', None, None, None],
            ['Col1', 'Col2', 'Col3', 'Col4'],
        ]
        result = self._run(
            merged_ranges=['A1:C1'],
            header_rows_data=header_rows_data,
            header_rows=[0, 1],
        )
        columns = list(result.columns)
        self.assertEqual(('', 'Col4'), columns[3])

    def test_xls_file_returned_unchanged(self):
        """For .xls files the function returns section_data unchanged (openpyxl guard)."""
        evidence_file = MagicMock()
        evidence_file.path = '/some/file.xls'
        section_data = pandas.DataFrame({'a': [1]})
        result = normalize_entitlement_headers(
            section_data,
            evidence_file,
            sheet_name='Sheet1',
            header_rows=[0, 1],
        )
        self.assertIs(section_data, result)


class SoftwareEntitlementOverviewCatalogTestCase(CatalogTestMixin, ZaeTestCase):
    evidence_set_type = 'transactions'
    evidence_file_type = 'software_entitlement_overview'
