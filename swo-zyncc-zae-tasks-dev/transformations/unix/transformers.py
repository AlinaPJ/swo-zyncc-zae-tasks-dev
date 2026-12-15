# %%
import math
import uuid

from contextlib import suppress
from datetime import timedelta
from typing import NamedTuple

import regex as re

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from shared import raw_paths
from transformations import base_transformers, base_validators, exceptions, lookup_tables
from transformations.unix import validators
from transformations.utils import VALID, get_from_same_evidence_set


def lookup_os_release_version(value, raw_data_model, table, r, v):
    version = getattr(raw_data_model, v)
    release = getattr(raw_data_model, r)
    if version and release:
        lookup_value = f'{value} {version}.{release}'
    elif release:
        lookup_value = f'{value} {release}'
    else:
        lookup_value = value
    return base_transformers.lookup_or_empty(lookup_value, raw_data_model, table)


def lookup_physical_machine_model(value, raw_data_model):
    vendor_table = lookup_tables.machine_models.PHYSICAL_VENDORS
    model_table = lookup_tables.machine_models.PHYSICAL_MODELS

    processed_value = base_validators.make_lookup_key(value)

    space_positions = (position for position, character in enumerate(processed_value) if character == ' ')
    for space_position in space_positions:
        with suppress(KeyError):
            return {
                **vendor_table[processed_value[:space_position].strip()],
                **model_table[processed_value[space_position:].strip()],
            }

    raise KeyError(processed_value)


def processor_speed(value, raw_data_model, field_name='speed'):
    """Extract processor speed from the string and round it."""
    return {field_name: round(float(value.partition(' ')[0]))}


def split_lpar_info(value, raw_data_model):
    return {
        'partition_number': int(value.partition(' ')[0]),
        'partition_name': value.partition(' ')[2].lower(),
    }


def make_integer_or_none(value, raw_data_model, field_name):
    """Transform the value to integer."""
    if value == '-':
        return {field_name: None}

    return {field_name: int(value)}


def ps_command_executable(value, raw_data_model):
    """Get software components indicated by processes in ps commands.

    If a lookup table returns the VALID sentinel that means the command is fine, but can be ignored.

    """
    command_path, _, _ = value.partition(' ')

    result = base_transformers.lookup_or_partial(
        command_path,
        raw_data_model,
        table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
        partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    )

    if result != VALID:
        return {'software': [result]}

    return {'software': []}


def ps_command_arguments(value, raw_data_model):
    """Get software components indicated by the arguments of the processes in ps commands.

    If a lookup table returns the VALID sentinel that means the argument key or argument
    value is fine, but can be ignored.

    """
    software = []

    _, _, arguments = value.partition(' ')

    for argument in arguments.split(' '):
        with suppress(KeyError):
            if '=' in argument:
                argument_key, _, argument_value = argument.partition('=')
                result = base_transformers.lookup(
                    argument_key,
                    raw_data_model,
                    lookup_tables.fmw.argument_keys.ARGUMENT_KEYS,
                )
                if result != VALID and 'software_component' in result:
                    software.append(result['software_component'])
                    if 'argument_value_lookup' in result:
                        if result['argument_value_lookup'] == 'fmw.installation_paths.INSTALLATION_PATHS':
                            result = base_transformers.lookup_or_partial(
                                argument_value,
                                raw_data_model,
                                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                            )
                        else:
                            result = base_transformers.lookup(
                                argument_value,
                                raw_data_model,
                                lookup_tables.lookup_table_lookup[result['argument_value_lookup']],
                            )
                        if result != VALID:
                            software.append(result)
            else:
                # Handle standalone arguments
                result = base_transformers.lookup_or_partial(
                    argument,
                    raw_data_model,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                )
                if result != VALID:
                    software.append(result)

    return {
        'software': software,
    }


def ovm_version(value, raw_data_model, table):
    lookup_value = f'Linux {value}'
    return base_transformers.lookup_or_empty(lookup_value, raw_data_model, table)


def vcpu_xmvcpulist(value, raw_data_model):
    path_to_vcpu = raw_paths.UnixSiblingLookup.to_xm_vcpu_list
    result = db.get_related(
        raw_data_model,
        path_to_vcpu,
        name=raw_data_model.name,
    )
    return {
        'number_of_logical_processors': str(len(result)),
    }


def poolname(value, raw_data_model):
    if value == 'None' or value == '':
        return {'pool_name': 'pool_default'}
    elif value is None:
        return {}
    else:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='pool_name')


def related_cores(value, raw_data_model):
    path_to_core = raw_paths.UnixLdmListOResgmt.to_core
    core_result = db.get_related(
        raw_data_model,
        path_to_core,
    )
    if core_result:
        return {
            'number_of_logical_processors': len(
                [core_item for core in core_result for core_item in core.cpuset.split(', ')],
            ),
        }
    else:
        return {}


