# %%
from itertools import zip_longest

from zae_data_models.infrastructure import OracleClassification

from transformations import base_validators, exceptions, lookup_tables


def are_in_lookup_table_soft(value, raw_data_model, table, table_name=None):
    if not value:
        return None

    messages = set()
    for part in value.split(','):
        validation_error = base_validators.is_in_lookup_table_soft(
            part,
            raw_data_model,
            table=table,
            table_name=table_name,
        )
        if validation_error:
            messages.update(validation_error)

    return messages


def product_version_are_in_lookup_table(value, raw_data_model, table=None, table_name=None):
    products = raw_data_model.product.split(',') if raw_data_model.product is not None else []
    versions = raw_data_model.version.split(',') if raw_data_model.version is not None else []

    for product, version in zip_longest(products, versions, fillvalue=''):
        product = f'{product} {version}'

        base_validators.is_in_lookup_table(
            product,
            raw_data_model,
            table=lookup_tables.manual.middleware.FMW_COMPLETENESS_SOFTWARE,
            table_name='manual.middleware.FMW_COMPLETENESS_SOFTWARE',
        )


def validate_oracle_partitioning(value, raw_data_model):
    if value is None:
        return None

    if value not in OracleClassification:
        raise exceptions.ValidationError(f'Unsupported oracle partitioning: "{value}"')
