# %%
import ipaddress
import sys
import uuid

from collections import namedtuple
from collections.abc import Container, Iterable, Mapping
from contextlib import suppress
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Literal, Never, TypeVar

import regex as re

from lxml import etree
from zae_data_models.base_models import RawDataRecord, Record

from taskrunner.task_utils.utils import LazyRegex

from raw_data_loading import xml_utils
from transformations import lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.utils import (
    IGNORED,
    Sentinel,
    append_domain_name,
    find_valid_ip_reconstructions,
    get_from_same_evidence_set,
    select_usable_ip_address,
    split_host_name,
    strip_trailing_hyphens_from_name,
)

TupleLookupKey = TypeVar('TupleLookupKey', bound=tuple[str | Sentinel, ...])

type LookupValue = dict[str, Any] | Sentinel
type LookupTable = dict[str, LookupValue]
type TupleLookupTable = dict[TupleLookupKey, LookupValue]
type PartialLookupTable = Mapping[str, Mapping[LazyRegex, LookupValue]]

formats_to_replace = [
    ('\xa0', ' '),
    ('\u200f', ''),
    ('\u200b', ''),
    ('\n', ' '),
    ('\t', ' '),
]


def normalize_special_chars(value: str) -> str:
    r"""Normalize invisible/special characters in a string without changing case.

    Replaces or removes the characters listed in ``formats_to_replace``
    and strips leading and trailing whitespace.
    Use this when case must be preserved (e.g. datetime parsing).
    See also :func:`make_lookup_key` for a lowercasing variant.

    """
    for char, replacement in formats_to_replace:
        value = value.replace(char, replacement)
    return value.strip()


def bitness(value, raw_data_model):
    """Validate that value contains 16, 32, or 64 bit indicators."""
    if not value:
        return  # Allow None or empty values

    value_str = str(value).lower()

    if any(bit in value_str for bit in ['16', '32', '64']):
        return  # Valid bitness found
    else:
        raise ValidationError(f"Value '{value}' does not contain valid bitness indicators (16, 32, or 64)")


def host_name(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    strip_trailing_hyphen: bool = False,
    domain_field: str | None = None,
    ignore_empty: bool = False,
    blank_as_none: bool = False,
    numeric_suffix_as_name: bool = False,
) -> None:
    """Validate if the value contains a valid host name.

    Either a machine name with or without domain name, or an IP address.
    With strip_trailing_hyphen, trailing hyphens of the machine name and of the whole value are ignored
    (e.g. truncated NetBIOS names such as 'FLEXSORTER-HMC-').
    With domain_field, the domain in that field of the record is appended to a bare machine name;
    if that combination is invalid, the value itself is validated.
    With ignore_empty, a missing name raises an IgnoranceError instead of a ValidationError.
    With blank_as_none, surrounding whitespace is ignored and a whitespace-only value counts as None.
    With numeric_suffix_as_name, a numeric dotted suffix (e.g. 'UBUNTU22.04') is part of the machine name.

    Machine names can be practically anything, we currently check if
    it is not empty, if it can either be parsed as an ip address, or
    if the name and (if it is there) domain name contain letters.

    """
    if blank_as_none and value is not None:
        value = value.strip() or None

    if ignore_empty and not value:
        raise IgnoranceError('This machine does not have a name.')

    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    if domain_field:
        value_with_domain = append_domain_name(value, raw_data_model, domain_field)
        if value_with_domain != value:
            with suppress(ValidationError):
                return host_name(value_with_domain, raw_data_model, strip_trailing_hyphen=strip_trailing_hyphen)

    if strip_trailing_hyphen:
        value = strip_trailing_hyphens_from_name(value)

    if re.match(r'\d+-\d+-\d+-\d+', value):
        value = value.replace('-', '.')

    try:
        # Try parsing as IP address
        ipaddress.ip_address(value)
    except ValueError:
        # Try parsing as name with optional domain
        name, domain_name = split_host_name(value, numeric_suffix_as_name=numeric_suffix_as_name)
        if (
            any(x.isalnum() or x == '-' for x in name)
            and not name.startswith('-')
            and not name.endswith('-')
            and (any(x.isalpha() for x in domain_name) or not domain_name)
        ):
            return None
        raise ValidationError(f"Value '{value}' is not a valid host_name")


