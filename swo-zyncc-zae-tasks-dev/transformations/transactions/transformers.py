# %%
import re

from transformations import base_validators
from transformations.exceptions import TransformerError


def make_datetime(value, raw_data_model, field_name):
    """Parse the value as a datetime if the value is truthy, otherwise return None."""
    return {field_name: base_validators.parse_datetime(value) if value else None}


def make_default_currency(value, raw_data_model, field_name, default_currency):
    """If there is no currency provided (i.e. None), default to specified value."""
    if value and value.isalpha():
        return {field_name: value.upper()}
    return {field_name: default_currency.upper()}


def make_quantity(value, raw_data_model, field_name):
    """Normalize quantity string values to integers.

    - None, empty string (missing placeholder) map to None
    - numeric strings (after stripping whitespace) are converted to int
    - 'Unlimited' and 'ULA' map to 99999
    - 'Up to N' / 'Less than N' maps to N
    - known non-numeric strings (e.g. 'not available', 'n/a') map to None
    - unrecognized strings raise a TransformerError
    """
    if value in (None, '', '-'):
        return {field_name: None}
    if value.strip().isdecimal():
        return {field_name: int(value.strip())}
    normalised = value.strip().lower()
    if normalised in ('unlimited', 'ula'):
        return {field_name: 99999}
    match = re.match(r'^(?:up to|less than)\s+(\d+)$', normalised)
    if match:
        return {field_name: int(match.group(1))}
    if normalised in ('not available', 'n/a'):
        return {field_name: None}
    raise TransformerError(
        f"Unrecognized quantity value '{value}'. "
        f'Check the meaning of the value with the Entitlements Content Owner and adjust the transformer to cover this case.',
    )


# %%
