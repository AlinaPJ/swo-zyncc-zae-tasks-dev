# %%
import csv

from collections import Counter
from pathlib import Path

from taskrunner.task_utils.csv_utils import determine_dialect

from raw_data_loading import utils
from raw_data_loading.exceptions import InvalidInputDataError, InvalidSyntaxError


def get_csv_header(path, rows_to_skip=0, remove_empty=True):
    """Read the header from the CSV file.

    Args:
        path (str | Path): Path to the CSV file.
        rows_to_skip (int, optional): Number of rows to skip before reading the header. Default is 0.
        remove_empty (bool, optional): Remove empty column names from the result. Default is True.

    Returns:
        list: Column names extracted from the file.

    Raises:
        InvalidSyntaxError: When no header can be found or duplicate column names are found.

    """
    path = Path(path)

    encoding = utils.determine_encoding(path)

    with path.open(newline='', encoding=encoding) as csv_file:
        dialect = determine_dialect(csv_file)
        for _ in range(rows_to_skip):
            next(csv_file)
        column_names = csv.DictReader(csv_file, dialect=dialect).fieldnames
    if column_names is None:
        raise InvalidSyntaxError('Did not find a header in the csv file')

    if remove_empty:
        # Remove empty strings from fieldnames
        column_names = [column_name for column_name in column_names if column_name]

    if len(column_names) != len(set(column_names)):
        duplicates = [column_name for column_name, count in Counter(column_names).items() if count > 1]
        raise InvalidSyntaxError(f'Support for files with duplicate column names is not implemented: {duplicates}')

    return column_names


def get_csv_lines(path, rows_to_skip=0):
    """Get an iterable which yields row data from the CSV file.

    Automatically tries to determine file encoding and CSV dialect.
    Empty values are interpreted as None.

    Args:
        path (str | Path): Path to the CSV file.
        rows_to_skip (int, optional): Number of rows to skip before the header row. Default is 0.

    Yields:
        dict: Yields a dict per row where keys are column names paired with values for current row.

    Raises:
        InvalidInputDataError: When file has no data rows.

    """
    path = Path(path)

    encoding = utils.determine_encoding(path)

    with path.open(newline='', encoding=encoding) as csv_file:
        dialect = determine_dialect(csv_file)

        # Check if file has a header and at least one data row
        try:
            for _ in range(rows_to_skip + 2):
                next(csv_file)
        except StopIteration:
            raise InvalidInputDataError('No data found for this file.')
        csv_file.seek(0)

        for _ in range(rows_to_skip):
            next(csv_file)

        reader = csv.DictReader(csv_file, dialect=dialect)
        for row in reader:
            yield {key: None if value == '' else value for key, value in row.items()}
