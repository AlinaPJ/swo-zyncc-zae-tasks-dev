# %%
from uuid import UUID

import regex as re

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_transformers, base_validators, lookup_tables
from transformations.exceptions import ValidationError


def lookup_or_empty_and_process_path(value, raw_data_model, table, os_relative_reliability=True):
    if value is None:
        return {}

    try:
        version = base_transformers.lookup(
            value,
            raw_data_model,
            table=table,
            os_relative_reliability=os_relative_reliability,
        )
    except KeyError:
        return {}

    if version:
        """Processes the installation path to determine if it is a JDK or JRE and returns relevant information."""
        # Check if any ignored path substring is found in the installation path
        if any(
            substring in raw_data_model.installation_path.lower()
            for substring in lookup_tables.fmw.installation_paths.IGNORED_JAVA_PATHS
        ):
            return {}
        else:
            software_component = process_installation_path(raw_data_model.installation_path, raw_data_model)
            return {
                'version': version,
                **software_component,
            }


def process_installation_path(value, raw_data_model):
    """Processes the installation path to determine if it is a JDK or JRE and returns relevant information."""
    installation_path = base_transformers.make_lowercase(value, raw_data_model, field_name='installation_path')

    if 'jdk' in installation_path['installation_path']:
        software_component = {'name': 'java development kit', 'edition': 'standard'}
    else:
        software_component = {'name': 'java runtime environment', 'edition': 'standard'}

    return {
        'installation_path': installation_path,
        'software_component': software_component,
    }


def process_commercial_feature(value, raw_data_model, field_name):
    """Processes whether a commercial feature is in use based on the field name and value."""
    feature_map = {
        'mission_control': 'java mission control',
        'amc_agent': 'amc agent',
        'unlock_commercial_features': 'unlock commercial features',
        'usagetracker': 'usage tracker',
    }

    if value in ('Yes', 'Y') and field_name in feature_map:
        return {
            'name': feature_map[field_name],
        }
    return {}


def process_publisher(value, raw_data_model):
    if 'oracle' in value.lower():
        return {'publisher': 'oracle'}
    elif 'sun' in value.lower():
        return {'publisher': 'sun'}
    else:
        return {}


def process_host_name(value, raw_data_model):
    if re.fullmatch(r'\d+-\d+-\d+-\d+', value):
        adjusted_value = value.replace('-', '.')
    elif raw_data_model.domain_name and raw_data_model.domain_name != value:
        adjusted_value = f'{value}.{raw_data_model.domain_name}'
    else:
        adjusted_value = value

    try:
        base_validators.host_name(adjusted_value, raw_data_model)
        return base_transformers.process_host_name(adjusted_value, raw_data_model)
    except ValidationError:
        return base_transformers.process_host_name(value, raw_data_model)


def clock_speed(value, raw_data_model):
    """Evaluates whether the input value is MHz or GHz (value < 8 is likely GHz) and convert GHz to MHz."""
    if value:
        speed = float(value.replace(',', '.'))
        if speed <= 8:
            speed = int(speed * 1000)
        return {'speed': speed}
    else:
        return {}


def number_of_cores(value, raw_data_model):
    if raw_data_model.processors and raw_data_model.processors != '0' and raw_data_model.processors != '00' and value:
        return {'number_of_cores': int(int(value) / int(raw_data_model.processors))}
    else:
        return {}


def threads_per_core(value, raw_data_model, cores_attribute):
    if (
        raw_data_model.processors
        and raw_data_model.processors != '0'
        and getattr(raw_data_model, cores_attribute)
        and getattr(raw_data_model, cores_attribute) != '0'
        and getattr(raw_data_model, cores_attribute) != '00'
        and value
        and value != '0'
    ):
        return {'threads_per_core': int(int(value) / int(getattr(raw_data_model, cores_attribute)))}
    else:
        return {}


def lpar_host_serial_number(value, raw_data_model):
    if value is None:
        return {}
    elif ':' not in value:
        return {
            'serial_number': base_transformers.make_lowercase(value, raw_data_model, field_name='serial_number'),
            'partition_number': {},
        }
    else:
        return {
            'serial_number': base_transformers.make_lowercase(
                value.partition(':')[0],
                raw_data_model,
                field_name='serial_number',
            ),
            'partition_number': base_transformers.make_integer(
                value.partition(':')[2],
                raw_data_model,
                field_name='partition_number',
            ),
        }