def related_constraints(value, raw_data_model):
    path_to_constraints = raw_paths.UnixLdmListOResgmt.to_constraint
    constraint_result = db.get_related(
        raw_data_model,
        path_to_constraints,
    )
    constraint_kwargs = {}
    if constraint_result:
        if constraint_result[0].max_cores and constraint_result[0].max_cores != 'unlimited':
            constraint_kwargs['max_cores'] = int(constraint_result[0].max_cores)
        if constraint_result[0].cpu:
            constraint_kwargs['cpu'] = constraint_result[0].cpu
    return constraint_kwargs


def contained_capped_cpus(value, raw_data_model):
    path_to_capped_cpus = raw_paths.UnixZonecfg.to_capped_cpu
    capped_cpus = db.get_related(raw_data_model, path_to_capped_cpus)

    path_to_dedicated_cpus = raw_paths.UnixZonecfg.to_dedicated_cpu
    dedicated_cpus = db.get_related(raw_data_model, path_to_dedicated_cpus)

    capped_cpus_ncpus = {}
    dedicated_cpus_cores = {}
    dedicated_cpus_ncpus = {}

    if capped_cpus:
        capped_cpus_ncpus = base_transformers.make_float(capped_cpus[0].ncpus, raw_data_model, 'capped_cpus')

    if dedicated_cpus:
        if dedicated_cpus[0].ncpus:
            lowest, _, highest = dedicated_cpus[0].ncpus.partition('-')
            if highest:
                dedicated_cpus_ncpus = {'capped_cpus': int(highest) - int(lowest) + 1}
            else:
                dedicated_cpus_ncpus = {'capped_cpus': 1}
        if dedicated_cpus[0].cores:
            cpus = dedicated_cpus[0].cores
            cpu_count = sum(int(cpu) for cpu in cpus)
            dedicated_cpus_cores = base_transformers.make_integer(cpu_count, raw_data_model, 'capped_cores')

    if capped_cpus_ncpus and dedicated_cpus_ncpus:
        if capped_cpus_ncpus['capped_cpus'] != dedicated_cpus_ncpus['capped_cpus']:
            raise exceptions.ValidationError(
                f'Contradictory capped and dedicated ncpu counts for Zonecfg: {raw_data_model._id}',
            )
        else:
            return {
                **capped_cpus_ncpus,
                **dedicated_cpus_cores,
            }
    elif capped_cpus_ncpus:
        return {
            **capped_cpus_ncpus,
            **dedicated_cpus_cores,
        }
    elif dedicated_cpus_ncpus:
        return {
            **dedicated_cpus_ncpus,
            **dedicated_cpus_cores,
        }
    else:
        return {}


def related_host_machine(value, raw_data_model):
    path_to_host_name = raw_paths.UnixSiblingLookup.to_uname
    host_machine = db.get_related(raw_data_model, path_to_host_name)
    return base_transformers.process_host_name(host_machine[0].n, raw_data_model)


def lpar_machine_attributes(value, raw_data_model):
    path_to_lparstat = raw_paths.UnixSiblingLookup.to_lparstat_iw
    path_to_operating_system = raw_paths.UnixSiblingLookup.to_uname
    try:
        lparstat_info = db.get_related(raw_data_model, path_to_lparstat)[0]
        os_info = db.get_related(raw_data_model, path_to_operating_system)[0]
    except IndexError:
        return {
            'physical_machine': {},
            'cpu': {},
        }

    if int(os_info.v) > 5 or (int(os_info.v) == 5 and int(os_info.r) > 5):
        return {
            'physical_machine': {
                'number_of_sockets': math.ceil(
                    int(lparstat_info.maximum_physical_cpus_in_system)
                    / int(lparstat_info.active_physical_cpus_in_system),
                ),
                'number_of_cpus': 1,
                '_reliability': 60,
            },
            'cpu': {
                'number_of_cores': int(lparstat_info.active_physical_cpus_in_system),
                '_reliability': 60,
            },
        }
    else:
        number_of_cores = int(
            int(lparstat_info.active_physical_cpus_in_system) / int(raw_data_model.number_of_processors),
        )
        return {
            'physical_machine': {
                'number_of_sockets': math.ceil(int(lparstat_info.maximum_physical_cpus_in_system) / number_of_cores),
                'number_of_cpus': int(raw_data_model.number_of_processors),
            },
            'cpu': {
                'number_of_cores': number_of_cores,
            },
        }


def ora_pmon_pid_to_db_instance(value, raw_data_model):
    value = value.replace('ora_pmon_', '')
    return base_transformers.make_lowercase(value, raw_data_model, field_name='name')


