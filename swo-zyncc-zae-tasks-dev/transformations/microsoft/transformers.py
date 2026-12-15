# %%
import re

from datetime import UTC, datetime

from transformations import base_transformers, base_validators, lookup_tables
from transformations.microsoft import validators


def transform_date(value, raw_data_model, field_name):
    if not value:
        return {field_name: None}

    value = value.strip()
    try:
        date = datetime.fromisoformat(value)
    except ValueError:
        try:
            date = base_validators.parse_datetime(value, formats_to_try=validators.DATE_TIME_FORMATS)
        except ValueError:
            return {field_name: None}

    date = date.replace(minute=0, hour=0, second=0)

    if not date.tzinfo:
        date = date.replace(tzinfo=UTC)

    return {field_name: date}


def transform_assigned_products(value, raw_data_model, field_name):
    if not value:
        return {field_name: []}

    assigned_products = re.split(r'(?<!\s)\+(?!\s)', value)

    normalized_products = [
        base_transformers.lookup(product, raw_data_model, table=lookup_tables.application_name.M365)[
            'short_license_name'
        ]
        for product in assigned_products
    ]

    return {field_name: normalized_products}


def transform_product_name(value, raw_data_model, field_name):
    if value == 'Yes':
        return {'name': field_name}
    else:
        return {}


def transform_display_name(value, raw_data_model):
    return {
        'display_name': value.lower().replace('#QUOT#', '"').strip(),
    }


def last_activity_date(value, raw_data_model):
    return {
        **base_transformers.lookup_datetime_range_table(
            value,
            raw_data_model,
            table=lookup_tables.load_time.RELIABILITIES,
            field_name='_reliability',
        ),
        **transform_date(value, raw_data_model, 'last_activity_date'),
    }