def is_ipaddress(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    attempt_reconstruction: bool = False,
) -> set[str] | None:
    """Validate if the value contains a valid IP address.

    When attempt_reconstruction=True the function acts as a soft validator:
    it returns None on success and a set of messages on failure instead of raising.
    """
    if attempt_reconstruction:
        if allow_none and value is None:
            return None
        try:
            ipaddress.ip_address(value)
        except (ValueError, TypeError):
            return is_reconstructable_ip_address_soft(value, raw_data_model)
        else:
            return None

    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    try:
        ipaddress.ip_address(value)
    except ValueError:
        raise ValidationError(f"Value '{value}' is not a valid IP address")


def has_usable_ip_address(value: str | None, raw_data_model: RawDataRecord) -> set[str] | None:
    """Softly validate that a value with one or more IP addresses holds a usable one; blank values are accepted."""
    if not value or not value.strip() or select_usable_ip_address(value) is not None:
        return None

    return {
        (
            f"No usable IP address found in '{value}'. Local addresses such as 127.0.0.1 or 169.254.x.x do not "
            'identify a machine and are not used. The machine is still included, but without an IP address. '
            'If it should have one, check the IP address in the source file.'
        ),
    }


def is_reconstructable_ip_address_soft(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
) -> set[str] | None:
    """Softly validate if a dot-stripped string can be reconstructed as an IP address.

    Returns None on success (at least one valid reconstruction exists).
    Returns a set containing an error message string if the value cannot be reconstructed.

    """
    if allow_none and value is None:
        return None

    try:
        reconstructions = find_valid_ip_reconstructions(str(value))
        if not reconstructions:
            return {f"Value '{value}' cannot be reconstructed as a valid IP address"}
    except Exception as error:
        return {f"Value '{value}' cannot be reconstructed as a valid IP address: {error}"}
    else:
        return None


def is_email_address(value: str | None, raw_data_model: RawDataRecord) -> None:
    if not value or '@' in value:
        return None

    raise ValidationError(f"Value '{value}' isn't recognized as an valid e-mail address and is not empty")


def is_not_none(value: Any, raw_data_model: RawDataRecord) -> None:
    if value is None:
        raise ValidationError('Value is None (i.e. null)')


def is_none(value: Any, raw_data_model: RawDataRecord) -> None:
    if value is not None:
        raise ValidationError(f"Value '{value}' is not None (i.e. null)")


def parse_scientific_integer(value: str) -> int:
    """Parse scientific notation exactly, rejecting fractions and excessive integer expansion."""
    if not re.fullmatch(r'-?[0-9]+(?:[.,][0-9]+)?[eE][+-]?[0-9]+', value):
        raise ValidationError(f"Value '{value}' is not valid scientific notation")

    try:
        number = Decimal(value.replace(',', '.'))
    except InvalidOperation:
        raise ValidationError(f"Value '{value}' has an exponent outside the supported decimal range")

    if not number.is_finite():
        raise ValidationError(f"Value '{value}' is not a finite number")
    if number != number.to_integral_value():
        raise ValidationError(f"Value '{value}' is not an integer; fractional values cannot be rounded or truncated")

    digit_limit = sys.get_int_max_str_digits() or sys.int_info.default_max_str_digits
    if number and number.adjusted() >= digit_limit:
        raise ValidationError(
            f"Value '{value}' exceeds the integer conversion safety limit of {digit_limit} digits; check the source export",
        )

    return int(number)


def is_integer(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    allow_negative: bool = False,
    allow_scientific: bool = False,
) -> None:
    """Validate if the string is a number (integer).

    Caveat: also allows leading zeroes, e.g. '000013'.
    Set allow_scientific to accept scientific notation only when its value is integral.

    """
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value in [None, '']:
        return None

    if allow_scientific and isinstance(value, str) and 'e' in value.lower():
        parse_scientific_integer(value)
        if not allow_negative and value.startswith('-'):
            raise ValidationError(f"Value '{value}' is negative")
        return None

    value_to_check = value[1:] if allow_negative and value and value[0] == '-' else value

    if not value_to_check.isdecimal():
        raise ValidationError(f"Value '{value}' contains non-decimal characters or is empty")


def is_uuid(value: str | None, raw_data_model: RawDataRecord, allow_none: bool = False) -> None:
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None
    try:
        uuid.UUID(value)
    except ValueError:
        raise ValidationError(f"Value '{value}' is not a UUID")


