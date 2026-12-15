# %%
import regex as re

from transformations import base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError


def host_name(value, raw_data_model):
    if not value:
        raise IgnoranceError('This machine does not have a name.')

    if re.fullmatch(r'\d+-\d+-\d+-\d+', value):
        adjusted_value = value.replace('-', '.')
    elif raw_data_model.domain_name and raw_data_model.domain_name != value:
        adjusted_value = f'{value}.{raw_data_model.domain_name}'
    else:
        adjusted_value = value

    try:
        base_validators.host_name(adjusted_value, raw_data_model)
    except ValidationError:
        base_validators.host_name(value, raw_data_model)


def lookup_physical_machine(value, raw_data_model):
    if value is None:
        raise IgnoranceError('This machine does not have the required hardware information.')

    try:
        base_validators.is_in_lookup_table(
            value,
            raw_data_model,
            lookup_tables.machine_models.PHYSICAL_MODELS,
            'machine_models.PHYSICAL_MODELS',
        )
    except ValidationError as error:
        processed_value = base_validators.make_lookup_key(value)
        if processed_value in {
            **lookup_tables.machine_models.VIRTUAL_MODELS,
            **lookup_tables.machine_models.CLOUD_MODELS,
            **lookup_tables.machine_models.UNKNOWN_MODELS,
        }:
            raise IgnoranceError('This is a virtual, cloud or unknown machine type.')
        else:
            raise error


def lookup_operating_system_name_version(value, raw_data_model):
    if value is not None:
        if value.lower().startswith('linux') and len(value.split()) > 10:
            split_value = value.split()
            value = f'{split_value[0]} {split_value[2]}'

        return base_validators.is_in_lookup_table_soft(
            value,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            table_name='operating_system.OPERATING_SYSTEMS',
        )


def databases_and_instance(value, raw_data_model):
    instance, _, database = value.partition('~')
    if not instance.replace('_', '').isalnum():
        raise ValidationError(f"Value '{instance}' is not a valid instance name.")

    if database not in ['', 'CDB_ROOT', raw_data_model.pluggable_database_name]:
        is_alphanumeric_including_underscore(database, raw_data_model)
        raise ValidationError(
            f"Database name: '{database}' not equal to pluggable database name: "
            f"'{raw_data_model.pluggable_database_name}' for PDB's enabled.",
        )
    elif database == 'CDB_ROOT' and raw_data_model.pluggable_database_name is not None:
        pdb_list = raw_data_model.pluggable_database_name.split(',')
        for pdb in pdb_list:
            is_alphanumeric_including_underscore(pdb, raw_data_model)


def is_alphanumeric_including_underscore(value, raw_data_model):
    try:
        for sub_value in value.split('_'):
            base_validators.is_alphanumeric(sub_value, raw_data_model)
    except ValidationError:
        raise ValidationError(f'Value: {value} is not exclusively an alphabetic, numeric, and underscore combination')


def options_and_packs_in_use(value, raw_data_model):
    if not value:
        return None

    options_and_packs = value.split(', ')
    for option_and_pack in options_and_packs:
        try:
            base_validators.is_in_lookup_table(
                option_and_pack,
                raw_data_model,
                table=lookup_tables.fnms.db_options_packs.DATABASE_FEATURE_OPTIONS,
                table_name='fnms.db_options_packs.DATABASE_FEATURE_OPTIONS',
            )
        except ValidationError:
            base_validators.is_in_lookup_table(
                option_and_pack,
                raw_data_model,
                table=lookup_tables.fnms.db_options_packs.DATABASE_FEATURE_PACKS,
                table_name='fnms.db_options_packs.DATABASE_FEATURE_PACKS',
            )


def strip_cloud_model_and_lookup(value, raw_data_model):
    base_validators.is_not_none(value, raw_data_model)

    processed_value = base_validators.make_lookup_key(value)
    if re.fullmatch(r'projects/\d+/machinetypes/.+', processed_value):
        processed_value = processed_value.partition('/machinetypes/')[2]

    base_validators.is_in_lookup_table(
        processed_value,
        raw_data_model,
        table=lookup_tables.machine_models.CLOUD_MODELS,
        table_name='machine_models.CLOUD_MODELS',
    )
