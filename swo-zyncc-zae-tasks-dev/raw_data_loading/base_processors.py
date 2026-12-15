# %%
import csv
import math

from io import StringIO
from itertools import islice, zip_longest

import pandas
import regex as re

from yaml import safe_load
from zae_data_models import relations

from taskrunner.graphdb import db
from taskrunner.task_utils.utils import registered_lru_cache

from raw_data_loading.exceptions import MappingKeyNotFoundError, ProcessingError
from shared import raw_paths


def noop(*args, **kwargs):
    """Do nothing."""


def _nan_to_none(value):
    """Convert pandas float NaN to None; leave other values untouched.

    Needed because pandas 3 keeps `nan` (float) in `StringDtype` columns and
    inside `df.where(notna, None)` results, which pydantic v2 rejects for
    `str | None` fields.
    """
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


@registered_lru_cache
def get_evidence_set_id_and_collection_id(evidence_file):
    """Retrieve _id and collection_id of evidence set which contains the evidence file."""
    path_to_evidence_set = raw_paths.EvidenceFile.to_evidence_set
    evidence_set = db.get_one_related(evidence_file, path_to_evidence_set)
    return evidence_set._id, evidence_set.collection_id


def save_raw_model(raw_model, evidence_file, db_handler=db):
    """Save a raw model to the database.

    Add _evidence_set_id and _collection_id from EvidenceSet which contains evidence_file to raw_model.
    Also save a FoundIn relation to the EvidenceFile object.
    Optionally a db handler can be provided, in case a batch is used.

    """
    raw_model._evidence_set_id, raw_model._collection_id = get_evidence_set_id_and_collection_id(evidence_file)
    db_handler.save(raw_model)
    db_handler.save_relation(raw_model, relations.FoundIn(), evidence_file)


def save_lines_to_model_with_mapping(lines, evidence_file, model, mapping, exclude_empty_values=False):
    """Save parsed lines to a model using a field mapping."""
    with db.create_batch() as batch_db:
        for line in lines:
            save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db, exclude_empty_values)


def save_lines_to_models_with_mappings(lines, evidence_file, mappings, exclude_empty_values=False):
    """Save parsed lines to multiple models, each with a specific field mapping."""
    with db.create_batch() as batch_db:
        for line in lines:
            for model, mapping in mappings:
                save_line_to_model_with_mapping(line, evidence_file, model, mapping, batch_db, exclude_empty_values)


def save_line_to_model_with_mapping(line, evidence_file, model, mapping, db_handler=db, exclude_empty_values=False):
    try:
        if exclude_empty_values:
            kwargs = {value: line[key] for key, value in mapping.items() if line[key] != ''}
        else:
            kwargs = {value: line[key] for key, value in mapping.items()}
    except (KeyError, IndexError) as error:
        raise MappingKeyNotFoundError('Unmatched key in mapping') from error
    raw_model = model(**kwargs)
    save_raw_model(raw_model, evidence_file, db_handler)
    return raw_model


def save_data_to_model_with_mapping(data, evidence_file, model, mapping):
    """Save a pandas.DataFrame to a model using a field mapping."""
    with db.create_batch() as batch_db:
        for instance in data.itertuples(index=False, name=model.__name__):
            kwargs = {value: _nan_to_none(getattr(instance, key.replace(' ', '_'))) for key, value in mapping.items()}
            raw_model = model(**kwargs)
            save_raw_model(raw_model, evidence_file, batch_db)


def read_yaml_like(body, mapping, items_to_ignore=None):
    """Read YAML-like sections.

    Performs some cleanup to the body before parsing:
    Removes tabs, to remove indent or tabs between keys and colons.
    Puts values in quotes to keep empty values (-) and preventing issues with colons (:) in values.

    """
    if items_to_ignore is None:
        items_to_ignore = []

    body_yaml = re.sub(r': *(.+)\n', r': "\1"\n', body.replace('\t', ''))
    parsed_body = safe_load(body_yaml)

    if parsed_body is None:
        return {}

    unmapped = [key for key in parsed_body if key not in mapping and key not in items_to_ignore]
    if len(unmapped) > 0:
        raise MappingKeyNotFoundError(f'Unmatched key(s) in mapping: {unmapped}')

    # Perform mapping, including only the available keys and ensure values are strings
    return {kwarg: str(parsed_body[key]).strip() for key, kwarg in mapping.items() if key in parsed_body}


def read_key_space_value(body, mapping):
    """Read the key value sections.

    The function splits the body lines received
    Removes tab and the unnecessary strings before the "key value" in each line

    """
    kwargs = {}
    body_list = body.splitlines()

    for line in body_list:
        if ' ' in line:
            key, _, value = line.rpartition('\t')[2].partition(' ')
        else:
            key, _, value = line.lstrip('\t').partition('\t')

        if key in mapping:
            kwargs[mapping[key]] = value

    return kwargs