def is_float(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    allow_negative: bool = False,
) -> None:
    """Validate if the string is a decimal number (float).

    Caveat: also allows leading zeroes, e.g. '00001.3', and scientific notation, e.g. '1.2e3'.

    """
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    try:
        converted_value = float(value.replace(',', '.'))
    except ValueError:
        raise ValidationError(f"Value '{value}' is not a valid floating point number")

    if not allow_negative and converted_value < 0:
        raise ValidationError(f"Value '{value}' is negative")


def is_processor_speed(value: str | None, raw_data_model: RawDataRecord, allow_none: bool = False) -> None:
    """Validate if the string, contains a processor speed."""
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    speed = value.partition(' ')[0]
    try:
        float(speed)
    except ValueError:
        raise ValidationError(f"Value '{value}' could not be parsed as processor speed")


def is_positive_integer(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    allow_scientific: bool = False,
) -> None:
    """Validate a positive integer, optionally accepting integral scientific notation."""
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    is_integer(value, raw_data_model, allow_scientific=allow_scientific)

    if allow_scientific and isinstance(value, str) and 'e' in value.lower():
        converted_value = parse_scientific_integer(value)
    else:
        converted_value = int(value)

    if converted_value <= 0:
        raise ValidationError(f"Value '{value}' is not positive when converted to an integer")


def is_boolean(value: str | None, raw_data_model: RawDataRecord, allow_none: bool = False) -> None:
    """Validate if the string could be interpreted as a boolean value."""
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    if value.lower() not in ['true', 'false', '0', '1', 'no', 'yes']:
        raise ValidationError(f"Value '{value}' is neither True or False")


def is_equal(value: str | None, raw_data_model: RawDataRecord, comparison_field: str, allow_none=False) -> None:
    """Validate if two fields have the same (case-insensitive) value."""
    value_to_test = getattr(raw_data_model, comparison_field, None)
    if (value is None or value_to_test is None) and allow_none:
        return None
    elif (value is None or value_to_test is None) and not allow_none:
        raise ValidationError('None values not allowed.')

    if value.lower() != value_to_test.lower():
        raise ValidationError(
            f"Values '{value.lower()}' and '{value_to_test.lower()}' are not equal. Please investigate.",
        )


def make_lookup_key(value: str) -> str:
    r"""Make a lookup table key from a string.

    Lowercases the value and delegates special-character normalization
    to :func:`normalize_special_chars`.

    """
    return normalize_special_chars(value).lower()


def make_tuple_lookup_key(raw_data_model: RawDataRecord, fields: Iterable[str]) -> tuple[str, ...]:
    """Make a tuple lookup table key from a raw data model."""
    Key = namedtuple('Key', fields)
    key = Key(
        *(
            make_lookup_key(getattr(raw_data_model, field)) if getattr(raw_data_model, field) else ''
            for field in fields
        ),
    )
    return key


def make_tuple_lookup_key_from_xml(value: etree.ElementBase, fields: Iterable[str]) -> tuple[str, ...]:
    """Make a tuple lookup table key from an XML element."""
    # Rename has to be True because XPaths are not valid Python identifiers
    Key = namedtuple('Key', fields, rename=True)
    key = Key(
        *(
            make_lookup_key(xml_utils.perform_xpath(value, field)[0]) if xml_utils.perform_xpath(value, field) else ''
            for field in fields
        ),
    )
    return key


def is_in_lookup_table(
    value: str | None,
    raw_data_model: RawDataRecord,
    table: LookupTable,
    table_name: str | None = None,
    allow_none: bool = False,
) -> None:
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    processed_value = make_lookup_key(value)
    if processed_value not in table:
        if table_name:
            raise ValidationError(f"Value '{processed_value}' is not found in the '{table_name}' lookup table")
        else:
            raise ValidationError(f"Value '{processed_value}' is not found in the lookup table")
    elif table[processed_value] == IGNORED:
        raise IgnoranceError(f"Value '{processed_value}' is ignored")


def is_in_regex_table(value: str, table: PartialLookupTable) -> tuple[LookupValue, str] | tuple[None, None]:
    """Look for the first regex key in the table that finds a match in the value.

    Uses hints to quickly skip checking regexes that are guaranteed not to match.

    """
    for hint, regexes in table.items():
        if hint in value:
            for regex, data in regexes.items():
                if regex.search(value):
                    return data, regex.pattern
    return None, None


