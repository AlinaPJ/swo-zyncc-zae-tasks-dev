# %%
from typing import Any

from zae_data_models import Record, files

from raw_data_loading import base_processors
from raw_data_loading.exceptions import DuplicateColumnsInDataError, MandatoryColumnsMissingError


def extract_line_type_lines(content: str, line_type_key: str) -> list[str]:
    """Extract lines by line type key with said line type key removed.

    Does not handle overflowing lines.
    """
    return [line.removeprefix(line_type_key) for line in content.split('\n') if line.startswith(line_type_key)]


def extract_fixed_width_value_lines(
    content: str,
    line_type_key: str,
    starting_line_expected_length: int | None = None,
    overflow_line_expected_length: int | None = None,
) -> list[str]:
    """Extract relevant lines and merge lines with their overflow lines.

    This function should only be used with lines containing fixed-width values.

    Args:
        content: The string containing all lines for the given line type (and possibly other lines).
        line_type_key: The key to identify the line type. The relevant lines start with this key.
        starting_line_expected_length: The expected length of the starting line, excluding the line type key.
            If `None` it's assumed lines were not truncated.
        overflow_line_expected_length: The expected length of the overflow line, excluding the line type key.
            If `None` it's assumed lines were not truncated.

    Returns:
        A list of lines with line_type_key removed but otherwise preserves positions of values.
    """
    # collect all relevant lines and overflow lines
    lines = []
    overflow_lines = {}
    for line in content.split('\n'):
        if line.startswith((f'{line_type_key} ', f'{line_type_key}1')):
            # starting line
            line_content = line.removeprefix(f'{line_type_key} ').removeprefix(f'{line_type_key}1')

            # lines could be truncated if they end with spaces, so pad the string back to its expected length
            # this way the field positions will be correct after merging lines
            lines.append(
                line_content.ljust(starting_line_expected_length) if starting_line_expected_length else line_content,
            )
        elif line.startswith(f'{line_type_key}2'):
            # overflow line
            line_content = line.removeprefix(f'{line_type_key}2')

            # map overflow lines to their starting lines by law client and user name fields (the first 15 chars)
            overflow_lines[line_content[:15]] = (
                line_content[15:].ljust(overflow_line_expected_length)
                if overflow_line_expected_length
                else line_content[15:]
            )

    # concatenate all lines with possible overflow lines
    complete_lines = []
    for line in lines:
        line_key = line[:15]
        if line_key in overflow_lines:
            complete_lines.append(f'{line}{overflow_lines[line_key]}')
        else:
            complete_lines.append(line)

    return complete_lines


def extract_fixed_width_values(lines: list[str], field_mapping: dict[tuple[int, int], str]) -> list[dict[str, str]]:
    """Extract values from lines with fixed width fields according to a mapping.

    Args:
        lines: The lines to extract values from.
        field_mapping: A mapping from tuples of starting index and field length to fields.

    Returns:
        A list of dicts mapping the field name to the found value for that field. If no value
        is found the dict will not contain an entry for the field.
    """
    results = []

    for line in lines:
        field_values = {}
        for (starting_index, length), field in field_mapping.items():
            found_value = line[starting_index : starting_index + length].strip()

            if found_value:
                field_values[field] = found_value

        results.append(field_values)

    return results