def primary_ldom_machine_attributes(value, raw_data_model):
    path_to_ldm_list = raw_paths.UnixSiblingLookup.to_ldm_list
    ldm_list_info = db.get_related(raw_data_model, path_to_ldm_list)
    ldm_list_vcpu_count = 0
    for ldm_list_entry in ldm_list_info:
        if ldm_list_entry.state != 'inactive':
            ldm_list_vcpu_count += int(ldm_list_entry.vcpu)

    path_to_ldm_list_devices_vcpu = raw_paths.UnixSiblingLookup.to_ldm_list_devices_vcpu
    ldm_list_devices_vcpu_info = db.get_related(raw_data_model, path_to_ldm_list_devices_vcpu)

    total_number_of_threads = ldm_list_vcpu_count + len(ldm_list_devices_vcpu_info)

    path_to_psrinfo = raw_paths.UnixSiblingLookup.to_psrinfo
    psrinfo_info = db.get_related(
        raw_data_model,
        path_to_psrinfo,
        line__like='%physical processor%',
    )
    number_of_processors = len(psrinfo_info)
    try:
        matches = re.search(
            r'The physical processor has (\d+) cores and (\d+) virtual processors.+',
            psrinfo_info[0].line,
        )
        core_info = int(matches.group(1))
        thread_info = int(matches.group(2))
        threads_per_core = thread_info / core_info
    except AttributeError:
        matches = re.search(r'The physical processor has (\d+) virtual processors.+', psrinfo_info[0].line)
        threads_per_core = int(matches.group(1))
    cores_per_processor = total_number_of_threads / number_of_processors / threads_per_core

    return {
        'physical_machine': {
            'number_of_cpus': number_of_processors,
        },
        'cpu': {
            'number_of_cores': cores_per_processor,
            'threads_per_core': threads_per_core,
        },
    }


def vm_name_as_host_name(value, raw_data_model):
    if value is None:
        return {}

    vm_name = base_transformers.make_lowercase(value, raw_data_model, field_name='vm_name')
    return {
        **vm_name,
        'name': vm_name['vm_name'],
    }


def uuid_or_vm_name(value, raw_data_model):
    try:
        uuid.UUID(value)
    except ValueError:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='vm_name')
    return base_transformers.uuid(value, raw_data_model, field_name='uuid')


def zoneadm_vm_name_or_name(value, raw_data_model):
    path_to_zonename_section = raw_paths.UnixSiblingLookup.to_zonename
    zonename_info = db.get_related(
        raw_data_model,
        path_to_zonename_section,
    )[0]

    if zonename_info.zonename == value:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='vm_name')
    else:
        return base_transformers.make_lowercase(value, raw_data_model, field_name='name')


def get_related_migration(value, raw_data_model):
    time = validators.parse_alternative_datetime(raw_data_model.date_time)
    path_to_related_migration = raw_paths.UnixSiblingLookup.to_errpt

    if value == 'CLIENT_PMIG_STARTED':
        related_migrations = db.get_related(
            raw_data_model,
            path_to_related_migration,
            label='CLIENT_PMIG_DONE',
        )
        for migration in related_migrations:
            related_time = validators.parse_alternative_datetime(migration.date_time)
            time_delta = related_time - time
            if time_delta < timedelta(minutes=1):
                return base_transformers.make_lowercase(migration.machine_id, migration, field_name='serial_number')

    elif value == 'CLIENT_PMIG_DONE':
        related_migrations = db.get_related(
            raw_data_model,
            path_to_related_migration,
            label='CLIENT_PMIG_STARTED',
        )
        for migration in related_migrations:
            related_time = validators.parse_alternative_datetime(migration.date_time)
            time_delta = time - related_time
            if time_delta < timedelta(minutes=1):
                return base_transformers.make_lowercase(migration.machine_id, migration, field_name='serial_number')


def ovs_agent_log_line(value, raw_data_model):
    start_found = False
    end_found = False

    start_line = re.search(validators.OVS_AGENT_START_REGEX, value)
    end_line = re.search(validators.OVS_AGENT_END_REGEX, value)

    if start_line:
        start_found = True
    elif end_line:
        end_found = True

    path_to_ovs_agent_log_lines = raw_paths.UnixSiblingLookup.to_ovs_agent_log
    ovs_agent_log_lines_from_same_source = db.get_related(raw_data_model, path_to_ovs_agent_log_lines)

    # the + and - in the ranges below need to be tweaked based on what we see in practice
    for ovs_agent_log_line in ovs_agent_log_lines_from_same_source:
        if start_found:
            end_line = re.search(validators.OVS_AGENT_END_REGEX, ovs_agent_log_line.line)
            if end_line and int(end_line.group(2)) in range(int(start_line.group(2)), int(start_line.group(2)) + 50):
                break
        if end_found:
            start_line = re.search(validators.OVS_AGENT_START_REGEX, ovs_agent_log_line.line)
            if start_line and int(start_line.group(2)) in range(int(end_line.group(2)) - 50, int(end_line.group(2))):
                break

    return base_transformers.make_lowercase(start_line.group(5), raw_data_model, field_name='uuid')


def pool_member_ip_list(value, raw_data_model):
    transformed_ip_dictionary = {}
    for ip in value:
        transformed_ip_dictionary[ip] = base_transformers.process_host_name(ip, raw_data_model)
    return transformed_ip_dictionary


def related_ovm_x86_cluster(value, raw_data_model):
    path_to_server_pool = raw_paths.UnixSiblingLookup.to_ovs_agent_db_server_pool
    server_pool = db.get_related(raw_data_model, path_to_server_pool)
    if server_pool:
        return base_transformers.make_lowercase(server_pool[0].pool_alias, raw_data_model, field_name='migrate_vm')
    else:
        return {}