def is_in_lookup_table_regex(
    value: str,
    raw_data_model: RawDataRecord,
    table: PartialLookupTable,
    table_name: str | None = None,
) -> list[str]:
    """Look for the first regex key in the table that finds a match in the value."""
    is_not_none(value, raw_data_model)
    processed_value = make_lookup_key(value)
    result, regex_pattern = is_in_regex_table(processed_value, table)

    if result is None:
        if table_name:
            raise ValidationError(f"Value '{processed_value}' is not found in the '{table_name}' regex lookup table")
        else:
            raise ValidationError(f"Value '{processed_value}' is not found in the regex lookup table")
    elif result == IGNORED:
        raise IgnoranceError(f"Value '{processed_value}' is ignored")

    return [f"Value '{processed_value}' was matched by regex pattern: '{regex_pattern}'"]


def is_in_lookup_or_partial(
    value: str,
    raw_data_model: RawDataRecord,
    table: LookupTable,
    partial_table: PartialLookupTable,
    table_name: str | None = None,
    partial_table_name: str | None = None,
) -> list[str] | None:
    """First try to lookup the value in a regular lookup table, and fallback to a regex table."""
    try:
        return is_in_lookup_table(value, raw_data_model, table, table_name)
    except ValidationError:
        try:
            return is_in_lookup_table_regex(value, raw_data_model, partial_table, partial_table_name)
        except ValidationError:
            is_not_none(value, raw_data_model)
            processed_value = make_lookup_key(value)
            raise ValidationError(
                f"Value '{processed_value}' is not found in the '{table_name}' lookup table and '{partial_table_name}' regex lookup table",
            )


def tuple_string(key: tuple[str, ...]) -> str:
    """Convert tuple lookup key to string preventing additional escape characters.

    Prevent backslash multiplication by explicitly showing tuple element strings.
    When directly writing tuple to a string, the repr of each tuple element would be shown, doubling backslashes.

    """
    escaped_single_quote = "\\'"
    return f"""('{"', '".join(key_component.replace("'", escaped_single_quote) for key_component in key)}')"""


def is_in_lookup_table_tuple(
    value: Any,
    raw_data_model: RawDataRecord,
    table: TupleLookupTable,
    fields: Iterable[str],
    table_name: str | None = None,
    xpaths: bool = False,
) -> None:
    from transformations.base_transformers import lookup_tuple, lookup_tuple_xpaths

    try:
        if xpaths:
            found_value = lookup_tuple_xpaths(value, raw_data_model, table, fields)
        else:
            found_value = lookup_tuple(value, raw_data_model, table, fields)
    except KeyError as key_error:
        key = key_error.args[0]
        if table_name:
            raise ValidationError(f"Tuple {tuple_string(key)} is not found in the '{table_name}' lookup table")
        else:
            raise ValidationError(f'Tuple {tuple_string(key)} is not found in the lookup table')

    if found_value == IGNORED:
        if xpaths:
            key = make_tuple_lookup_key_from_xml(value, fields)
        else:
            key = make_tuple_lookup_key(raw_data_model, fields)

        raise IgnoranceError(f'Tuple {tuple_string(key)} is ignored')


def is_in_lookup_table_soft(
    value: str | None,
    raw_data_model: RawDataRecord,
    table: LookupTable,
    table_name: str | None = None,
) -> set[str] | None:
    if value:
        try:
            return is_in_lookup_table(value, raw_data_model, table, table_name)
        except ValidationError as error:
            return {str(error)}


def is_in_lookup_or_partial_soft(
    value: str,
    raw_data_model: RawDataRecord,
    table: LookupTable,
    partial_table: PartialLookupTable,
    table_name: str | None = None,
    partial_table_name: str | None = None,
) -> list[str] | set[str] | None:
    if value:
        try:
            return is_in_lookup_or_partial(value, raw_data_model, table, partial_table, table_name, partial_table_name)
        except ValidationError as error:
            return {str(error)}


def is_in_lookup_table_tuple_soft(
    value: Any,
    raw_data_model: RawDataRecord,
    table: TupleLookupTable,
    fields: Iterable[str],
    table_name: str | None = None,
    xpaths: bool = False,
) -> set[str] | None:
    try:
        return is_in_lookup_table_tuple(value, raw_data_model, table, fields, table_name, xpaths)
    except ValidationError as error:
        return {str(error)}