def extract_hash_separated_value_lines(content: str, line_type_key: str) -> list[str]:
    """Extract relevant lines and merge lines with their overflow lines.

    This function should only be used with lines containing hash-separated values. Lines are matched
    by the values at index 1.

    Args:
        content: The string containing all lines for the given line type (and possibly other lines).
        line_type_key: The key to identify the line type. The relevant lines start with this key.

    Returns:
        A list of lines with line_type_key removed.
    """
    # collect all relevant lines and overflow lines
    starting_lines = []
    overflow_lines = {}
    for line in content.split('\n'):
        if line.startswith((f'{line_type_key} ', f'{line_type_key}1')):
            # starting line
            line_content = line.removeprefix(f'{line_type_key} ').removeprefix(f'{line_type_key}1')
            starting_lines.append(line_content.split('#'))
        elif line.startswith(f'{line_type_key}2'):
            # overflow line
            line_content = line.removeprefix(f'{line_type_key}2')

            # map overflow lines to their starting lines by the value at index 1
            starting_line_values = line_content.split('#')
            overflow_lines[starting_line_values[1]] = starting_line_values[2:]

    # match all lines with possible overflow lines
    complete_lines = []
    for starting_line_values in starting_lines:
        line_key = starting_line_values[1]
        if line_key in overflow_lines:
            overflow_line_values = overflow_lines[line_key]

            # merge the last value of the starting line with the first value of the overflow line
            starting_line_values[-1] = f'{starting_line_values[-1]}{overflow_line_values[0]}'
            complete_lines.append('#'.join([*starting_line_values, *overflow_line_values[1:]]))
        else:
            complete_lines.append('#'.join(starting_line_values))

    return complete_lines


def extract_hash_separated_values(lines: list[str], field_mapping: dict[int, str]) -> list[dict[str, str]]:
    """Extract values from lines with hash separated fields according to a mapping.

    Args:
        lines: The lines to extract values from.
        field_mapping: A mapping from indexes in ordered list of fields to fields.

    Returns:
        A list of dicts mapping the field name to the found value for that field. If no value
        is found the dict will not contain an entry for the field.
    """
    results = []

    for line in lines:
        field_values = {}
        for index, field in field_mapping.items():
            found_value = line.split('#')[index].strip()

            if found_value:
                field_values[field] = found_value.lower() if found_value == 'Okay' else found_value

        results.append(field_values)

    return results


def extract_single_value_lines(content: str, mapping: dict[str, str]) -> dict[str, str]:
    """Extract all values from lines which contain only a single value and only appear once in the file.

    Assumes each line type only appears once in the content. If it appears multiple times only the last
    match will be kept.

    Args:
        content: The content in which to search for lines containing values.
        mapping: A mapping from line type keys identifying the lines to the field_names the values on
            said lines should map to.

    Returns:
        A dict with field names from the mapping as keys and the corresponding found values as values.
    """
    # assume each line only contains one value and each line type only show up once
    result = {}
    for line in content.split('\n'):
        for line_type_key, field in mapping.items():
            if line.startswith(line_type_key):
                if field in result:
                    raise DuplicateColumnsInDataError(
                        f'Multiple lines found of line type: {line_type_key}',
                    )
                result[field] = line.removeprefix(line_type_key).strip()

    return result


def save_userlist_lines(
    match: dict[str, Any],
    evidence_file: files.EvidenceFile,
    model: type[Record],
    mappings: dict[str, dict[str, Any]],
) -> None:
    # get information from user tech data lines
    user_tech_lines = extract_fixed_width_value_lines(
        match['body'],
        mappings['tech_data']['line_type_key'],
        mappings['tech_data']['starting_line_expected_length'],
        mappings['tech_data']['overflow_line_expected_length'],
    )
    users_tech_values = extract_fixed_width_values(user_tech_lines, mappings['tech_data']['field_mapping'])

    # get information from user tech addr lines
    user_addr_lines = extract_fixed_width_value_lines(
        match['body'],
        mappings['addr_data']['line_type_key'],
        mappings['addr_data']['starting_line_expected_length'],
    )
    users_addr_map = {
        (user_values['generic_id'], user_values['sap_user_id']): user_values
        for user_values in extract_fixed_width_values(user_addr_lines, mappings['addr_data']['field_mapping'])
    }

    # get emails from email lines
    user_email_add_lines = extract_hash_separated_value_lines(match['body'], mappings['email']['line_type_key'])
    users_email_add_map = {
        (user_values['generic_id'], user_values['sap_user_id']): user_values
        for user_values in extract_hash_separated_values(user_email_add_lines, mappings['email']['field_mapping'])
    }

    # combine information from tech data-, addr data-, and email-lines and save models
    for user_values in users_tech_values:
        record = {
            **users_addr_map.get((user_values['generic_id'], user_values['sap_user_id']), {}),
            **users_email_add_map.get((user_values['generic_id'], user_values['sap_user_id']), {}),
            **user_values,
        }
        record.pop('generic_id')

        raw_model = model(**record)
        base_processors.save_raw_model(raw_model, evidence_file)


