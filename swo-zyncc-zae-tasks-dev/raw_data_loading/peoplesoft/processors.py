# %%
from csv import DictReader
from io import StringIO

import regex as re

from raw_data_loading import base_processors, exceptions
from raw_data_loading.peoplesoft import regexes


# %%
def process_csv(match, evidence_file, fieldnames, mappings):
    actual_col_num = len(re.findall(regexes.QUOTE_CHAR, match['body'].splitlines()[0])) // 2
    if actual_col_num != len(fieldnames):
        raise exceptions.ColumnNumberMismatchError(
            f'Evidence file contains {actual_col_num} columns, expected {len(fieldnames)}.',
        )

    body = match['body'].rstrip()
    if body.endswith(' rows selected.'):
        body, _, _ = body.rpartition('\n')

    lines = DictReader(
        StringIO(re.sub(regexes.QUOTE_CHAR, '┼', body)),
        fieldnames=fieldnames,
        delimiter=',',
        quotechar='┼',
    )

    base_processors.save_lines_to_models_with_mappings(lines, evidence_file, mappings)