def setboot_information(value, raw_data_model):
    if raw_data_model.hyperthreading[0] == 'ON':
        return {'threads_per_core': 2}
    else:
        return {'threads_per_core': 1}


def machinfo_related_cpu_v31(value, raw_data_model):
    path_to_cpu = raw_paths.UnixMachinfo.to_cpu
    cpu_info = db.get_one_related(raw_data_model, path_to_cpu)

    cpu_value = cpu_info.cpu.partition(' ')[2] if cpu_info.cpu.partition(' ')[0].isdigit() else cpu_info.cpu
    if 'GHz' in cpu_info.cpu:
        processor_speed = float(cpu_info.cpu.rpartition('(')[2].rpartition(',')[0].replace(' GHz', '')) * 1000
    elif 'MHz' in cpu_info.cpu:
        processor_speed = float(cpu_info.cpu.rpartition('(')[2].rpartition(',')[0].replace(' MHz', ''))
    processor_count = int(cpu_info.active_processor_sockets_count) if cpu_info.active_processor_sockets_count else None
    core_count = int(cpu_info.active_processor_cores_count) if cpu_info.active_processor_cores_count else None
    logical_processors_count = (
        int(cpu_info.active_processor_logical_processor_count)
        if cpu_info.active_processor_logical_processor_count
        else None
    )

    return {
        'cpu_model': base_transformers.lookup_or_empty(cpu_value, raw_data_model, table=lookup_tables.cpu.MODELS),
        'processor_speed': {
            'speed': processor_speed,
        },
        'number_of_cores': int(core_count / processor_count) if core_count and processor_count else None,
        'threads_per_core': int(logical_processors_count / core_count / processor_count)
        if core_count and processor_count and logical_processors_count
        else None,
        'number_of_cpus': processor_count or None,
    }


def machinfo_related_cpu_v23(value, raw_data_model):
    path_to_cpu = raw_paths.UnixMachinfo.to_cpu
    cpu_info = db.get_one_related(raw_data_model, path_to_cpu)

    processor_speed = base_transformers.processor_speed(
        cpu_info.cpu_info_clockspeed.removesuffix(' MHz'),
        raw_data_model,
    )
    number_of_cores = int(cpu_info.cpu_info_corespersocket) if cpu_info.cpu_info_corespersocket else None
    number_of_cpus = int(cpu_info.cpu_info_numberofenabledsockets) if cpu_info.cpu_info_numberofenabledsockets else None

    if cpu_info.cpu_info_processorfamily:
        cpu_family_elements = cpu_info.cpu_info_processorfamily.split('   ')
        cpu_model = base_transformers.lookup_or_empty(
            cpu_family_elements[1],
            raw_data_model,
            table=lookup_tables.cpu.MODELS,
        )
        threads_per_core = 1 if '31' in cpu_family_elements[0] else 2

        try:
            path_to_l3_cache = raw_paths.UnixMachinfo.to_cache_info_l3_unified
            l3_cache = db.get_one_related(raw_data_model, path_to_l3_cache)
        except ObjectDoesNotExist:
            return {
                'cpu_model': cpu_model if cpu_info.cpu_info_processorfamily else {},
                'processor_speed': processor_speed,
                'number_of_cores': number_of_cores,
                'threads_per_core': threads_per_core if cpu_info.cpu_info_processorfamily else None,
                'number_of_cpus': number_of_cpus,
            }

        bus_speed = cpu_info.cpu_info_busspeed or cpu_info.bus_in_mt_per_s
        Key = NamedTuple('key', ['model_family', 'speed', 'l3_cache', 'bus_speed'])
        processor_information = base_transformers.perform_tuple_lookup(
            Key(
                base_validators.make_lookup_key(cpu_family_elements[1]),
                base_validators.make_lookup_key(cpu_info.cpu_info_clockspeed),
                base_validators.make_lookup_key(l3_cache.size),
                base_validators.make_lookup_key(bus_speed),
            ),
            table=lookup_tables.hp_ux.CONFIGURATIONS,
        )
        number_of_cpus_system = int(cpu_info.cpu_info_numberofcpus)
        if not number_of_cores:
            number_of_cores = processor_information['number_of_cores']
        if not number_of_cpus:
            number_of_cpus = number_of_cpus_system / processor_information['number_of_cores']
        return {
            'cpu_model': cpu_model if cpu_info.cpu_info_processorfamily else {},
            'processor_speed': processor_speed,
            'number_of_cores': number_of_cores,
            'threads_per_core': threads_per_core if cpu_info.cpu_info_processorfamily else None,
            'number_of_cpus': number_of_cpus,
        }


def parstatus_model_lookup_if_not_na(value, raw_data_model):
    if value != 'N/A':
        return base_transformers.lookup(value, raw_data_model, table=lookup_tables.machine_models.PHYSICAL_MODELS)
    else:
        return {}


