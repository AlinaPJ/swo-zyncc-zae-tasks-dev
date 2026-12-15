# %%
import ipaddress

from contextlib import suppress
from copy import deepcopy
from datetime import UTC, datetime
from itertools import combinations
from uuid import UUID

import regex as re

from zae_data_models.infrastructure import SoftwareComponentType

from transformations import base_validators, lookup_tables
from transformations.exceptions import TransformerError, ValidationError
from transformations.utils import (
    ANY_VALUE,
    append_domain_name,
    find_valid_ip_reconstructions,
    get_from_same_evidence_set,
    select_usable_ip_address,
    split_host_name,
    strip_trailing_hyphens_from_name,
    zero,
)


def noop(value, raw_data_model, field_name):
    """Do not transform the value."""
    return {field_name: value}


def make_integer(value, raw_data_model, field_name, allow_none=False, allow_scientific=False):
    """Transform the value to integer, optionally accepting integral scientific notation."""
    if allow_none and value in [None, '']:
        return noop(None, raw_data_model, field_name)

    if allow_scientific and isinstance(value, str) and 'e' in value.lower():
        try:
            return {field_name: base_validators.parse_scientific_integer(value)}
        except ValidationError as error:
            raise TransformerError(str(error))

    return {field_name: int(value)}


def make_float(value, raw_data_model, field_name, allow_none=False):
    """Transform the value to float."""
    if allow_none and value is None:
        return noop(value, raw_data_model, field_name)

    return {field_name: float(value.replace(',', '.'))}


def make_lowercase(value, raw_data_model, field_name, allow_none=False):
    """Transform the value to lower case."""
    if allow_none and value is None:
        return noop(value, raw_data_model, field_name)

    return {field_name: value.lower()}


def process_host_name(
    value,
    raw_data_model,
    allow_none=False,
    strip_trailing_hyphen=False,
    domain_field=None,
    blank_as_none=False,
    numeric_suffix_as_name=False,
):
    """Check if the value is an IP address or machine and domain name.

    First convert the value to lower case.
    If the value is an IP address pass it through.
    Otherwise split the domain name from the machine name.
    With strip_trailing_hyphen, trailing hyphens are removed from the machine name and the whole value.
    With domain_field, the domain in that field of the record is appended to a bare machine name
    when that combination is a valid host name.
    With blank_as_none, surrounding whitespace is removed and a whitespace-only value counts as None.
    With numeric_suffix_as_name, a numeric dotted suffix (e.g. 'UBUNTU22.04') is kept in the machine name.

    """
    if blank_as_none and value is not None:
        value = value.strip() or None

    if allow_none and value is None:
        return {}

    if domain_field:
        value_with_domain = append_domain_name(value, raw_data_model, domain_field)
        if value_with_domain != value:
            with suppress(ValidationError):
                base_validators.host_name(
                    value_with_domain,
                    raw_data_model,
                    strip_trailing_hyphen=strip_trailing_hyphen,
                )
                value = value_with_domain

    if strip_trailing_hyphen:
        value = strip_trailing_hyphens_from_name(value)

    if re.match(r'\d+-\d+-\d+-\d+', value):
        value = value.replace('-', '.')

    value = value.lower()

    try:
        # Try parsing as IP address
        ipaddress.ip_address(value)
    except ValueError:
        name, domain_name = split_host_name(value, numeric_suffix_as_name=numeric_suffix_as_name)
        if domain_name:
            return {'name': name, 'domain_name': domain_name}
        else:
            return {'name': name}

    return {'ip_address': value}


def process_usable_ip_address(value, raw_data_model, field_name='ip_address'):
    """Transform a value with one or more IP addresses into the usable one, or nothing when there is none."""
    address = select_usable_ip_address(value)

    return {field_name: str(address)} if address else {}


def reconstruct_ip_address(value, raw_data_model, field_name, allow_none=False):
    """Attempt to reconstruct an IP address from a dot-stripped string.

    Soft-style transformer: returns an empty dict on failure rather than raising.

    Returns {field_name: ip} if exactly one valid reconstruction exists.
    Returns {} if no reconstruction is possible or if the result is ambiguous (multiple parses).

    """
    if allow_none and value is None:
        return noop(None, raw_data_model, field_name)

    try:
        reconstructions = find_valid_ip_reconstructions(str(value))
        if len(reconstructions) == 1:
            return {field_name: reconstructions[0]}
    except Exception:
        return {}
    else:
        return {}


def uuid(value, raw_data_model, field_name, allow_none=False):
    if allow_none and value is None:
        return noop(value, raw_data_model, field_name)

    return {field_name: UUID(value).hex}


def clean_lookup_value(value):
    if isinstance(value, dict):
        value = deepcopy(value)
        value.pop('_references', None)
    return value


