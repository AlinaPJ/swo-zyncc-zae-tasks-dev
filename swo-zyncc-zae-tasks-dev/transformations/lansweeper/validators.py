# %%
from transformations import base_validators, lookup_tables
from transformations.exceptions import ValidationError


def combined_version_edition_lookup(value, raw_data_model):
    if not value:
        combined_value = ' '.join(['sql server', raw_data_model.sql_edition])
    else:
        combined_value = ' '.join([value, raw_data_model.sql_edition])
    base_validators.is_in_lookup_table(
        combined_value,
        raw_data_model,
        table=lookup_tables.database.SOFTWARE_COMPONENTS,
        table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
    )


def check_for_potential_virtuals(value, raw_data_model):
    if (
        raw_data_model.number_of_processors is not None
        and raw_data_model.number_of_threads is not None
        and raw_data_model.number_of_processors == raw_data_model.number_of_threads
        and raw_data_model.hyperthreading == 'No'
    ):
        raise ValidationError(f'{raw_data_model} might be pointing at a virtual machine.')