def parstatus_related_partition_cell_blade(value, raw_data_model):
    path_to_partition = raw_paths.UnixSiblingLookup.to_parstatus_partition
    path_to_cell = raw_paths.UnixSiblingLookup.to_parstatus_cell
    path_to_blade = raw_paths.UnixSiblingLookup.to_parstatus_blade

    partition_info = db.get_related(raw_data_model, path_to_partition)
    cell_info = db.get_related(raw_data_model, path_to_cell)
    blade_info = db.get_related(raw_data_model, path_to_blade)

    partitions = {}
    for partition in partition_info:
        partitions[int(partition.par_num)] = {'partition_name': partition.partition_name.lower()}

    partitions = parstatus_cell_blade_information(
        raw_data_model,
        partitions,
        cell_info,
        'actual_usage',
        'cpu_ok_deconf_max',
    )
    partitions = parstatus_cell_blade_information(
        raw_data_model,
        partitions,
        blade_info,
        'usage_status',
        'cpu_ok_indicted_deconf_max',
    )

    return partitions


def parstatus_cell_blade_information(
    raw_data_model,
    partition_dictionary,
    object_list,
    active_attribute,
    cpu_ok_max_attribute,
):
    for item in object_list:
        if 'Active' not in getattr(item, active_attribute):
            continue
        else:
            cpu_ok = int(getattr(item, cpu_ok_max_attribute).partition('/')[0])
            cpu_max = int(getattr(item, cpu_ok_max_attribute).split('/')[-1])

            partition_dictionary[int(item.par_num)]['cpu_ok'] = (
                partition_dictionary[int(item.par_num)].get('cpu_ok', 0) + cpu_ok
            )
            partition_dictionary[int(item.par_num)]['cpu_max'] = (
                partition_dictionary[int(item.par_num)].get('cpu_max', 0) + cpu_max
            )
    return partition_dictionary


def obtain_correct_npar_for_vpars(value, raw_data_model):
    path_to_partition = raw_paths.UnixSiblingLookup.to_parstatus_partition
    partition_info = db.get_related(raw_data_model, path_to_partition)

    if len(partition_info) > 1:
        path_to_uname = raw_paths.UnixSiblingLookup.to_uname
        uname_info = db.get_one_related(raw_data_model, path_to_uname)

        path_to_icapstatus_vpartition_resource_summary = (
            raw_paths.UnixSiblingLookup.to_icapstatus_vpartition_resource_summary
        )
        icapstatus_vpartition_resource_summary = db.get_related(
            raw_data_model,
            path_to_icapstatus_vpartition_resource_summary,
        )

        for icapstatus in icapstatus_vpartition_resource_summary:
            if uname_info.n.lower() == icapstatus.vpar_name.lower():
                return {'npar': int(icapstatus.npar_id)}
    elif len(partition_info) == 1:
        path_to_icapstatus_local_virtual_partition_status = (
            raw_paths.UnixSiblingLookup.to_icapstatus_local_virtual_partition_status
        )
        icapstatus_local_virtual_partition_status = db.get_related(
            raw_data_model,
            path_to_icapstatus_local_virtual_partition_status,
        )

        if icapstatus_local_virtual_partition_status:
            return {'npar': int(partition_info[0].par_num)}

    return {}


def npar_and_vpar_information(value, raw_data_model):
    path_to_uname = raw_paths.UnixSiblingLookup.to_uname
    path_to_local_npar_status = raw_paths.UnixIcapstatus.to_local_npartition_status
    path_to_local_vpar_status = raw_paths.UnixIcapstatus.to_local_virtual_partition_status
    path_to_allocation_icap_resources_among_npar = (
        raw_paths.UnixIcapstatus.to_allocation_of_icap_resources_among_npartitions
    )
    path_to_npar_resource_summary = raw_paths.UnixIcapstatus.to_npartition_resource_summary
    path_to_vpar_resource_summary = raw_paths.UnixIcapstatus.to_vpartition_resource_summary
    path_to_parstatus_partition = raw_paths.UnixSiblingLookup.to_parstatus_partition

    uname_info = db.get_one_related(raw_data_model, path_to_uname)

    local_npartition_status = db.get_related(raw_data_model, path_to_local_npar_status)
    if len(local_npartition_status) == 1:
        local_vpartition_status = db.get_related(raw_data_model, path_to_local_vpar_status)
        allocation_icap_resources_among_npar = db.get_related(
            raw_data_model,
            path_to_allocation_icap_resources_among_npar,
        )

        vpar_information = {}
        if local_vpartition_status:
            vpar_information['partition_name'] = uname_info.n.lower()
            vpar_information['cpu_actual'] = int(local_vpartition_status[0].number_of_active_assigned_cores)

        cpuok = int(local_npartition_status[0].number_of_active_cores)
        if 'number_of_intended_active_cores' in local_npartition_status[0]:
            cpu_max = int(local_npartition_status[0].number_of_intended_active_cores)
        else:
            cpu_max = int(local_npartition_status[0].total_number_of_configured_cores)

        for allocated_icap_resource in allocation_icap_resources_among_npar:
            if allocated_icap_resource.npar_id != 'N/A':
                npar_id = int(allocated_icap_resource.npar_id)
                npar_name = allocated_icap_resource.npar_name.lower().replace(' (local)', '')

        return {
            'partition_number': npar_id,
            'partition_name': npar_name,
            'cpu_ok': cpuok,
            'cpu_max': cpu_max,
            'vpars': vpar_information,
            'uname': base_transformers.process_host_name(uname_info.n, raw_data_model),
        }
    else:
        npartition_resource_summary = db.get_related(raw_data_model, path_to_npar_resource_summary)
        vpartition_resource_summary = db.get_related(raw_data_model, path_to_vpar_resource_summary)
        parstatus_partitions = db.get_related(raw_data_model, path_to_parstatus_partition)

        npar_information = {}
        for npartition_resource in npartition_resource_summary:
            npar_id = int(npartition_resource.npar_id)
            for parstatus_partition in parstatus_partitions:
                if npar_id == int(parstatus_partition.par_num):
                    npar_name = parstatus_partition.partition_name.lower()

            vpar_information = {}
            for vpartition_resource in vpartition_resource_summary:
                if npar_id == int(vpartition_resource.npar_id):
                    vpar_id = int(vpartition_resource.vpar_id)
                    vpar_name = vpartition_resource.vpar_name.lower()

                    vpar_information[vpar_id] = {
                        'partition_number': vpar_id,
                        'partition_name': vpar_name,
                        'cpu_actual': int(vpartition_resource.cores_actual_active),
                    }

            npar_information[npar_id] = {
                'partition_number': npar_id,
                'partition_name': npar_name,
                'cpu_ok': int(npartition_resource.cores_actual_active),
                'cpu_max': int(npartition_resource.cores_intended_active),
                'vpars': vpar_information,
            }
        return npar_information


