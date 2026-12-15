# %%
import regex as re

from zae_data_models.infrastructure import SoftwareComponentType

from transformations import base_transformers, lookup_tables
from transformations.unix.transformers import transform_vcpu_range_in_list_of_integers


def process_domain(value, raw_data_model):
    if value is None:
        return {}

    return {'domain_name': value}


def lookup_or_empty(value, raw_data_model, table):
    if value is None:
        return {}

    try:
        return base_transformers.lookup(value, raw_data_model, table=table)
    except KeyError:
        return {}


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


def total_number_of_cores(raw_data_model):
    if raw_data_model.number_of_sockets_occupied is not None and raw_data_model.total_cores is not None:
        number_of_cores = int(raw_data_model.total_cores) / int(raw_data_model.number_of_sockets_occupied)
        return {'number_of_cores': number_of_cores}
    else:
        return {}


def zone_capping_or_pset_capping(value, raw_data_model, configuration_type=None):
    if value is None:
        return {}

    if configuration_type == 'pset':
        if '(' not in value:
            return {}
        else:
            value = value.removeprefix('(').removesuffix(')')
            return base_transformers.make_integer(value, raw_data_model, field_name='max')

    if configuration_type == 'ldom':
        if '*' not in value:
            return {}
        else:
            value = value.strip('*')
            return base_transformers.make_integer(value, raw_data_model, field_name='max_cores')

    if configuration_type == 'zone':
        if '(' in value or '*' in value:
            return {}
        else:
            return base_transformers.make_integer(value, raw_data_model, field_name='capped_cpus')

    raise RuntimeError(
        f'Unsupported configuration_type was provided: {configuration_type}',
    )


def numa_nodes(value, raw_data_model):
    if not value:
        return {}

    kwargs = {}

    numa_node_groups = re.finditer(
        r'((?P<numa_node_number>\d):\s?(?P<cpu_affinity>[\d\-,]+))+',
        value,
    )
    for numa_node_group in numa_node_groups:
        numa_node_number, cpu_affinity = numa_node_group.group('numa_node_number', 'cpu_affinity')
        stripped_cpu_affinity = cpu_affinity.strip(',')

        if stripped_cpu_affinity.count(',') == 0:
            vcpu_id = transform_vcpu_range_in_list_of_integers(stripped_cpu_affinity)

            index = int(len(vcpu_id) / 2)  # Assuming 2 threads per core. Field not onboarded in raw data.
            kwargs[numa_node_number] = {
                'core_affinities': vcpu_id[:index],
                'thread_affinities': vcpu_id[index:],
            }
        elif stripped_cpu_affinity.count(',') == 1:
            numa_ranges = stripped_cpu_affinity.split(',')
            cpu_ids = transform_vcpu_range_in_list_of_integers(numa_ranges[0])
            thread_ids = transform_vcpu_range_in_list_of_integers(numa_ranges[1])

            kwargs[numa_node_number] = {
                'core_affinities': cpu_ids,
                'thread_affinities': thread_ids,
            }
        elif stripped_cpu_affinity.count(',') > 1:
            numa_ids = stripped_cpu_affinity.split(',')
            index = int(len(numa_ids) / 2)  # Assuming 2 threads per core. Field not onboarded in raw data.
            cpu_ids = [
                int(split_index)
                for numa_id in numa_ids[:index]
                for split_index in transform_vcpu_range_in_list_of_integers(numa_id)
            ]
            thread_ids = [
                int(split_index)
                for numa_id in numa_ids[index:]
                for split_index in transform_vcpu_range_in_list_of_integers(numa_id)
            ]

            kwargs[numa_node_number] = {
                'core_affinities': cpu_ids,
                'thread_affinities': thread_ids,
            }

    return {
        **kwargs,
    }
