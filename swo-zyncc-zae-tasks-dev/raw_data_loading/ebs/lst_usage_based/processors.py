# %%
from functools import partial

import regex as re

from zae_data_models.ebs import FndNodes
from zae_data_models.oracle_db import VDatabase, VInstance, VSession

from taskrunner.graphdb import db

from raw_data_loading import base_processors
from raw_data_loading.ebs.lst_usage_based import regexes
from raw_data_loading.exceptions import SubsectionsValidationError, UnknownOutputError


def handle_oracle_query_error(processor, match, evidence_file, *args, **kwargs):
    """Check the match group 'body' against known errors.

    Some errors may need to be handled differently.

    """
    if 'ERROR at line' in match['body']:
        if 'insufficient INHERIT PRIVILEGES privilege' in match['body']:
            raise SubsectionsValidationError(
                'The query encountered an insufficient privilege error. '
                'The customer may need to re-run the query as a more privileged user.',
            )
        else:
            raise SubsectionsValidationError(
                "If this section's output is a new error, please add it to `handle_oracle_query_error`.",
            )
    else:
        processor(match, evidence_file, *args, **kwargs)


def handles_oracle_query_error(processor):  # pragma: no cover
    """Use this as a decorator on processors where the body might contain oracle query errors."""
    return partial(handle_oracle_query_error, processor)


@handles_oracle_query_error
def raise_error_if_unknown_output(match, evidence_file):
    """A dummy processor that is intended to use for sections where the format of the output is unknown.

    When output is received first check if it is a known query error output using the
    `handles_oracle_query_error` decorator. If it is not a known error then check if match['body']
    is not empty, and if it is not, then raise an UnknownOutputError. This should prompt the analyst
    to write/implement a processor for that section.

    """
    if match['body'].strip():
        raise UnknownOutputError('Please implement a processor for this data')


@handles_oracle_query_error
def process_single_value(match, evidence_file, model, field, strip_value=False):
    """Process a section to store the entirety of `match['body']` in a specified field of a model.

    There is an option to strip `match['body']` which defaults to `False`.

    """
    value = match['body']
    if strip_value:
        value = value.strip()
    if value:
        raw_model = model(**{field: value})
        base_processors.save_raw_model(raw_model, evidence_file)


def process_instance_name_and_hostname(match, evidence_file):
    """The section this processes typically contains two copies of the desired data.

    One is from Oracle7 and the other is from Oracle8 and higher.
    For Oracle7 save `instance_name` to `VDatabase` and 'host_name` to `VSession`.
    For Oracle8 save both fields to VInstance.

    It is unlikely, but possible, that if the customer is running on Oracle7 the second query that generates
    the output (for Oracle8 and higher) for this section will fail with a 'table or view does not exist' error.
    If this happens, the Oracle7 query will still provide the required data.

    """
    # If the oracle8 query failed (because oracle7 is installed)
    if 'table or view does not exist' in match['body']:
        oracle7_instance_name, _, oracle7_host_name = match['body'].split('\n')[:3]
        oracle8_both = False
    else:
        oracle7_instance_name, _, oracle7_host_name, _, oracle8_both = match['body'].split('\n')[:5]
    if oracle7_instance_name:
        v_database = VDatabase(name=oracle7_instance_name)
        base_processors.save_raw_model(v_database, evidence_file)
    if oracle7_host_name:
        v_session = VSession(machine=oracle7_host_name, type='BACKGROUND')
        base_processors.save_raw_model(v_session, evidence_file)
    if oracle8_both:
        v_instance = VInstance()
        oracle8_match = re.search(
            regexes.ORACLE8_VINSTANCE_LINE,
            oracle8_both,
        )
        if oracle8_match:
            oracle8_result = oracle8_match.groupdict()
            v_instance.instance_name = oracle8_result['instance_name']
            v_instance.host_name = oracle8_result['host_name']
            if v_instance.instance_name or v_instance.host_name:
                base_processors.save_raw_model(v_instance, evidence_file)
        else:
            raise ValueError(f'Oracle8_both: {oracle8_both} is not an expected value.')


@handles_oracle_query_error
def process_ebs_application_servers(match, evidence_file):
    """Process EBS Application Server Rows.

    Use a regex pattern to extract values (except None or empty string) for each field
    and store them in an `FndNode` for each row.

    """
    lines = re.finditer(regexes.EBS_APPLICATION_SERVER_LINE, match['body'])
    with db.create_batch() as batch_db:
        for line_match in lines:
            row = {key: value for key, value in line_match.groupdict().items() if value}
            if row:  # if any of the fields are populated
                model = FndNodes(**row)
                base_processors.save_raw_model(model, evidence_file, batch_db)


def store_parsed_values_with_known_values(line, evidence_file, model, mapping, known_values=None, db_handler=None):
    """Store known/expected values from a line of comma-separated data.

    Take the `line`, which should be a single line of comma-separated values, and extract
    the values (except `None` or empty string) for each field according to `mapping`.
    `mapping` should be a dictionary where each key is a field name from the model, and the values
    are the index/position of the data in the comma-separated line.
    Default/known values can be provided when we know a value but it is not explicitly provided in the data.
    For example, with the query `SELECT a, b FROM my_table where c == 'bashir'`,
    we know that for each row returned the value of `c` is 'bashir'.
    `known_values` should be a `dict` where each key is a field on the model.

    """
    if not isinstance(known_values, dict):
        known_values = {}
    parsed_values = {field: line.split(',')[index] for field, index in mapping.items() if line.split(',')[index]}
    if {**parsed_values, **known_values}:  # if any of the fields are populated
        raw_model = model(**parsed_values, **known_values)
        if db_handler:
            base_processors.save_raw_model(
                raw_model,
                evidence_file,
                db_handler=db_handler,
            )
        else:
            base_processors.save_raw_model(raw_model, evidence_file)


@handles_oracle_query_error
def process_comma_separated_line(match, evidence_file, model, mapping, known_values=None):
    if match['body']:
        store_parsed_values_with_known_values(
            match['body'],
            evidence_file,
            model,
            mapping,
            known_values=known_values,
        )


@handles_oracle_query_error
def process_comma_separated_lines(match, evidence_file, model, mapping, known_values=None):
    with db.create_batch() as batch_db:
        for line in match['body'].strip('\n').split('\n'):
            if line:
                store_parsed_values_with_known_values(
                    line,
                    evidence_file,
                    model,
                    mapping,
                    known_values=known_values,
                    db_handler=batch_db,
                )


@handles_oracle_query_error
def process_whitespace_separated_lines(match, evidence_file, values_regex, model):
    """Process the output of sections with whitespace-separated lines.

    Currently "Datetrack - Profile Option Value check" and "Datetrack - Legislation
    installation check". Regex matching is used to find the values corresponding
    to model attributes. For "Datetrack - Profile Option Value check", these
    key-value pairs sometimes have a series of spaces between the key and value,
    and sometimes it's just a newline. For this reason, we use a generic whitespace
    pattern between them.

    """
    models = [
        model(**found_values.groupdict())
        for found_values in re.finditer(
            values_regex,
            match['body'],
        )
    ]
    for instantiated_model in models:
        base_processors.save_raw_model(instantiated_model, evidence_file)