def is_one_of(value: str | None, raw_data_model: RawDataRecord, values: Container, allow_none: bool = False) -> None:
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    processed_value = make_lookup_key(value)
    if processed_value not in values:
        raise ValidationError(f"Value '{processed_value}' is not one of {values}")


def get_number_of_unique_values_per_evidence_set(
    raw_data_model: RawDataRecord,
    fields: Iterable[str],
    **filters,
) -> int:
    objects = get_from_same_evidence_set(raw_data_model, raw_data_model.__class__, **filters)

    return len(
        {
            tuple(getattr(obj, field) for field in fields if getattr(obj, field))
            for obj in objects
            if tuple(getattr(obj, field) for field in fields if getattr(obj, field))
        },
    )


def this_objects_values_are_only_combination_in_evidence_set(
    value: Any,
    raw_data_model: RawDataRecord,
    fields: Iterable[str],
    **filters,
) -> None:
    if get_number_of_unique_values_per_evidence_set(raw_data_model, fields, **filters) != 1:
        values = [getattr(raw_data_model, field) for field in fields]

        raise ValidationError(f'{values!r} is not the only combination of values for this evidence set')


def is_date(
    value: str | None,
    raw_data_model: RawDataRecord,
    allow_none: bool = False,
    formats_to_try: Iterable[str] = lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS,
) -> None:
    if not allow_none:
        is_not_none(value, raw_data_model)
    elif value is None:
        return None

    try:
        parse_datetime(value, formats_to_try)
    except ValueError:
        raise ValidationError(f"Value '{value}' is not a (valid) date(time)")


def is_date_or_null(
    value: str | None,
    raw_data_model: RawDataRecord,
    formats_to_try: Iterable[str] = lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS,
) -> None:
    if value == 'NULL' or not value:
        return None

    is_date(value, raw_data_model, formats_to_try=formats_to_try)


def is_in_the_past(value: datetime | None) -> None:
    if not value:
        return None

    if value > datetime.now(UTC):
        raise ValidationError(f"Value '{value}' is not a date in the past")


def is_date_in_the_past(
    value: str | None,
    raw_data_model: RawDataRecord,
    formats_to_try: Iterable[str] = lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS,
) -> None:
    if not value:
        return None

    is_date(value, raw_data_model, formats_to_try=formats_to_try)

    is_in_the_past(parse_datetime(value, formats_to_try))


def parse_datetime(
    value: str,
    formats_to_try: Iterable[str] = lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS,
) -> datetime:
    normalized_value = normalize_special_chars(value)
    utc_value = normalized_value

    # Handle literal 'Z' suffix (Zulu / UTC)
    if 'Z' in normalized_value and not any(sub_string in normalized_value for sub_string in ['NZDT', 'MSZ', 'MEZ']):
        utc_value = normalized_value.replace('Z', '+00:00')
    elif '+' in normalized_value:
        if re.search(r'.+\+(\d{1,2}:\d{1,2}|\d{4})$', normalized_value):
            utc_value = normalized_value
        elif re.search(r'.*\+\d{1,2}$', normalized_value):
            datetime_value, _, _ = normalized_value.partition(' +')
            utc_value = f'{datetime_value}+00:00'
        elif re.search(r'\d{2}/\d{2}/\d{4} \d{2}:\d{2} \+\d{2}$', normalized_value):
            utc_value = normalized_value + '00'
        elif re.search(r'\d{2}:\d{2}:\d{2} UTC\+\d{4}', normalized_value):
            utc_value = normalized_value.replace('UTC', '')
    elif '-' in normalized_value and re.search(r'.*\-\d{1,2}$', normalized_value):
        datetime_value, _, _ = normalized_value.partition(' -')
        utc_value = f'{datetime_value}+00:00'
    else:
        utc_value = f'{normalized_value}+00:00'
        for conversion_key, conversion_value in lookup_tables.load_time.TIMEZONE_CONVERSION.items():
            if conversion_key in normalized_value:
                utc_value = normalized_value.replace(conversion_key, conversion_value)
                break

    for date_format in formats_to_try:
        with suppress(ValueError):
            return datetime.strptime(utc_value, date_format)

    raise ValueError(f"Unable to parse '{value}' as a date")


