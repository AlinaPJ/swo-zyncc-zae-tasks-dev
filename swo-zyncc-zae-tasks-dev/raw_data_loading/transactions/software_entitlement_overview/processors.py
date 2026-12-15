# %%
from pathlib import Path

import openpyxl
import pandas

from taskrunner.graphdb import db

from raw_data_loading import base_processors


def normalize_entitlement_headers(section_data, evidence_file, *, sheet_name, header_rows):
    """Normalize multi-level column headers by replacing pandas forward-fill with actual merged-cell values.

    When pandas reads an Excel file with multi-row headers, it forward-fills empty cells in the
    group-header row from the previous merged cell. This produces incorrect column tuples for columns
    that fall outside a merged cell but happen to follow one (e.g. CSI incorrectly inherits 'SAM tools').

    This function reads the actual merged-cell structure from the file using openpyxl and corrects the
    column MultiIndex so that genuinely empty header cells become '' rather than inheriting a group name.

    Args:
        section_data: DataFrame with forward-filled MultiIndex columns produced by pandas.
        evidence_file: EvidenceFile whose path points to the source Excel file.
        sheet_name: Name of the worksheet to read merged-cell metadata from.
        header_rows: List of 0-indexed row numbers (pandas convention) used as the header.

    Returns:
        DataFrame with corrected MultiIndex columns. Returned unchanged for .xls files (not
        supported by openpyxl).

    """
    file_path = Path(evidence_file.path)

    if file_path.suffix.lower() == '.xls':
        return section_data

    workbook = openpyxl.load_workbook(file_path, data_only=True)
    worksheet = workbook[sheet_name]

    merged_cell_values = {}
    for merged_range in worksheet.merged_cells.ranges:
        top_left_value = worksheet.cell(merged_range.min_row, merged_range.min_col).value or ''
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_cell_values[(row, col)] = top_left_value

    openpyxl_header_rows = [row + 1 for row in header_rows]
    regular_cell_values = {
        (openpyxl_row, col_idx + 1): worksheet.cell(openpyxl_row, col_idx + 1).value or ''
        for openpyxl_row in openpyxl_header_rows
        for col_idx in range(len(section_data.columns))
        if (openpyxl_row, col_idx + 1) not in merged_cell_values
    }

    workbook.close()

    corrected_columns = []
    for col_idx in range(len(section_data.columns)):
        openpyxl_col = col_idx + 1
        tuple_values = tuple(
            merged_cell_values.get(
                (openpyxl_row, openpyxl_col),
                regular_cell_values.get((openpyxl_row, openpyxl_col), ''),
            )
            for openpyxl_row in openpyxl_header_rows
        )
        corrected_columns.append(tuple_values)

    section_data = section_data.copy()
    section_data.columns = pandas.MultiIndex.from_tuples(corrected_columns)
    return section_data


def process_xlsx_data(data, evidence_file, model_class, fill_missing=False):
    """Process data which was parsed from an xlsx file as a DataFrame.

    Keep only the columns we are interested in.
    Remove fully empty rows.
    Ignore empty cells.

    """
    data_to_keep = data.dropna(axis=0, how='all')

    if fill_missing:
        data_to_keep['product_group'] = data_to_keep['product_group'].ffill()
        data_to_keep['category'] = data_to_keep['category'].ffill()

    with db.create_batch() as batch_db:
        for row in data_to_keep.itertuples(index=False):
            row_data = {
                column_name: value.lower().strip()
                for column_name, value in row._asdict().items()
                if not pandas.isna(value)
            }
            provided_data = model_class(**row_data)
            base_processors.save_raw_model(provided_data, evidence_file, batch_db)
