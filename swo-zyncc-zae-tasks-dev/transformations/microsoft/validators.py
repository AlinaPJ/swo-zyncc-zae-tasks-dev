# %%
import re

from datetime import UTC, datetime

from transformations import base_validators, lookup_tables
from transformations.exceptions import ValidationError


def has_office_product(value, raw_data_model):
    if value not in ('Yes', 'No'):
        raise ValidationError(f"Value '{value}' isn't recognized as a valid office product")


# we expect day-month-year as opposed to month-day-year
DATE_TIME_FORMATS = (
    '%d.%m.%Y%z',
    '%d/%m/%Y%z',
    '%d-%m-%Y%z',
    '%d/%m/%Y %I:%M:%S %p%z',
    '%d/%m/%Y %H:%M:%S%z',
    '%Y-%m-%d%z',
    '%Y-%m-%d %H:%M:%S%z',
    '%Y-%m-%dT%H:%M:%S%z',
)


def is_date_in_the_past(value, raw_data_model=None):
    """Implicitly allows None as a valid value."""
    if not value:
        return None

    value = value.strip()
    try:
        datetime_object = datetime.fromisoformat(value)
    except ValueError:
        return base_validators.is_date_in_the_past(value, raw_data_model, formats_to_try=DATE_TIME_FORMATS)

    if not datetime_object.tzinfo:
        datetime_object = datetime_object.replace(tzinfo=UTC)

    return base_validators.is_in_the_past(datetime_object)


def is_principal_name(value, raw_data_model):
    list_of_common_non_principal_names = [
        'deleted',
    ]

    if not value or value in list_of_common_non_principal_names:
        return None

    try:
        return base_validators.is_email_address(value, raw_data_model)
    except ValidationError:
        raise ValidationError(f"Value '{value}' isn't recognized as an valid principal name and is not empty")


def is_principal_name_audit_file(value, raw_data_model):
    list_of_common_non_principal_names = [
        'deleted',
        'PowerBI',
        'None',
        'e26103d8-066a-4df0-8db8-28718857b223',
        'unknown',
        'e260ecdd-c4b1-48cd-a795-1096b7d8ad92',
    ]

    if not value or value in list_of_common_non_principal_names:
        return None

    return is_principal_name(value, raw_data_model)


def in_shared_computer_activation_product_type(value, raw_data_model):
    if not isinstance(value, str):
        raise ValidationError('NoneType product type is not supported, please escalate for support.')

    if value.lower() not in lookup_tables.application_name.PRODUCT_TYPE_LIST:
        raise ValidationError(f"Value '{value.lower()}' is a new product type")


def split_value_is_in_lookup_table(value, raw_data_model):
    if value:
        assigned_products = re.split(r'(?<!\s)\+(?!\s)', value)

        for product in assigned_products:
            base_validators.is_in_lookup_table(
                product,
                raw_data_model,
                table=lookup_tables.application_name.M365,
                table_name='application_name.M365',
            )


def valid_call_direction(value, raw_data_model):
    if value not in ('Inbound', 'Outbound'):
        raise ValidationError(f"Value '{value}' is not a valid call direction")


def raise_validation_message_recordtype_not_powerbi(value, raw_data_model):
    if value != 'PowerBIAudit':
        raise ValidationError(
            f"The PowerBI Audit file is not in the expected format: value '{value}' is not supported. Please contact the development team for support.",
        )
