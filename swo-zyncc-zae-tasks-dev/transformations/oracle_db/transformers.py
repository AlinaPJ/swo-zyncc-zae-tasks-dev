# %%
from zae_data_models import oracle_db, provided

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db

from transformations import base_transformers, base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, TransformerError, ValidationError
from transformations.utils import get_from_same_evidence_set


def usage_conclusion(value, raw_data_model):
    try:
        base_validators.is_date_in_the_past(value, raw_data_model)
        last_usage_date = base_validators.parse_datetime(value) if value else None
    except ValidationError:
        last_usage_date = None

    used = bool(last_usage_date)
    reliability = raw_data_model.__reliability__ + 10 if used else raw_data_model.__reliability__

    return {
        'used': used,
        'last_observation_date': last_usage_date,
        '_reliability': reliability,
    }


def get_last_usage_date(value, raw_data_model):
    return {
        'last_observation_date': base_validators.parse_datetime(value),
    }


def decode_v_option_value(value, raw_data_model, field_name):
    if value.lower() == 'false':
        return {field_name: False}

    return {field_name: None}


def lookup_sqlset_name(value, raw_data_model):
    try:
        return base_transformers.lookup(value, raw_data_model, table=lookup_tables.database.TUNING_SET_NAMES)
    except KeyError:
        return {'name': 'custom usage'}


def get_oem_mapping(oem_host, oem_instance):
    try:
        mapped_instance = db.get(
            provided.OemMapping,
            oem_machine_name=oem_host.get('name', oem_host.get('ip_address')),
            oem_domain=oem_host.get('domain_name'),
            oem_instance=oem_instance['name'],
        )
    except ObjectDoesNotExist:
        return oem_host, oem_instance, None
    except MultipleObjectsReturned:
        raise TransformerError(f'Found multiple OEM mappings for instance {oem_instance["name"]} on one host')

    if mapped_instance.keep_oem_instance == 'false':
        if mapped_instance.instance:
            raise TransformerError(f'OEM Instance {oem_instance["name"]} was marked to be removed but was also mapped')
        raise IgnoranceError('OEM Instance was marked to be removed (not kept)')
    elif mapped_instance.keep_oem_instance != 'true':
        raise TransformerError(
            f"OEM Instance {oem_instance['name']} has unsupported value for keep '{mapped_instance.keep_oem_instance}'"
            ', only true and false are supported',
        )

    if not mapped_instance.machine_name or not mapped_instance.instance:
        return oem_host, oem_instance, mapped_instance
    elif mapped_instance.domain:
        host = base_transformers.process_host_name(f'{mapped_instance.machine_name}.{mapped_instance.domain}', None)
    else:
        host = base_transformers.process_host_name(mapped_instance.machine_name, None)

    instance = base_transformers.make_lowercase(mapped_instance.instance, None, field_name='name')

    return host, instance, mapped_instance


def get_number_of_cluster_db_instances_in_same_evidence_set(value, raw_data_model, field_name, **filters):
    objects = get_from_same_evidence_set(raw_data_model, oracle_db.GvParameter, **filters)
    return base_transformers.make_integer(objects[0].value, raw_data_model, field_name)


def count_gv_instances_in_same_evidence_set(value, raw_data_model, field_name, **filters):
    """Count GvInstance records in the same evidence set.

    Used as fallback for MOUNTED databases where cluster_database_instances
    parameter is not available in GV$PARAMETER queries.
    """
    instances = get_from_same_evidence_set(raw_data_model, oracle_db.GvInstance)
    return {field_name: len(instances)}


def get_database_name(value, raw_data_model):
    if value.lower() in ['cdb_root', 'pdb_seed']:
        # This is required for data from oracle_lms where the _ is not yet replaced by $
        value = value.replace('_', '$')

    return base_transformers.make_lowercase(value, raw_data_model, field_name='name')


def covert_size_to_boolean(value, raw_data_model, field_name, allow_none=False):
    if allow_none and value is None:
        return base_transformers.noop(value, raw_data_model, field_name)

    integer_value = base_transformers.make_integer(value, raw_data_model, field_name)[field_name]
    if integer_value > 0:
        return {field_name: True}
    else:
        return {field_name: False}
