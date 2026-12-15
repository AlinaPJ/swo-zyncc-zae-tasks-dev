from pathlib import Path


def cols_are_same_or_contiguous(prev_col: str, this_col: str) -> bool:
    this_prefix = this_col[:-1]
    prev_prefix = prev_col[:-1]
    if this_prefix != prev_prefix:
        return False
    return this_col == prev_col or this_col[-1] == chr(int(bytes(prev_col[-1], 'utf-8').hex(), 16) + 1)


def get_contiguous_ranges_to_copy(mapping: dict[str, str], headers_to_skip: list[str]) -> list[tuple[str, str]]:
    cols = [v for k, v in mapping.items() if k not in headers_to_skip]
    contiguous_ranges: list[tuple[str, str]] = []
    if not cols:
        return []
    if len(cols) == 1:
        return [(cols[0], cols[0])]

    range_start = cols.pop(0)
    last_col = range_start

    for col in cols:
        if not cols_are_same_or_contiguous(last_col, col):
            contiguous_ranges.append((range_start, last_col))
            range_start = col
        last_col = col

    # If the last sequence was contiguous
    if (not contiguous_ranges and range_start and last_col) or contiguous_ranges[-1][0] != range_start:
        contiguous_ranges.append((range_start, last_col))

    return contiguous_ranges


def apply_copy_paste_values_to_sheet(sheet_name: 'SheetName', headers_to_skip: list[str], data_start_row: int = 0):
    contiguous_ranges = get_contiguous_ranges_to_copy(COLUMN_MAPPINGS[sheet_name], headers_to_skip)

    sheet = book.sheets[sheet_name]
    sheet.api.Application.CutCopyMode = False

    # When data_start_row is set, use row-bounded ranges to avoid merged header cells
    last_row = sheet.used_range.last_cell.row if data_start_row > 0 else None

    print(f'Pasting {sheet_name} sheet...')
    for start, stop in contiguous_ranges:
        range_str = f'{start}{data_start_row}:{stop}{last_row}' if data_start_row > 0 else f'{start}:{stop}'
        sheet.range(range_str).api.Copy()
        sheet.range(range_str).api.PasteSpecial(-4163)
        sheet.activate()
        sheet.range('A1').select()

    pyperclip.copy('')


if __name__ == '__main__':
    import pyperclip
    import xlwings as xw

    from colorama import Fore, Style
    from mappings import COLUMN_MAPPINGS, SheetName

    ACCOUNT_TYPE = 'Account Type'

    # Sheets with 2-row merged headers need a data_start_row to avoid PasteSpecial size mismatch
    DATA_START_ROWS: dict[SheetName, int] = {
        SheetName.OPTIMIZATION_DETAILS: 4,  # Row 1 is a spacer; rows 2-3 are headers.
    }

    COLUMNS_TO_KEEP_FORMULAS: dict[SheetName, list[str]] = {
        SheetName.OPTIMIZATION_DETAILS: [
            'Duplicate Licensing',
            'Remarks',
            'Account Category',
            'Current Cost',
            'Optimized Cost',
            'Monthly Savings',
        ],
        SheetName.LICENSES: [],
        SheetName.VISIO: [ACCOUNT_TYPE],
        SheetName.PHONE: [ACCOUNT_TYPE],
        SheetName.POWER_BI: [ACCOUNT_TYPE],
        SheetName.COPILOT: [ACCOUNT_TYPE],
        SheetName.PROJECT: [ACCOUNT_TYPE],
        SheetName.O365APPS: [ACCOUNT_TYPE],
        SheetName.EXO: [ACCOUNT_TYPE],
        SheetName.ONEDRIVE: [ACCOUNT_TYPE],
        SheetName.SHAREPOINT: [ACCOUNT_TYPE],
    }

    workbook_path = Path('./5_entra_id_user_report.xlsx')

    # Load the workbook
    print('Loading workbook...')
    book = xw.Book(workbook_path)

    print(f'{Fore.BLUE}PASTING FORMULAS AS VALUES{Style.RESET_ALL}')

    for sheet_name, headers_to_skip in COLUMNS_TO_KEEP_FORMULAS.items():
        apply_copy_paste_values_to_sheet(sheet_name, headers_to_skip, DATA_START_ROWS.get(sheet_name, 0))

    print(f'{Fore.GREEN}Pasting values completed{Style.RESET_ALL}')

    book.sheets[SheetName.OPTIMIZATION_OVERVIEW].activate()

    print('Closing Excel...')
    book.save()
    book.close()
    workbook_path.rename(Path('./5_entra_id_user_report_reduced.xlsx'))