def chunk_string(string, widths, delimiter=''):
    """Cut a string into chunks using the given widths."""
    for width in widths:
        yield string[:width].strip(' ' + delimiter)
        string = string[width:]
    if string.strip():
        yield string.strip()


def read_table(header, column_format, body, column_names=None, delimiter=' ', keep_default_na=True):
    """Convert a fixed format table to a DataFrame.

    By default leading and trailing tabs, spaces, and new lines characters
    are stripped from the values. If delimiter is a value other than a space
    that character is also stripped.

    The delimiter is used to determine the width of each column by splitting
    the format line by that character.

    """
    widths = [len(x) + len(delimiter) for x in column_format.split(delimiter)]

    if column_names:
        header = take(len(widths), column_names)
    else:
        header = [name.replace(' ', '_') for name in chunk_string(header, widths, delimiter)]

    data = pandas.read_fwf(
        StringIO(body),
        widths=widths,
        header=None,
        names=header,
        dtype=str,
        delimiter=f'\t {delimiter}',
        keep_default_na=keep_default_na,
    )
    data.where(pandas.notna, None, inplace=True)
    return data


def process_table_known_width(match, column_widths, column_names=None):
    """Convert a fixed format table to a DataFrame."""
    column_format = ' '.join('-' * (width - 1) for width in column_widths)
    return read_table(match.get('header'), column_format, match.get('body'), column_names)


def process_table(match, column_names=None, delimiter=' '):
    """Convert a fixed format table to a DataFrame."""
    return read_table(match.get('header'), match.get('format'), match.get('body'), column_names, delimiter)


def process_wrapped_table(match, column_names=None):
    """Convert a fixed format table wrapped over multiple lines to a DataFrame."""
    matched_header = match.get('header')
    header_list = matched_header.splitlines()
    body_list = match.get('body').replace(f'\n\n{matched_header}', '').splitlines()

    headers = header_list[::2]
    formats = header_list[1::2]
    lines_per_row = len(headers) + 1

    data = None

    if column_names is None:
        column_names = []
    column_names_iter = iter(column_names)

    for offset, (header, column_format) in enumerate(zip_longest(headers, formats)):
        body = '\n'.join(body_list[offset::lines_per_row])

        if not column_names:
            partial_data = read_table(header, column_format, body)
        else:
            partial_data = read_table(header, column_format, body, column_names_iter)

        data = pandas.concat([data, partial_data], axis=1)

    return data


def process_nested_csv_with_header(match):
    """Extends process_csv_with_header by unraveling columns which are tables.

    If a columns headers contains `#` that column is treated as another CSV with # as delimiters.
    None of the (nested) column names should be duplicates of others in the same table,
    otherwise it can not be guaranteed that the expected one will be returned.

    """
    data = list(process_csv_with_header(match))

    # Check if there are any column names containing `#`
    header = match['header'].split(',')
    nested_names = [name for name in header if '#' in name]

    for nested_name in nested_names:
        if set(nested_name.split('#')).intersection(set(header)):
            raise ProcessingError('Duplicate column names', nested_names, header)

        for row in data:
            row.update(
                next(
                    csv.DictReader(
                        StringIO(row[nested_name]),
                        fieldnames=nested_name.split('#'),
                        delimiter='#',
                    ),
                ),
            )
            del row[nested_name]

    return data


def process_csv_with_header(match, delimiter=','):
    """Parse the match body as csv with a header based on the match header."""
    fieldnames = [fieldname.strip('" ') for fieldname in match['header'].split(delimiter)]
    data = csv.DictReader(
        StringIO(match.get('body')),
        fieldnames=fieldnames,
        delimiter=delimiter,
    )

    return data


def process_csv(match):
    """Parse the match body as csv."""
    data = csv.reader(StringIO(match.get('body')))

    return data


def process_boolean_parameter(match):
    """Process a boolean parameter match, converting 'TRUE' to True and other values to False."""
    return match.get('parameter'), match.get('value') == 'TRUE'


def process_username_exists_or_not(match):
    return match.get('username'), match.get('exists_or_not') == 'exists'


def dummy_processor(*args, **kwargs):
    pass


def take(n, iterable):
    """Return first n items of the iterable as a list."""
    taken = list(islice(iterable, n))
    if len(taken) == n:
        return taken
    else:
        raise ProcessingError('The requested number of items were not available')


def read_csv_pandas(content, delimiter=',', dtype=str):
    """Read a given string as a CSV using pandas."""
    return pandas.read_csv(StringIO(content), delimiter=delimiter, dtype=dtype)