def threads_per_core_virtual(value, raw_data_model):
    if value is None or raw_data_model.cores is None:
        return {}
    else:
        return {'threads_per_core': int(int(value) / int(raw_data_model.cores))}


def related_objects_virtual(value, raw_data_model):
    contains_path = raw_paths.FnmsVirtualDevicesAndClusters.to_contains_from
    try:
        pool = db.get_one_related(raw_data_model, contains_path, type='Pool')
        pool_kwargs = {
            'pool_name': pool.name if raw_data_model.vm_type != 'LPAR' else None,
            'id': (
                int(pool.name.rpartition(' ')[2])
                if (raw_data_model.vm_type == 'LPAR' and 'Virtual Shared Pool' in pool.name)
                else None
            ),
        }
    except ObjectDoesNotExist:
        pool_kwargs = {}
        pool = False

    if pool:
        host = db.get_one_related(pool, contains_path, type='Host')
        host_kwargs = base_transformers.process_host_name(host.name, raw_data_model)
    else:
        try:
            host = db.get_one_related(raw_data_model, contains_path, type='Host')
            host_kwargs = base_transformers.process_host_name(host.name, raw_data_model)
        except ObjectDoesNotExist:
            host_kwargs = {}
            host = False

    if host:
        try:
            cluster = db.get_one_related(host, contains_path, type='Cluster')
            cluster_kwargs = {
                'cluster_name': cluster.name.lower(),
            }
        except ObjectDoesNotExist:
            cluster_kwargs = {}
    else:
        cluster_kwargs = {}

    return {
        'pool': pool_kwargs,
        'cluster': cluster_kwargs,
        'host': host_kwargs,
    }


def lookup_operating_system_name_version(value, raw_data_model):
    if value is not None:
        if value.lower().startswith('linux') and len(value.split()) > 10:
            split_value = value.split()
            value = f'{split_value[0]} {split_value[2]}'

        return base_transformers.lookup_or_empty(
            value,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        )
    else:
        return {}


def databases_and_instance(value, raw_data_model):
    instance, _, database = value.partition('~')

    if not database:
        return {
            'db_instance': base_transformers.make_lowercase(instance, raw_data_model, field_name='name'),
            'database': {},
            'pluggables': {},
        }
    elif database == 'CDB_ROOT':
        if raw_data_model.pluggable_database_name is not None:
            pdb_list = raw_data_model.pluggable_database_name.split(',')
        else:
            pdb_list = []

        return {
            'db_instance': base_transformers.make_lowercase(instance, raw_data_model, field_name='name'),
            'database': {'name': 'cdb$root'},
            'pluggables': {
                pdb: {**base_transformers.make_lowercase(pdb, raw_data_model, field_name='name')} for pdb in pdb_list
            },
        }
    else:
        return {
            'db_instance': base_transformers.make_lowercase(instance, raw_data_model, field_name='name'),
            'database': base_transformers.make_lowercase(database, raw_data_model, field_name='name'),
            'pluggables': {},
        }


def options_and_packs_in_use(value, raw_data_model):
    if not value:
        return {
            'options': {},
            'packs': {},
        }

    options_and_packs = value.split(', ')
    option_list = []
    packs_list = []

    for option_and_pack in options_and_packs:
        lookup_key = base_validators.make_lookup_key(option_and_pack)
        if lookup_key in lookup_tables.fnms.db_options_packs.DATABASE_FEATURE_OPTIONS:
            option_list.append(option_and_pack)
        else:
            packs_list.append(option_and_pack)

    return {
        'options': {
            option: base_transformers.lookup(
                option,
                raw_data_model,
                table=lookup_tables.fnms.db_options_packs.DATABASE_FEATURE_OPTIONS,
            )
            for option in option_list
        },
        'packs': {
            pack: base_transformers.lookup(
                pack,
                raw_data_model,
                table=lookup_tables.fnms.db_options_packs.DATABASE_FEATURE_PACKS,
            )
            for pack in packs_list
        },
    }


def vmware_uuid(value, raw_data_model):
    if not value:
        return {}

    value = value.replace('VMware-', '').replace(' ', '')
    try:
        return {'uuid': UUID(value).hex}
    except ValueError:
        return {}


def strip_cloud_model_and_lookup(value, raw_data_model):
    processed_value = base_validators.make_lookup_key(value)

    if re.fullmatch(r'projects/\d+/machinetypes/.+', processed_value):
        processed_value = processed_value.partition('/machinetypes/')[2]

    return base_transformers.lookup(processed_value, raw_data_model, table=lookup_tables.machine_models.CLOUD_MODELS)