def lookup(value, raw_data_model, table, allow_none=False, os_relative_reliability=True):
    if allow_none and value is None:
        return {}

    value = table[base_validators.make_lookup_key(value)]

    if (
        isinstance(value, dict)
        and value.get('type') == SoftwareComponentType.OPERATING_SYSTEM
        and os_relative_reliability
    ):
        value = add_os_version_relative_reliability(value, raw_data_model)

    return clean_lookup_value(value)


def lookup_regex(value, raw_data_model, table):
    """Look for the first regex key in the table that finds a match in the value.

    Uses hints to quickly skip checking regexes that are guaranteed not to match.

    """
    processed_value = base_validators.make_lookup_key(value)
    for hint, regexes in table.items():
        if hint in processed_value:
            for regex, data in regexes.items():
                if regex.search(processed_value):
                    return clean_lookup_value(data)
    raise KeyError(value)


def lookup_or_partial(value, raw_data_model, table, partial_table):
    """First try to lookup the value in a regular lookup table, and fallback to a regex table."""
    try:
        return lookup(value, raw_data_model, table)
    except KeyError:
        return lookup_regex(value, raw_data_model, partial_table)


def lookup_or_empty(value, raw_data_model, table, os_relative_reliability=True):
    if value is None:
        return {}

    try:
        return lookup(value, raw_data_model, table=table, os_relative_reliability=os_relative_reliability)
    except KeyError:
        return {}


def lookup_tuple_or_empty(value, raw_data_model, table, fields):
    key = base_validators.make_tuple_lookup_key(raw_data_model, fields)

    if None in key:
        return {}

    try:
        return perform_tuple_lookup(key, table)
    except KeyError:
        return {}


def lookup_tuple(value, raw_data_model, table, fields):
    """Checks if the values of the `fields` fields of the `raw_data_model` exist as key in the lookup table.

    It will also try to find the value for keys in the lookup table having the ANY_VALUE wildcard.

    Returns:
        dict: The value from the lookup table

    Raises:
        KeyError: if the key was not found, even with wildcard replacements.

    """
    key = base_validators.make_tuple_lookup_key(raw_data_model, fields)

    return perform_tuple_lookup(key, table)


def lookup_tuple_xpaths(value, raw_data_model, table, fields):
    """Perform tuple lookup using the values extracted from raw data using XPaths.

    Retrieve the values of the XPaths defined in fields from the value element and use them as a tuple
    for the lookup table. It will also try to find the value for keys in the lookup table having the
    ANY_VALUE wildcard.

    Returns:
        dict: The value from the lookup table

    Raises:
        KeyError: if the key was not found, even with wildcard replacements.

    """
    key = base_validators.make_tuple_lookup_key_from_xml(value, fields)

    return perform_tuple_lookup(key, table)


def perform_tuple_lookup(key, table):
    """Perform a lookup using a namedtuple.

    Try all combinations of the key with fields replaced by the ANY_VALUE wildcard, starting with the
    empty set of fields to replace, which means just use the original raw data model values from the keys.

    """
    for number_of_wildcards in range(len(key._fields)):
        for wildcard_fields in combinations(key._fields, number_of_wildcards):
            key_to_check = key._replace(**{field: ANY_VALUE for field in wildcard_fields})
            if key_to_check in table:
                return clean_lookup_value(table[key_to_check])

    raise KeyError(key)


def lookup_datetime_range_table(value, raw_data_model, table, field_name):
    """Find where a given datetime, relative to now, fits in a range in a lookup table.

    Given a table where the keys are the boundaries of datetime ranges, expressed in number of days,
    find the range which contains `value`.

    Actually it will look for the first upper boundary.

    """
    if not value or value == 'NULL':
        delta = -1
    else:
        # Convert `value`, which should be a datetime string, to datetime object,
        # and check number of days since that date.
        delta = (datetime.now(UTC) - base_validators.parse_datetime(value)).days

    multiple_formats = []
    for supported_format in lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS:
        with suppress(ValueError):
            multiple_formats.append(datetime.strptime(f'{value}+00:00', supported_format))

    for upper_boundary, result in table.items():
        if delta < upper_boundary:
            if len(multiple_formats) > 1:
                result -= 15
                result = max(result, 1)
            return {field_name: result}

    raise TransformerError(f"Value '{value}' not in any range of the lookup table")


def make_boolean(value, raw_data_model, field_name, allow_none=False):
    if allow_none and value is None:
        return noop(value, raw_data_model, field_name)

    booleans = {
        'true': True,
        'false': False,
        '0': False,
        '1': True,
        'yes': True,
        'no': False,
    }
    return {field_name: booleans[value.lower()]}


def count_records_in_same_evidence_set(value, raw_data_model, field_name, **filters):
    objects = get_from_same_evidence_set(raw_data_model, raw_data_model.__class__, **filters)

    return {field_name: len(objects)}


