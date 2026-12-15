"""Compare Microsoft SDD workbooks without hiding semantic differences.

Microsoft SDD sheets are not uniform:
- Windows Server / Windows Client: dual header at Excel rows 3-4
- SQL Server: description rows, then dual header at Excel rows 6-7
- Pricing (Hide): single header at Excel row 3
- empty sheets: a ``This report contains no data`` placeholder

Column renaming matches regression tests: unnamed placeholder headers become empty
strings. Blank spacer rows between the header and the first data row are dropped so
row positions compare data content rather than report-writer padding.
"""

from pathlib import Path

import pandas

from openpyxl import load_workbook as openpyxl_load_workbook

from taskrunner.task_utils.reporting import rename_unnamed_or_nonstring_columns

EMPTY_SHEET_MARKER = 'This report contains no data'

# Known Microsoft SDD sheet layouts. Values are pandas ``header`` arguments
# (0-indexed Excel rows).
SHEET_HEADERS: dict[str, int | list[int]] = {
    'Windows Server': [2, 3],
    'Windows Client': [2, 3],
    'SQL Server': [5, 6],
    'Pricing (Hide)': 2,
}


def load_workbook(path: Path | str) -> dict[str, pandas.DataFrame]:
    """Load every sheet from a Microsoft SDD workbook with the correct header layout."""
    workbook = openpyxl_load_workbook(path, read_only=True, data_only=False)
    sheets: dict[str, pandas.DataFrame] = {}
    for sheet_name in workbook.sheetnames:
        sheets[sheet_name] = _load_sheet(path, workbook[sheet_name], sheet_name)
    return sheets


def compare_workbooks(actual_path: Path | str, variant_path: Path | str) -> list[str]:
    """Return semantic differences between an actual report and its variant.

    An empty list means the workbooks match. Differences keep sheet order,
    row order, missing or extra columns, and cell values.
    """
    actual_sheets = load_workbook(actual_path)
    variant_sheets = load_workbook(variant_path)
    return compare_sheet_maps(actual_sheets, variant_sheets)


def compare_sheet_maps(
    actual_sheets: dict[str, pandas.DataFrame],
    variant_sheets: dict[str, pandas.DataFrame],
) -> list[str]:
    """Compare already loaded sheet frames."""
    differences: list[str] = []
    actual_names = list(actual_sheets)
    variant_names = list(variant_sheets)

    if actual_names != variant_names:
        missing = [name for name in actual_names if name not in variant_sheets]
        extra = [name for name in variant_names if name not in actual_sheets]
        if missing:
            differences.append(f'missing sheets in variant: {missing}')
        if extra:
            differences.append(f'extra sheets in variant: {extra}')
        if actual_names and variant_names and sorted(actual_names) == sorted(variant_names):
            differences.append(f'sheet order differs: actual={actual_names} variant={variant_names}')

    for sheet_name in actual_names:
        if sheet_name not in variant_sheets:
            continue
        differences.extend(compare_frames(actual_sheets[sheet_name], variant_sheets[sheet_name], sheet_name))
    return differences


def compare_frames(actual: pandas.DataFrame, variant: pandas.DataFrame, sheet_name: str) -> list[str]:
    """Compare one sheet. Row position is significant."""
    differences: list[str] = []
    actual_columns = list(actual.columns)
    variant_columns = list(variant.columns)
    if actual_columns != variant_columns:
        missing = [column for column in actual_columns if column not in variant_columns]
        extra = [column for column in variant_columns if column not in actual_columns]
        if missing:
            differences.append(f'{sheet_name}: missing columns in variant: {missing}')
        if extra:
            differences.append(f'{sheet_name}: extra columns in variant: {extra}')
        if not missing and not extra:
            differences.append(f'{sheet_name}: column order differs')

    if len(actual.index) != len(variant.index):
        differences.append(
            f'{sheet_name}: row count differs: actual={len(actual.index)} variant={len(variant.index)}',
        )

    shared_columns = [column for column in actual_columns if column in variant_columns]
    row_count = min(len(actual.index), len(variant.index))
    for row_index in range(row_count):
        for column in shared_columns:
            actual_value = actual.iloc[row_index][column]
            variant_value = variant.iloc[row_index][column]
            if _values_equal(actual_value, variant_value):
                continue
            differences.append(
                f'{sheet_name}: row {row_index} column {column!r}: actual={actual_value!r} variant={variant_value!r}',
            )
    return differences


def _load_sheet(path: Path | str, worksheet, sheet_name: str) -> pandas.DataFrame:
    if _is_empty_sheet(worksheet):
        return pandas.DataFrame()
    header = SHEET_HEADERS.get(sheet_name, [2, 3])
    frame = pandas.read_excel(
        path,
        sheet_name=sheet_name,
        header=header,
        engine='calamine',
    )
    return _prepare_sheet(frame)


def _is_empty_sheet(worksheet) -> bool:
    max_row = worksheet.max_row or 0
    max_col = worksheet.max_column or 0
    for row_index in range(1, min(max_row, 8) + 1):
        for column_index in range(1, max_col + 1):
            if worksheet.cell(row_index, column_index).value == EMPTY_SHEET_MARKER:
                return True
    return False


def _prepare_sheet(frame: pandas.DataFrame) -> pandas.DataFrame:
    renamed = frame.rename(columns=rename_unnamed_or_nonstring_columns)
    renamed.columns = [_column_key(column) for column in renamed.columns]
    # Drop completely empty rows that the Excel writer inserts as spacers.
    return renamed.dropna(how='all').reset_index(drop=True)


def _column_key(column):
    if isinstance(column, tuple):
        return tuple('' if pandas.isna(part) else str(part) for part in column)
    if pandas.isna(column):
        return ''
    return str(column)


def _values_equal(left, right) -> bool:
    left_missing = pandas.isna(left)
    right_missing = pandas.isna(right)
    if bool(left_missing) and bool(right_missing):
        return True
    if bool(left_missing) or bool(right_missing):
        return False
    return left == right