def value_in_past_and_before_field(
    value: str | None,
    raw_data_model: RawDataRecord,
    comparison_field: str,
    formats_to_try: Iterable[str] = lookup_tables.load_time.SUPPORTED_DATE_TIME_FORMATS,
) -> None:
    if not value:
        return None

    comparison_value = getattr(raw_data_model, comparison_field)

    is_date(value, raw_data_model, formats_to_try=formats_to_try)
    is_date(comparison_value, raw_data_model, formats_to_try=formats_to_try)

    value_date = parse_datetime(value, formats_to_try)
    if comparison_value is not None:
        compared_date = parse_datetime(comparison_value, formats_to_try)
        is_in_the_past(value_date)
        if compared_date is not None and value_date > compared_date:
            raise ValidationError(f"Value '{value}' is not before {comparison_field}")
    else:
        raise ValidationError(f'Field {comparison_field} is missing')


def one_per_evidence_set(value: Any, raw_data_model: RawDataRecord) -> None:
    if len(get_from_same_evidence_set(raw_data_model, raw_data_model.__class__)) > 1:
        raise ValidationError(
            f"Found multiple '{raw_data_model.__class__.__name__}' objects from the same evidence set",
        )


def is_not_in_other_database_table(
    value: Any,
    raw_data_model: RawDataRecord,
    model_class: type[Record],
    fields: Iterable[str],
) -> None:
    fields_filter = {field: getattr(raw_data_model, field) for field in fields}
    objects = get_from_same_evidence_set(raw_data_model, model_class, **fields_filter)

    if objects:
        raise ValidationError(f"Found objects in {model_class.__name__} with '{fields_filter}'")


def is_alphanumeric(value: str, raw_data_model: RawDataRecord) -> None:
    if not value.isalnum():
        raise ValidationError(f'Value: {value} is not exclusively an alphabetic and numeric combination')


def lookup_machine_model_and_vendor(
    value: str | None,
    raw_data_model: RawDataRecord,
    vendor_attribute: str,
    table_type: Literal['cloud', 'physical', 'unknown', 'virtual'],
    allow_none: bool = False,
    generic: bool = False,
    report_none: bool = True,
) -> set[str] | None:
    vendor = getattr(raw_data_model, vendor_attribute)

    if allow_none and None in [value, vendor]:
        return None
    elif not allow_none and None in [value, vendor] and report_none:
        raise ValidationError(f'Machine model and vendor combination: [{value!r}, {vendor!r}] contains None values')
    elif not allow_none and None in [value, vendor] and not report_none:
        raise IgnoranceError(f'This is not a {table_type} machine')

    processed_model = make_lookup_key(value)
    processed_vendor = make_lookup_key(vendor)

    table_types = {
        'cloud': {
            'vendor': lookup_tables.machine_models.CLOUD_VENDORS,
            'model': lookup_tables.machine_models.CLOUD_MODELS,
        },
        'physical': {
            'vendor': lookup_tables.machine_models.PHYSICAL_VENDORS
            if not generic
            else lookup_tables.generic.machine.PHYSICAL_VENDORS,
            'model': lookup_tables.machine_models.PHYSICAL_MODELS
            if not generic
            else lookup_tables.generic.machine.PHYSICAL_MODELS,
        },
        'unknown': {
            'vendor': lookup_tables.machine_models.UNKNOWN_VENDORS,
            'model': lookup_tables.machine_models.UNKNOWN_MODELS,
        },
        'virtual': {
            'vendor': lookup_tables.machine_models.VIRTUAL_VENDORS,
            'model': lookup_tables.machine_models.VIRTUAL_MODELS,
        },
    }
    table = table_types.pop(table_type)

    if processed_model not in table['model'] or processed_vendor not in table['vendor']:
        for other_type, other_table in table_types.items():
            if processed_model in other_table['model'] and processed_vendor in other_table['vendor']:
                raise IgnoranceError(f'This is a {other_type} machine')
        if table_type == 'unknown':
            return {
                f'Machine model and vendor combination: [{processed_model!r}, {processed_vendor!r}] could not be found in the {table_type} lookup tables',
            }
        else:
            raise ValidationError(
                f'Machine model and vendor combination: [{processed_model!r}, {processed_vendor!r}] could not be found in the {table_type} lookup tables',
            )


def raise_validation_error_custom(value: Any, raw_data_model: RawDataRecord, message: str) -> Never:
    raise ValidationError(f'{value} {message}')