def get_report_type(measurement_results_line: str) -> str:
    return measurement_results_line.split('#')[2]


def save_measurement_result_lines(
    match: dict[str, Any],
    evidence_file: files.EvidenceFile,
    model: type[Record],
    mappings: dict[str, dict[str, Any]],
) -> None:
    for report_type in ['IS', 'US']:
        result_field_mapping = mappings['res_results']['field_mappings'].get(report_type)
        if not result_field_mapping:
            continue

        results_lines = [
            line
            for line in extract_line_type_lines(match['body'], mappings['res_results']['line_type_key'])
            if get_report_type(line) == report_type
        ]
        results_lines_values = extract_hash_separated_values(results_lines, result_field_mapping)

        # map id on stat line to it's value
        meas_stat_map = {
            line[:4]: extract_hash_separated_values([line[4:].strip()], mappings['meas_stat']['field_mapping'])[0]
            for line in extract_line_type_lines(match['body'], mappings['meas_stat']['line_type_key'])
        }

        for results_line_values in results_lines_values:
            stat_system_generic_id = results_line_values['repident'][:4].lstrip('0')
            unit = results_line_values['repident'][4:].lstrip('0')
            results_line_values.pop('repident')

            meas_stat_values = meas_stat_map.get(stat_system_generic_id, {})

            record_values = {
                'stat_system_generic_id': stat_system_generic_id,
                'unit': unit,
                **meas_stat_values,
                **results_line_values,
            }

            raw_model = model(**record_values)
            base_processors.save_raw_model(raw_model, evidence_file)


def save_client_data_lines(
    match: dict[str, Any],
    evidence_file: files.EvidenceFile,
    model: type[Record],
    mappings: dict[str, dict[str, Any]],
) -> None:
    clients_descript_lines = extract_line_type_lines(match['body'], mappings['clients_descript']['line_type_key'])
    clients_descript_values = extract_hash_separated_values(
        clients_descript_lines,
        mappings['clients_descript']['field_mapping'],
    )

    clients_excluded_values = set(extract_line_type_lines(match['body'], mappings['clients_excluded']['line_type_key']))

    once_per_file_values = extract_single_value_lines(match['body'], mappings['once_per_file']['field_mapping'])

    for client_descript_values in clients_descript_values:
        record_values = {
            'is_excluded_flag': str(
                client_descript_values['client_id'] in clients_excluded_values,
            ),
            **client_descript_values,
            **once_per_file_values,
        }
        raw_model = model(**record_values)
        base_processors.save_raw_model(raw_model, evidence_file)


def save_once_per_file_lines(
    match: dict[str, Any],
    evidence_file: files.EvidenceFile,
    model: type[Record],
    mapping: dict[str, str],
    required_fields: set | None = None,
):
    values = extract_single_value_lines(match['body'], mapping=mapping)

    if required_fields:
        missing_required_fields = required_fields.difference(set(values))
        if missing_required_fields:
            raise MandatoryColumnsMissingError(f'Missing required fields: {missing_required_fields}')

    raw_model = model(**values)
    base_processors.save_raw_model(raw_model, evidence_file)


def save_hash_separated_lines(
    match: dict[str, Any],
    evidence_file: files.EvidenceFile,
    model: type[Record],
    mapping: dict[int, str],
    line_key: str,
):
    lines = extract_line_type_lines(match['body'], line_key)
    value_dicts = extract_hash_separated_values(
        lines,
        mapping,
    )

    for values in value_dicts:
        raw_model = model(**values)
        base_processors.save_raw_model(raw_model, evidence_file)