def icapstatus_serial_number(value, raw_data_model):
    path_to_icapstatus_complex = raw_paths.UnixIcapstatus.to_complex_information
    icapstatus_complex = db.get_related(raw_data_model, path_to_icapstatus_complex)

    if icapstatus_complex:
        return {'serial_number': icapstatus_complex[0].complex_serial_number.lower()}
    else:
        return {'serial_number': raw_data_model.serial_number.lower()}


def hpvmstatus_information(value, raw_data_model):
    path_to_uname = raw_paths.UnixSiblingLookup.to_uname
    uname_info = db.get_one_related(raw_data_model, path_to_uname)

    machine_name_match = uname_info.n.lower() == raw_data_model.virtual_machine_name.lower()

    cpu_max = None
    cpu_actual = None

    if raw_data_model.virtual_cpu_maximum_virtual_cpus:
        cpu_max = raw_data_model.virtual_cpu_maximum_virtual_cpus

    if raw_data_model.number_of_virtual_cpus:
        cpu_actual = raw_data_model.number_of_virtual_cpus
    elif cpu_max:
        cpu_actual = cpu_max

    if 'integrity virtual machine' in raw_data_model.vms_model_name.lower():
        vm_type = 'IVM'
    elif 'integrity virtual partition' in raw_data_model.vms_model_name.lower():
        vm_type = 'vPar'
    else:
        raise exceptions.ValidationError(f'Unknown vm_type scenario for: {raw_data_model._id}')

    return {
        'machine_name_match': machine_name_match,
        'vm_type': vm_type,
        'cpu_actual': int(cpu_actual) if cpu_actual else None,
        'cpu_max': int(cpu_max) if cpu_max else None,
    }


def ioscan_information(value, raw_data_model):
    number_of_total_cores = len(get_from_same_evidence_set(raw_data_model, raw_data_model.__class__))

    path_to_uname = raw_paths.UnixSiblingLookup.to_uname
    uname_info = db.get_one_related(raw_data_model, path_to_uname)

    path_to_machinfo_cpu = raw_paths.UnixSiblingLookup.to_machinfo_cpu
    try:
        cpu_info = db.get_one_related(raw_data_model, path_to_machinfo_cpu)
    except ObjectDoesNotExist:
        return {
            'number_of_cores': number_of_total_cores,
        }

    # If no socket count is found, assume 1
    if uname_info.r == 'B.11.23':
        processor_count = (
            int(cpu_info.cpu_info_numberofenabledsockets) if cpu_info.cpu_info_numberofenabledsockets else 1
        )
        return {
            'number_of_cores': number_of_total_cores / processor_count,
        }
    elif uname_info.r == 'B.11.31':
        processor_count = int(cpu_info.active_processor_sockets_count) if cpu_info.active_processor_sockets_count else 1
        return {
            'number_of_cores': number_of_total_cores / processor_count,
        }
    else:
        raise exceptions.ValidationError(f'Unexpected variation for: {raw_data_model._id}. Please investigate.')


