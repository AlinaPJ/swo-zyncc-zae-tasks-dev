# %%
from functools import partial
from itertools import zip_longest

from transformations import base_validators, lookup_tables


def are_in_lookup_table_soft(value, raw_data_model, table, table_name=None):
    is_in_lookup = partial(
        base_validators.is_in_lookup_table_soft,
        table=table,
        table_name=table_name,
    )
    if value:
        messages = set()
        for part in value.split(','):
            validation_errors = is_in_lookup(part, raw_data_model)
            if validation_errors:
                messages.update(validation_errors)

        return messages


def product_version_are_in_lookup_table(value, raw_data_model, table=None, table_name=None):
    messages = set()

    products = raw_data_model.product.split(',') if raw_data_model.product is not None else []
    versions = raw_data_model.version.split(',') if raw_data_model.version is not None else []

    for product, version in zip_longest(products, versions, fillvalue=''):
        product = f'{product} {version}'

        message = base_validators.is_in_lookup_table_soft(
            product,
            raw_data_model,
            table=lookup_tables.manual.middleware.FMW_COMPLETENESS_SOFTWARE,
            table_name='manual.middleware.FMW_COMPLETENESS_SOFTWARE',
        )

        if message:
            messages.update(message)

    return messages
