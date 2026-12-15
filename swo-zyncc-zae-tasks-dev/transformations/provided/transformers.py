# %%
from zae_data_models.infrastructure import SoftwareComponentType

from transformations import base_transformers, lookup_tables


def process_domain(value, raw_data_model):
    if value is None:
        return {}

    return {'domain_name': value}


def get_database_name(value, raw_data_model):
    if value in ['cdb_root', 'pdb_seed']:
        value = value.replace('_', '$')

    return base_transformers.make_lowercase(value, raw_data_model, field_name='name', allow_none=True)


def lookup_or_empty(value, raw_data_model, table):
    if value is None:
        return {}

    try:
        return base_transformers.lookup(value, raw_data_model, table=table)
    except KeyError:
        return {}


def lookup_oracle_database_edition(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.oracle_database.EDITIONS)


def lookup_oracle_database_version(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.oracle_database.VERSIONS)


def lookup_oracle_database_feature_option(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.oracle_database.FEATURE_OPTIONS)


def lookup_oracle_database_pack_label(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.oracle_database.PACK_LABELS)


def lookup_oracle_database_disaster_recovery(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.oracle_database.DISASTER_RECOVERY)


def lookup_operating_system(value, raw_data_model):
    result = lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.operating_system.OPERATING_SYSTEMS)
    if not result:
        # Normally also provided via the lookup, but at least set the type in case it is not found
        return {'type': SoftwareComponentType.OPERATING_SYSTEM}
    else:
        return result


def lookup_physical_machine_vendor(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.machine.PHYSICAL_VENDORS)


def lookup_physical_machine_model(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.machine.PHYSICAL_MODELS)


def lookup_cloud_provider(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.machine.CLOUD_VENDORS)


def lookup_cloud_instance_type(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.machine.CLOUD_MODELS)


def lookup_cpu_model(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.cpu.MODELS)


def process_speed(value, raw_data_model):
    data = base_transformers.make_float(value, raw_data_model, field_name='speed', allow_none=True)
    if data['speed'] is not None:
        # Convert value to MHz
        return base_transformers.make_integer(data['speed'] * 1000, raw_data_model, field_name='speed')
    else:
        return data


def lookup_fmw_completeness(value, raw_data_model):
    return lookup_or_empty(value, raw_data_model, table=lookup_tables.manual.middleware.FMW_COMPLETENESS_SOFTWARE)