def number_of_processors_prtdiag(value, raw_data_model):
    path_to_prtdiag_cpu = raw_paths.UnixSiblingLookup.to_prtdiag_cpu
    prtdiag_cpu_objects = db.get_related(raw_data_model, path_to_prtdiag_cpu)

    total_number_of_threads = 0
    for prtdiag_cpu in prtdiag_cpu_objects:
        # If not split-able, it represents 1 thread per entry
        try:
            total_number_of_threads += len(prtdiag_cpu.cpu_id.split(', '))
        except AttributeError:
            total_number_of_threads += 1

    path_to_psrinfo = raw_paths.UnixSiblingLookup.to_psrinfo
    psrinfo_info = db.get_related(
        raw_data_model,
        path_to_psrinfo,
        line__like='%physical processor%',
    )
    number_of_processors = len(psrinfo_info)
    try:
        match = re.search(
            r'The (.* )?physical processor has (?P<core_info>\d+) cores and (?P<thread_info>\d+) virtual processors.+',
            psrinfo_info[0].line,
        )
        core_info = int(match.group('core_info'))
        thread_info = int(match.group('thread_info'))
        threads_per_core = thread_info / core_info
    except AttributeError:
        match = re.search(
            r'The (.* )?physical processor has (?P<threads_per_core>\d+) virtual processors?.+',
            psrinfo_info[0].line,
        )
        threads_per_core = int(match.group('threads_per_core'))
    cores_per_processor = total_number_of_threads / number_of_processors / threads_per_core

    return {
        'physical_machine': {
            'number_of_cpus': len(prtdiag_cpu_objects),
        },
        'cpu': {
            'number_of_cores': cores_per_processor,
            'threads_per_core': threads_per_core,
        },
    }


def virtual_partition_number(value, raw_data_model):
    # FIXME: This does not comply with ZAE methodologies. Each of the "related_vpar_machine"s should
    # undergo their own validation & transformation, and the relations between them should then be
    # created during ghostbusting & consolidation.
    # See corresponding comment in the associated loader `vparstatus_information`
    path_to_all_vpars = raw_paths.UnixSiblingLookup.to_vparstatus_virtual_partition_resource_summary
    vpars_information = db.get_related(raw_data_model, path_to_all_vpars, cpu_max__ne=None)

    result = {
        'partition_number': {},
        'related_vpars': {},
    }

    if value:
        result['partition_number'] = base_transformers.make_integer(
            value,
            raw_data_model,
            field_name='partition_number',
        )

    if vpars_information:
        result['related_vpars'] = {
            vpar.virtual_partition_name.lower(): base_transformers.make_lowercase(
                vpar.virtual_partition_name,
                raw_data_model,
                field_name='partition_name',
            )
            for vpar in vpars_information
        }

        if not value and vpars_information[0].virtual_partition_name == raw_data_model.virtual_partition_name:
            result['partition_number'] = {'partition_number': 1}

    return result


def related_virsh_cpu(value, raw_data_model):
    """Extract CPU configuration information from virsh CPU data.

    This function collects CPU affinity information from related VirshCpu objects
    and returns abstract machine and KVM configuration data. When there are multiple
    different CPU affinities, they are sorted to ensure consistent output since
    Python sets can return items in random order.

    """
    path_to_virsh_cpu = raw_paths.UnixVirsh.to_cpu

    virsh_cpus = db.get_related_iter(raw_data_model, path_to_virsh_cpu)
    unique_affinity = {cpu.cpu_affinity.partition(' (out of ')[0] for cpu in virsh_cpus}

    if len(unique_affinity) == 1:
        cpu_affinity = next(iter(unique_affinity))
    else:
        cpu_affinity = construct_cpu_affinity(unique_affinity)

    return {
        'abstract_machine': {
            'number_of_logical_processors': len(virsh_cpus),
        },
        'kvm_configuration': {
            **base_transformers.noop(cpu_affinity, raw_data_model, field_name='cpu_affinity'),
        },
    }


def construct_cpu_affinity(affinities):
    cpu_affinity = []
    cpu_affinity_standalone_numbers = []

    for affinity in affinities:
        split_and_stripped_affinities = affinity.partition(' (out of ')[0].split(',')
        for split_and_stripped_affinity in split_and_stripped_affinities:
            if '-' in split_and_stripped_affinity:
                cpu_affinity.append(split_and_stripped_affinity)
            else:
                cpu_affinity_standalone_numbers.append(int(split_and_stripped_affinity))

    cpu_affinity_range_numbers = set()
    for cpu_affinity_range in cpu_affinity:
        range_min, _, range_max = cpu_affinity_range.partition('-')
        cpu_affinity_range_numbers.update(list(range(int(range_min), int(range_max) + 1)))

    cpu_affinity.extend(
        str(cpu_affinity_number)
        for cpu_affinity_number in cpu_affinity_standalone_numbers
        if cpu_affinity_number not in cpu_affinity_range_numbers
    )

    return ','.join(sorted(cpu_affinity))