def count_distinct_values_in_same_evidence_set(value, raw_data_model, field_name, fields):
    objects = get_from_same_evidence_set(raw_data_model, raw_data_model.__class__)

    return {field_name: len({tuple(getattr(obj, field) for field in fields) for obj in objects})}


def processor_speed(value, raw_data_model, field_name='speed', allow_none=False):
    """Extract processor speed from the string and round it."""
    if allow_none and value is None:
        return {}

    return {field_name: round(float(value.partition(' ')[0]))}


def adjust_reliability_dict(original, adjustments, default_reliability=0):
    """Apply adjustments to reliability per field dictionary.

    Args:
        original: the reliability per field dictionary to be adjusted.
        adjustments: dictionary of fields with adjustments to original reliabilities.
        default_reliability: reliability to use as base if a field does not appear in original.

    Returns:
        New copy of reliability per field dictionary adjusted according to the adjustments.

    """
    if not adjustments:
        return original
    original_copy = deepcopy(original)
    for field_name, relative_reliability in adjustments.items():
        if field_name in original_copy:
            original_copy[field_name] += relative_reliability
        else:
            original_copy[field_name] = default_reliability + relative_reliability
    return original_copy


def add_os_version_relative_reliability(value, raw_data_model):
    if 'version' not in value:
        return value

    value_copy = deepcopy(value)
    relative_reliability = {}

    version = value.get('version')
    publisher = value.get('publisher')
    os_table = lookup_tables.versioning_systems_reliability.OPERATING_SYSTEMS

    if publisher in os_table:
        relative_reliability['version'] = os_table[publisher].get('increase', zero)(version) - os_table[publisher].get(
            'decrease',
            zero,
        )(version)
        if not value_copy.get('_relative_reliability_per_field'):
            value_copy['_reliability_per_field'] = {}
        value_copy['_reliability_per_field'] = adjust_reliability_dict(
            value_copy['_reliability_per_field'],
            relative_reliability,
            default_reliability=raw_data_model.__reliability__,
        )

    return value_copy


def version_number_reliability(value, raw_data_model, relative_reliability_function):
    reliability = raw_data_model.__reliability__ + relative_reliability_function(value)
    return {
        'version': value,
        '_reliability_per_field': {'version': reliability},
    }


def make_tag(value, raw_data_model, key, provided=False, allow_none=False):
    """Do not transform the value, but determine key-value relationship."""
    if value is None:
        if allow_none:
            return {}
        raise TransformerError('Value is None, which is not allowed')

    return {
        'key': key,
        'value': value,
        'provided': provided,
    }


def lookup_machine_model_and_vendor(
    value,
    raw_data_model,
    vendor_attribute,
    table_type=None,
    allow_none=False,
    generic=False,
):
    if allow_none and None in [value, getattr(raw_data_model, vendor_attribute)]:
        return {}

    processed_model = base_validators.make_lookup_key(value)
    processed_vendor = base_validators.make_lookup_key(getattr(raw_data_model, vendor_attribute))

    if table_type == 'physical' and not generic:
        return {
            **lookup(processed_model, raw_data_model, table=lookup_tables.machine_models.PHYSICAL_MODELS),
            **lookup(processed_vendor, raw_data_model, table=lookup_tables.machine_models.PHYSICAL_VENDORS),
        }
    elif table_type == 'physical' and generic:
        return {
            **lookup(processed_model, raw_data_model, table=lookup_tables.generic.machine.PHYSICAL_MODELS),
            **lookup(processed_vendor, raw_data_model, table=lookup_tables.generic.machine.PHYSICAL_VENDORS),
        }
    elif table_type == 'virtual':
        return {
            **lookup(processed_model, raw_data_model, table=lookup_tables.machine_models.VIRTUAL_MODELS),
            **lookup(processed_vendor, raw_data_model, table=lookup_tables.machine_models.VIRTUAL_VENDORS),
        }
    elif table_type == 'cloud':
        return {
            **lookup(processed_model, raw_data_model, table=lookup_tables.machine_models.CLOUD_MODELS),
            **lookup(processed_vendor, raw_data_model, table=lookup_tables.machine_models.CLOUD_VENDORS),
        }
    elif table_type == 'unknown':
        return {
            **lookup_or_empty(processed_model, raw_data_model, table=lookup_tables.machine_models.UNKNOWN_MODELS),
            **lookup_or_empty(processed_vendor, raw_data_model, table=lookup_tables.machine_models.UNKNOWN_VENDORS),
        }
    else:
        raise ValueError(f'Unsupported value for {table_type=}')


def bitness(value, raw_data_model, field_name='bitness'):
    """Extract bitness from the string - returns 64, 32, or None."""
    if not value:
        return {}

    value_str = str(value).lower()

    if '64' in value_str:
        return {field_name: '64'}
    elif '32' in value_str:
        return {field_name: '32'}
    elif '16' in value_str:
        return {field_name: '16'}
    else:
        return {}