def lookup_psr_cpu(value, raw_data_model):
    path_to_psrinfo = raw_paths.UnixSiblingLookup.to_psrinfo
    psrinfo_entries = db.get_related(
        raw_data_model,
        path_to_psrinfo,
    )

    cpu_count = 0
    thread_count = 0
    number_of_cores = None
    cpus = {}

    for psrinfo_entry in psrinfo_entries:
        if psrinfo_entry.line.startswith('x86 (chipid'):
            continue

        virtual_processors_regex = r'The (physical processor|core) has ((?P<number_of_cores>\d{1,2}) cores and )?(?P<number_of_virtual_processors>\d+) virtual processors?.+'
        matches = re.search(virtual_processors_regex, psrinfo_entry.line)
        if matches:
            thread_count += int(matches.group('number_of_virtual_processors'))
            if matches.group('number_of_cores'):
                number_of_cores = int(matches.group('number_of_cores'))

        else:
            cpu_count += 1

            lookup_value = base_validators.make_lookup_key(psrinfo_entry.line)

            try:
                threads_per_core = lookup_regex(
                    lookup_value,
                    raw_data_model,
                    table=lookup_tables.hardware_configurations.PSR_INFO_THREAD_COUNTS,
                )
            except KeyError:
                threads_per_core = 2

            kwargs = base_transformers.lookup_or_empty(
                lookup_value,
                raw_data_model,
                table=lookup_tables.cpu.MODELS,
            )
            if kwargs:
                manufacturer_family_model = f'{kwargs["manufacturer"]}_{kwargs["family"]}_{kwargs["model"]}'
                if manufacturer_family_model not in cpus:
                    cpus[manufacturer_family_model] = kwargs

    cores_per_processor = int(thread_count / cpu_count / threads_per_core)
    if number_of_cores and number_of_cores != cores_per_processor:
        raise exceptions.ValidationError(
            f"The number_of_cores '{number_of_cores}' does not match with the calculated number of cores '{cores_per_processor}'. Please investigate.",
        )

    if len(cpus) <= 1:
        return {
            'physical_machine': {
                'number_of_cpus': cpu_count,
            },
            'cpu': {
                **kwargs,
                'number_of_cores': cores_per_processor,
                'threads_per_core': threads_per_core,
            },
        }
    else:
        raise exceptions.TransformationError(f"Unknown situation for cpus: '{cpus}'")


def lookup_regex(value, raw_data_model, table):
    """Look for the first regex key in the table that finds a match in the value.

    Uses hints to quickly skip checking regexes that are guaranteed not to match.

    """
    for hint, regexes in table.items():
        if hint in value:
            for regex, data in regexes.items():
                if regex.search(value):
                    return base_transformers.clean_lookup_value(data)
    raise KeyError(value)


def count_vcpus_virtual_machine(value, raw_data_model):
    path_to_cpuinfo = raw_paths.UnixSiblingLookup.to_cpuinfo
    cpuinfo_entries = db.get_related(
        raw_data_model,
        path_to_cpuinfo,
    )

    return {
        'number_of_logical_processors': len(cpuinfo_entries),
    }


def related_numa_nodes(value, raw_data_model):
    kwargs = {}
    path_to_numa_nodes = raw_paths.UnixLscpu.to_numa_nodes
    numa_nodes = db.get_related(
        raw_data_model,
        path_to_numa_nodes,
    )

    threads_per_core = int(raw_data_model.threads_per_core) if hasattr(raw_data_model, 'threads_per_core') else None

    for numa_node in numa_nodes:
        if numa_node.cpus.count(',') == 0:
            vcpu_id = transform_vcpu_range_in_list_of_integers(numa_node.cpus)

            index = int(len(vcpu_id) / threads_per_core)
            kwargs[numa_node.node_number] = {
                'core_affinities': vcpu_id[:index],
                'thread_affinities': vcpu_id[index:],
            }
        elif numa_node.cpus.count(',') == 1:
            numa_ranges = numa_node.cpus.split(',')
            cpu_ids = transform_vcpu_range_in_list_of_integers(numa_ranges[0])
            thread_ids = transform_vcpu_range_in_list_of_integers(numa_ranges[1])

            kwargs[numa_node.node_number] = {
                'core_affinities': cpu_ids,
                'thread_affinities': thread_ids,
            }
        elif numa_node.cpus.count(',') > 1:
            numa_ids = numa_node.cpus.split(',')
            index = int(len(numa_ids) / threads_per_core)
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

            kwargs[numa_node.node_number] = {
                'core_affinities': cpu_ids,
                'thread_affinities': thread_ids,
            }

    return {
        **kwargs,
    }


def transform_vcpu_range_in_list_of_integers(range_string):
    id_min, _, id_max = range_string.partition('-')
    if id_max:
        return [int(index) for index in range(int(id_min), int(id_max) + 1)]
    return [int(id_min)]


def determine_number_of_cpus(value, raw_data_model):
    path_to_dmidecode_type_4 = raw_paths.UnixSiblingLookup.to_dmi_type_4
    dmi_type_4_objects = db.get_related(
        raw_data_model,
        path_to_dmidecode_type_4,
    )
    derived_count = len(dmi_type_4_objects)

    if value in (None, ''):
        return {'number_of_cpus': derived_count}

    try:
        reported_count = int(value)
    except (TypeError, ValueError):
        return {'number_of_cpus': derived_count}

    if derived_count != reported_count:
        return {'number_of_cpus': derived_count}

    return base_transformers.make_integer(value, raw_data_model, field_name='number_of_cpus')


def serial_number(value, raw_data_model):
    if value in (None, '', 'Not Available'):
        return {}

    return base_transformers.make_lowercase(
        value,
        raw_data_model,
        field_name='serial_number',
    )
