# %%
from contextlib import suppress
from datetime import timedelta
from typing import NamedTuple

import regex as re

from dateutil import parser

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db

from licensing.metric_functions import count_between_dashed
from raw_data_loading.cpu_queries.lms_cpuq.regexes import OVS_AGENT_END_REGEX, OVS_AGENT_START_REGEX
from shared import raw_paths
from transformations import base_transformers, base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.utils import IGNORED, VALID


def is_dash_or_integer(value, raw_data_model):
    base_validators.is_not_none(value, raw_data_model)

    if value == '-':
        return None

    base_validators.is_integer(value, raw_data_model)


def related_zonename(value, raw_data_model):
    zonename_info = db.get_related(raw_data_model, raw_paths.UnixSiblingLookup.to_zonename)
    if not zonename_info:
        raise ValidationError(
            f'ZoneadmCp record {raw_data_model._id} for zone {raw_data_model.zonename!r} has no related Zonename '
            'record in the same evidence file; check that the source file includes its Zonename output.',
        )


def related_physical_machine(value, raw_data_model):
    """Establish, in case of OVM SPARC, whether the primary LDOM is targeted."""
    path_to_virtinfo = raw_paths.UnixSiblingLookup.to_virtinfo
    virtinfo = db.get_related(
        raw_data_model,
        path_to_virtinfo,
    )
    if virtinfo and virtinfo[0].domain_name != 'primary':
        raise IgnoranceError('Is OVM SPARC, but not a primary domain')


def is_combined_physical_machine_model(value, raw_data_model):
    """Validate related physical machine and check if value contains vendor and model."""
    related_physical_machine(value, raw_data_model)

    vendor_table = lookup_tables.machine_models.PHYSICAL_VENDORS
    model_table = lookup_tables.machine_models.PHYSICAL_MODELS

    base_validators.is_not_none(value, raw_data_model)
    processed_value = base_validators.make_lookup_key(value)

    space_positions = (position for position, character in enumerate(processed_value) if character == ' ')
    for space_position in space_positions:
        vendor_part = processed_value[:space_position].strip()
        model_part = processed_value[space_position:].strip()
        if vendor_part in vendor_table and model_part in model_table:
            if vendor_table[vendor_part] == IGNORED or model_table[model_part] == IGNORED:
                # TODO: wont be reached if either exists and ignored but other is not found
                raise IgnoranceError(f"Value '{processed_value}' is ignored")
            return None

    raise ValidationError(f"Value '{processed_value}' is not found in the lookup tables")


def get_number_of_unique_dmi_decoded_values_type_4_per_evidence_set(raw_data_model):
    return base_validators.get_number_of_unique_values_per_evidence_set(
        raw_data_model,
        (
            'manufacturer',
            'version',
            'current_speed',
            'core_count',
            # 'core_enabled',
            'thread_count',
        ),
        status__in=('Populated, Enabled', 'Populated, Idle', 'Populated, Disabled By BIOS'),
    )


def only_one_combination_of_dmi_type4_decoded_values_unique_per_evidence_set(value, raw_data_model):
    if get_number_of_unique_dmi_decoded_values_type_4_per_evidence_set(raw_data_model) != 1:
        raise ValidationError(
            f'{raw_data_model!r} is not the only combination of dmi type4 decoded values for this evidence set',
        )


def os_release_version_is_in_lookup_table(value, raw_data_model, table, table_name, r, v):
    version = getattr(raw_data_model, v)
    release = getattr(raw_data_model, r)
    if version and release:
        lookup_value = f'{value} {version}.{release}'
    elif release:
        lookup_value = f'{value} {release}'
    else:
        lookup_value = value
    return base_validators.is_in_lookup_table_soft(lookup_value, raw_data_model, table, table_name)


def is_physical(value, raw_data_model, allow_none=False):
    """Validate if a machine is physical based on cpuinfo flags.

    If the flags contain a 'hypervisor' flag the machine is a virtual machine and should be ignored.

    """
    if not allow_none:
        base_validators.is_not_none(value, raw_data_model)
    elif value is None:
        return None

    if 'hypervisor' in value:
        raise IgnoranceError('Flags indicate this is a virtual machine')


def related_dmidecode_type_1_indicates_physical(value, raw_data_model):
    """Validate if a machine is physical based on DMI decode type 1 manufacturer.

    If the manufacturer indicates the machine is a virtual or cloud machine it should be ignored.

    """
    path_to_type_1 = raw_paths.UnixSiblingLookup.to_dmi_type_1

    results = db.get_related(
        raw_data_model,
        path_to_type_1,
        product_name__ne=None,
        manufacturer__ne=None,
    )

    for result in results:
        base_validators.lookup_machine_model_and_vendor(
            result.product_name,
            result,
            vendor_attribute='manufacturer',
            table_type='physical',
        )
        return None

    raise IgnoranceError('There is no related DMI Type 1 entry')


def related_dmidecode_type_1_indicates_virtual(value, raw_data_model):
    """Validate if a machine is virtual based on DMI decode type 1 manufacturer.

    If the manufacturer indicates the machine is a virtual or cloud machine it should be ignored.

    """
    path_to_type_1 = raw_paths.UnixSiblingLookup.to_dmi_type_1

    results = db.get_related(
        raw_data_model,
        path_to_type_1,
        product_name__ne=None,
        manufacturer__ne=None,
    )

    for result in results:
        base_validators.lookup_machine_model_and_vendor(
            result.product_name,
            result,
            vendor_attribute='manufacturer',
            table_type='virtual',
        )
        return None

    raise IgnoranceError('There is no related DMI Type 1 entry')


def contained_capped_cpus(value, raw_data_model):
    path_to_capped_cpus = raw_paths.UnixZonecfg.to_capped_cpu
    capped_cpus = db.get_related(raw_data_model, path_to_capped_cpus)

    path_to_dedicated_cpus = raw_paths.UnixZonecfg.to_dedicated_cpu
    dedicated_cpus = db.get_related(raw_data_model, path_to_dedicated_cpus)

    if capped_cpus:
        base_validators.is_float(capped_cpus[0].ncpus, raw_data_model)

    if dedicated_cpus:
        if dedicated_cpus[0].ncpus:
            if '-' in dedicated_cpus[0].ncpus:
                ncpu = max(dedicated_cpus[0].ncpus.split('-'), key=int)
                base_validators.is_integer(ncpu, raw_data_model)
            elif dedicated_cpus[0].ncpus == 'not specified' and dedicated_cpus[0].cores:
                cpus = dedicated_cpus[0].cores
                for cpu in cpus:
                    base_validators.is_integer(cpu.strip(), raw_data_model)
            else:
                base_validators.is_integer(dedicated_cpus[0].ncpus, raw_data_model)
        if dedicated_cpus[0].cores:
            cpus = dedicated_cpus[0].cores
            for cpu in cpus:
                if '-' in cpu:
                    split_cpu_items = cpu.split('-')
                    cpu = str(int(split_cpu_items[-1]) - int(split_cpu_items[0]) + 1)
                    base_validators.is_integer(cpu, raw_data_model)
                else:
                    base_validators.is_integer(cpu.strip(), raw_data_model)
        if dedicated_cpus[0].cpus or dedicated_cpus[0].sockets:
            raise ValidationError(
                "Currently unknown how to handle dedicated_cpus's cpus or sockets attribute, please investigate.",
            )
        else:
            raise ValidationError(f"Object '{dedicated_cpus[0]}' could not be parsed.")


def ps_command_executable(value, raw_data_model):
    """Validate if the running processes are in the lookup tables."""
    command_path, _, _ = value.partition(' ')

    # validate the executable path
    base_validators.is_in_lookup_or_partial(
        command_path,
        raw_data_model,
        table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
        partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
        table_name='fmw.installation_paths.INSTALLATION_PATHS',
        partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
    )


def ps_command_arguments(value, raw_data_model):
    """Validate if the running processes and their arguments are in the lookup tables."""
    messages = set()
    command_path, _, arguments = value.partition(' ')

    # first validate the executable path
    try:
        base_validators.is_in_lookup_or_partial(
            command_path,
            raw_data_model,
            table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
            partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
            table_name='fmw.installation_paths.INSTALLATION_PATHS',
            partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
        )
    except ValidationError:
        raise ValidationError(f"Command executable '{command_path}' not found in lookup tables.")

    # then validate the arguments
    for argument in arguments.split(' '):
        if '=' in argument:
            argument_key, _, argument_value = argument.partition('=')
            try:
                base_validators.is_in_lookup_table(
                    argument_key,
                    raw_data_model,
                    lookup_tables.fmw.argument_keys.ARGUMENT_KEYS,
                    'fmw.argument_keys.ARGUMENT_KEYS',
                )
            except ValidationError as error:
                messages.add(str(error))
            else:
                # If found, actually perform the lookup to check if the argument value needs to be looked up
                result = base_transformers.lookup(
                    argument_key,
                    raw_data_model,
                    lookup_tables.fmw.argument_keys.ARGUMENT_KEYS,
                )
                if result != VALID and 'argument_value_lookup' in result:
                    try:
                        if result['argument_value_lookup'] == 'fmw.installation_paths.INSTALLATION_PATHS':
                            validation_message = base_validators.is_in_lookup_or_partial(
                                argument_value,
                                raw_data_model,
                                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                                table_name='fmw.installation_paths.INSTALLATION_PATHS',
                                partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                            )
                            if validation_message:
                                messages.update(validation_message)
                        else:
                            base_validators.is_in_lookup_table(
                                argument_value,
                                raw_data_model,
                                lookup_tables.lookup_table_lookup[result['argument_value_lookup']],
                                result['argument_value_lookup'],
                            )
                    except ValidationError as error:
                        messages.add(str(error))
        else:
            try:
                # Handle standalone arguments
                validation_message = base_validators.is_in_lookup_or_partial(
                    argument,
                    raw_data_model,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                    table_name='fmw.installation_paths.INSTALLATION_PATHS',
                    partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                )
                if validation_message:
                    messages.update(validation_message)

            except ValidationError as error:
                messages.add(str(error))

    return messages


def ovm_release(value, raw_data_model, table):
    """OVM for x86 operating system requirement is a linux kernel."""
    lookup_value = f'Linux {value}'
    return base_validators.is_in_lookup_table_soft(lookup_value, raw_data_model, table)


def cpu_affinity_vmcfg(value, raw_data_model):
    if value is None:
        return None

    if '-' in value:
        pass
    elif ',' in value:
        pass
    else:
        try:
            base_validators.is_integer(value, raw_data_model)
        except ValidationError:
            raise ValidationError(
                f'{raw_data_model._id} does not have a range or comma separated list of cpus. Please check the value.',
            )


def related_constraints(value, raw_data_model):
    path_to_constraints = raw_paths.UnixLdmListOResgmt.to_constraint
    constraint_result = db.get_related(
        raw_data_model,
        path_to_constraints,
        max_cores__notin=(None, 'unlimited'),
    )
    if constraint_result:
        base_validators.is_integer(constraint_result[0].max_cores, raw_data_model)


def lpar_machine_attributes(value, raw_data_model):
    path_to_lparstat = raw_paths.UnixSiblingLookup.to_lparstat_iw
    try:
        lparstat_info = db.get_related(raw_data_model, path_to_lparstat)[0]
    except IndexError:
        return None

    try:
        base_validators.is_integer(lparstat_info.maximum_physical_cpus_in_system, raw_data_model)
    except ValidationError:
        raise ValidationError(
            f'The maximum physical cpus in system for lparstat {lparstat_info.maximum_physical_cpus_in_system} can not be parsed as integer',
        )

    try:
        base_validators.is_integer(lparstat_info.active_physical_cpus_in_system, raw_data_model)
    except ValidationError:
        raise ValidationError(
            f'The active physical cpus in system for lparstat {lparstat_info.active_physical_cpus_in_system} can not be parsed as integer',
        )


def contains_ora_pmon(value, raw_data_model):
    if 'ora_pmon_' not in value:
        raise ValidationError(f'"{value}" does not contain "ora_pmon_"')


def primary_ldom_machine_attributes(value, raw_data_model):
    path_to_ldm_list = raw_paths.UnixSiblingLookup.to_ldm_list
    ldm_list_info = db.get_related(raw_data_model, path_to_ldm_list)
    for ldom in ldm_list_info:
        try:
            base_validators.is_integer(ldom.vcpu, raw_data_model)
        except ValidationError:
            raise ValidationError(f'The vcpu count {ldom.vcpu} can not be parsed as integer')

    path_to_psrinfo = raw_paths.UnixSiblingLookup.to_psrinfo
    psrinfo_info = db.get_related(
        raw_data_model,
        path_to_psrinfo,
        line__like='%physical processor%',
    )
    psrinfo_set = set({psrinfo.line.partition('(')[0] for psrinfo in psrinfo_info})
    if len(psrinfo_set) > 1:
        raise ValidationError(
            f'There are different related processor configurations in the psrinfo section ({psrinfo_set}) for {raw_data_model._id}.',
        )

    for psrinfo in psrinfo_info:
        try:
            matches = re.search(r'The physical processor has (\d+) cores and (\d+) virtual processors.+', psrinfo.line)
            try:
                base_validators.is_integer(matches.group(1), raw_data_model)
            except ValidationError:
                raise ValidationError(f'The physical processor count {matches.group(1)} can not be parsed as integer')

            try:
                base_validators.is_integer(matches.group(2), raw_data_model)
            except ValidationError:
                raise ValidationError(f'The virtual processor count {matches.group(2)} can not be parsed as integer')
        except AttributeError:
            matches = re.search(r'The physical processor has (\d+) virtual processors.+', psrinfo.line)
            try:
                base_validators.is_integer(matches.group(1), raw_data_model)
            except ValidationError:
                raise ValidationError(f'The virtual processor count {matches.group(1)} can not be parsed as integer')


def parse_alternative_datetime(value):
    tzinfos = {
        'EST': -5 * 3600,
        'EDT': -4 * 3600,
    }
    try:
        return parser.parse(value, tzinfos=tzinfos)
    except ValueError:
        raise ValidationError(f"The string '{value}' could not be parsed as datetime.")


def is_alternative_datetime(value, raw_data_model):
    base_validators.is_not_none(value, raw_data_model)
    parse_alternative_datetime(value)


def get_related_migration(value, raw_data_model):
    time = parse_alternative_datetime(raw_data_model.date_time)
    path_to_related_migration = raw_paths.UnixSiblingLookup.to_errpt

    if value == 'CLIENT_PMIG_STARTED':
        related_migrations = db.get_related(
            raw_data_model,
            path_to_related_migration,
            label='CLIENT_PMIG_DONE',
        )
        for migration in related_migrations:
            related_time = parse_alternative_datetime(migration.date_time)
            time_delta = related_time - time
            if time_delta < timedelta(minutes=1):
                return None
    elif value == 'CLIENT_PMIG_DONE':
        related_migrations = db.get_related(
            raw_data_model,
            path_to_related_migration,
            label='CLIENT_PMIG_STARTED',
        )
        for migration in related_migrations:
            related_time = parse_alternative_datetime(migration.date_time)
            time_delta = time - related_time
            if time_delta < timedelta(minutes=1):
                return None
    else:
        raise ValidationError(f"Label '{value}' is unknown.")

    raise ValidationError(
        f"No matching migration was found for sequence number '{raw_data_model.sequence_number}' on date '{time}'.",
    )


def ovs_agent_log_line(value, raw_data_model):
    """First evaluate if the 'value' we get is a start line or end line.

    Dependent on which applies try and find the corresponding end or start line. PID difference of 50 is allowed
    between start and end line. If no corresponding line is found, a validation error is raised.

    """
    start_found = False
    end_found = False

    start_line = re.search(OVS_AGENT_START_REGEX, value)
    end_line = re.search(OVS_AGENT_END_REGEX, value)

    if start_line:
        start_found = True
    elif end_line:
        end_found = True
        if end_line.group(2) != end_line.group(4):
            raise ValidationError(
                f'The PID number on the same end-line is not the same: {end_line.group(2)} and {end_line.group(4)}',
            )
    else:
        if 'set_vm_config' in value or 'create_vm' in value:
            raise IgnoranceError('This is not a migration call.')
        else:
            raise ValidationError(f'Line {value} did not match the regexes and thus has not been recognized.')

    path_to_ovs_agent_log_lines = raw_paths.UnixSiblingLookup.to_ovs_agent_log
    ovs_agent_log_lines_from_same_source = db.get_related(raw_data_model, path_to_ovs_agent_log_lines)

    # the + and - in the ranges below need to be tweaked based on what we see in practice
    for ovs_agent_log_line in ovs_agent_log_lines_from_same_source:
        if start_found:
            end_line = re.search(OVS_AGENT_END_REGEX, ovs_agent_log_line.line)
            if end_line and int(end_line.group(2)) in range(int(start_line.group(2)), int(start_line.group(2)) + 50):
                break
        if end_found:
            start_line = re.search(OVS_AGENT_START_REGEX, ovs_agent_log_line.line)
            if start_line and int(start_line.group(2)) in range(int(end_line.group(2)) - 50, int(end_line.group(2))):
                break

    if not end_line or not start_line:
        raise ValidationError(f'No matching line found for {raw_data_model._id}.')
    elif end_line.group(5) != '0' and end_line.group(6).strip() == '':
        raise ValidationError(f'No output error message for a raised error from {raw_data_model._id}.')
    elif end_line.group(6).strip() != '':
        try:
            base_validators.is_in_lookup_table(
                end_line.group(6).strip(),
                raw_data_model,
                table=lookup_tables.vm_migration.OVM_X86_MIGRATION_OUTPUT,
                table_name='vm_migration.OVM_X86_MIGRATION_OUTPUT',
            )
        except ValidationError:
            base_validators.is_in_lookup_table_regex(
                end_line.group(6).strip(),
                raw_data_model,
                table=lookup_tables.vm_migration.OVM_X86_MIGRATION_OUTPUT,
                table_name='vm_migration.OVM_X86_MIGRATION_OUTPUT',
            )

    base_validators.is_alphanumeric(start_line.group(4), raw_data_model)
    base_validators.is_alphanumeric(start_line.group(5), raw_data_model)
    base_validators.host_name(start_line.group(6), raw_data_model)


def pool_member_ip_list(value, raw_data_model):
    for ip in value:
        base_validators.host_name(ip, raw_data_model)


def setboot_information(value, raw_data_model):
    path_to_getconf = raw_paths.UnixSiblingLookup.to_getconf

    try:
        getconf_info = db.get_one_related(raw_data_model, path_to_getconf)
    except ObjectDoesNotExist:
        raise IgnoranceError('Could not identify whether this machine is virtual or physical.')

    if 'Integrity Virtual' in getconf_info.machine_model:
        raise IgnoranceError('This machine is virtual.')


def machinfo_related_cpu_v31(value, raw_data_model):
    messages = set()

    path_to_cpu = raw_paths.UnixMachinfo.to_cpu
    cpu_info = db.get_one_related(raw_data_model, path_to_cpu)

    processor_speed = cpu_info.cpu.rpartition('(')[2].rpartition(',')[0].removesuffix(' GHz')

    cpu_value = cpu_info.cpu.partition(' ')[2] if cpu_info.cpu.partition(' ')[0].isdigit() else cpu_info.cpu

    messages.update(
        base_validators.is_in_lookup_table_soft(
            cpu_value,
            raw_data_model,
            table=lookup_tables.cpu.MODELS,
            table_name='cpu.MODELS',
        ),
    )
    base_validators.is_processor_speed(processor_speed, raw_data_model)
    base_validators.is_integer(cpu_info.active_processor_cores_count, raw_data_model, allow_none=True)
    base_validators.is_integer(cpu_info.active_processor_sockets_count, raw_data_model, allow_none=True)
    base_validators.is_integer(cpu_info.active_processor_logical_processor_count, raw_data_model, allow_none=True)

    return messages


def machinfo_related_cpu_v23(value, raw_data_model):
    messages = set()

    path_to_cpu = raw_paths.UnixMachinfo.to_cpu
    cpu_info = db.get_one_related(raw_data_model, path_to_cpu)

    base_validators.is_processor_speed(cpu_info.cpu_info_clockspeed, raw_data_model)
    base_validators.is_integer(cpu_info.cpu_info_numberofenabledcpus, raw_data_model, allow_none=True)
    base_validators.is_integer(cpu_info.cpu_info_numberofenabledsockets, raw_data_model, allow_none=True)
    base_validators.is_integer(cpu_info.cpu_info_corespersocket, raw_data_model, allow_none=True)

    if cpu_info.cpu_info_processorfamily:
        cpu_model = cpu_info.cpu_info_processorfamily.split('   ')[1]
        messages.update(
            base_validators.is_in_lookup_table_soft(
                cpu_model,
                raw_data_model,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
        )

        try:
            path_to_l3_cache = raw_paths.UnixMachinfo.to_cache_info_l3_unified
            l3_cache = db.get_one_related(raw_data_model, path_to_l3_cache)
            bus_speed = cpu_info.cpu_info_busspeed or cpu_info.bus_in_mt_per_s

            Key = NamedTuple('key', ['model_family', 'speed', 'l3_cache', 'bus_speed'])
            key = Key(
                base_validators.make_lookup_key(cpu_model),
                base_validators.make_lookup_key(cpu_info.cpu_info_clockspeed),
                base_validators.make_lookup_key(l3_cache.size),
                base_validators.make_lookup_key(bus_speed),
            )
            try:
                base_transformers.perform_tuple_lookup(key, table=lookup_tables.hp_ux.CONFIGURATIONS)
            except KeyError:
                raise ValidationError(
                    f"Tuple {base_validators.tuple_string(key)} is not found in the 'hp_ux.CONFIGURATIONS' lookup table",
                )
        except ObjectDoesNotExist:
            pass
    return messages


def parstatus_model_lookup_if_not_na(value, raw_data_model):
    if value != 'N/A':
        base_validators.is_in_lookup_table(
            value,
            raw_data_model,
            table=lookup_tables.machine_models.PHYSICAL_MODELS,
            table_name='machine_models.PHYSICAL_MODELS',
        )


def parstatus_related_partition_cell_blade(value, raw_data_model):
    path_to_partition = raw_paths.UnixSiblingLookup.to_parstatus_partition
    path_to_cell = raw_paths.UnixSiblingLookup.to_parstatus_cell
    path_to_blade = raw_paths.UnixSiblingLookup.to_parstatus_blade

    partition_info = db.get_related_iter(raw_data_model, path_to_partition)
    cell_info = db.get_related(raw_data_model, path_to_cell)
    blade_info = db.get_related(raw_data_model, path_to_blade)

    for partition in partition_info:
        base_validators.is_integer(partition.par_num, raw_data_model)

    parstatus_check_cell_blade(raw_data_model, cell_info, 'actual_usage', 'cpu_ok_deconf_max')
    parstatus_check_cell_blade(raw_data_model, blade_info, 'usage_status', 'cpu_ok_indicted_deconf_max')


def parstatus_check_cell_blade(raw_data_model, object_list, active_attribute, cpu_ok_max_attribute):
    for item in object_list:
        if 'Active' not in getattr(item, active_attribute):
            continue
        else:
            cpu_ok = getattr(item, cpu_ok_max_attribute).split('/')[0]
            cpu_max = getattr(item, cpu_ok_max_attribute).split('/')[0]

            base_validators.is_integer(item.par_num, raw_data_model)
            base_validators.is_integer(cpu_ok, raw_data_model)
            base_validators.is_integer(cpu_max, raw_data_model)


def obtain_correct_npar_for_vpars(value, raw_data_model):
    path_to_partition = raw_paths.UnixSiblingLookup.to_parstatus_partition
    partition_info = db.get_related_iter(raw_data_model, path_to_partition)

    if len(partition_info) > 1:
        path_to_icapstatus_vpartition_resource_summary = (
            raw_paths.UnixSiblingLookup.to_icapstatus_vpartition_resource_summary
        )
        icapstatus_vpartition_resource_summary = db.get_related(
            raw_data_model,
            path_to_icapstatus_vpartition_resource_summary,
        )

        path_to_uname = raw_paths.UnixSiblingLookup.to_uname
        uname_info = db.get_one_related(raw_data_model, path_to_uname)

        if icapstatus_vpartition_resource_summary:
            for icapstatus in icapstatus_vpartition_resource_summary:
                if uname_info.n.lower() == icapstatus.vpar_name.lower():
                    base_validators.is_integer(icapstatus.npar_id, raw_data_model)
                    return None

            raise ValidationError(f"No nPar ID found for '{uname_info.n}' in icapstatus information.")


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
        if len(local_vpartition_status) == 1:
            base_validators.is_integer(local_vpartition_status[0].number_of_active_assigned_cores, raw_data_model)
        elif len(local_vpartition_status) > 1:
            raise ValidationError(
                'Actual active cores in Allocation of Instant Capacity Resources among the nPartitions section does not match the Local nPartition Status.',
            )

        base_validators.is_integer(local_npartition_status[0].number_of_active_cores, raw_data_model)
        if 'number_of_intended_active_cores' in local_npartition_status[0]:
            base_validators.is_integer(local_npartition_status[0].number_of_intended_active_cores, raw_data_model)
        else:
            base_validators.is_integer(local_npartition_status[0].total_number_of_configured_cores, raw_data_model)

        allocation_icap_resources_among_npar = db.get_related(
            raw_data_model,
            path_to_allocation_icap_resources_among_npar,
        )
        for allocated_icap_resource in allocation_icap_resources_among_npar:
            if allocated_icap_resource.npar_id != 'N/A':
                base_validators.is_integer(allocated_icap_resource.npar_id, raw_data_model)
                base_validators.is_integer(allocated_icap_resource.actual_active_cores, raw_data_model)

                if allocated_icap_resource.actual_active_cores != local_npartition_status[0].number_of_active_cores:
                    raise ValidationError(
                        'Actual active cores in Allocation of Instant Capacity Resources among the nPartitions section does not match the Local nPartition Status.',
                    )
        npar_ids = [
            allocated_icap_resource.npar_id
            for allocated_icap_resource in allocation_icap_resources_among_npar
            if allocated_icap_resource.npar_id != 'N/A'
        ]
        if len(npar_ids) > 1:
            raise ValidationError(
                f'More nPars found than expected for machine {uname_info.n} in the allocated icap resource section.',
            )
    elif len(local_npartition_status) > 1:
        raise ValidationError(
            f'More local nPartition statuses found than expected for machine {uname_info.n} in the local npartition status section.',
        )
    else:
        npartition_resource_summary = db.get_related(raw_data_model, path_to_npar_resource_summary)
        if not npartition_resource_summary:
            raise ValidationError(f'No nPar/vPar information from icapstatus for machine {uname_info.n}.')

        for npartition_resource in npartition_resource_summary:
            base_validators.is_integer(npartition_resource.cores_actual_active, raw_data_model)
            base_validators.is_integer(npartition_resource.cores_intended_active, raw_data_model)
            base_validators.is_integer(npartition_resource.npar_id, raw_data_model)
        npar_ids_npartition_resource = {
            npartition_resource.npar_id for npartition_resource in npartition_resource_summary
        }

        vpartition_resource_summary = db.get_related(raw_data_model, path_to_vpar_resource_summary)
        vpar_names = []
        for vpartition_resource in vpartition_resource_summary:
            base_validators.is_integer(vpartition_resource.vpar_id, raw_data_model)
            base_validators.is_integer(vpartition_resource.npar_id, raw_data_model)
            base_validators.is_integer(vpartition_resource.cores_actual_active, raw_data_model)
            vpar_names.append(vpartition_resource.vpar_name)
            if uname_info.n == vpartition_resource.vpar_name:
                npar_id = vpartition_resource.npar_id
        vpar_ids_npartition_resource = {
            vpartition_resource.npar_id for vpartition_resource in vpartition_resource_summary
        }

        if vpar_ids_npartition_resource.difference(npar_ids_npartition_resource):
            raise ValidationError(
                f'vPars are proven on different nPars than indicated by icapstatus for machine {uname_info.n}.',
            )
        elif uname_info.n not in vpar_names and len(vpar_names) > 0:
            raise ValidationError(f'Machine {uname_info.n} can not be matched in the vPartition resource summary.')

        parstatus_partitions = db.get_related_iter(raw_data_model, path_to_parstatus_partition)
        partition_numbers = [parstatus_partition.par_num for parstatus_partition in parstatus_partitions]
        if npar_id not in partition_numbers:
            raise ValidationError(
                f'Machine {uname_info.n} nPar id can not be matched in the Parstatus Partitions section.',
            )


def is_alphanumeric_including_dots(value, raw_data_model):
    try:
        for sub_value in value.split('.'):
            base_validators.is_alphanumeric(sub_value, raw_data_model)
    except ValidationError:
        raise ValidationError(f'Value: {value} is not exclusively an alphabetic, numeric, and dots combination')


def poolname(value, raw_data_model):
    if value not in [None, 'None', '']:
        base_validators.host_name(value, raw_data_model)


def identify_if_ldom(value, raw_data_model):
    path_to_virtinfo = raw_paths.UnixSiblingLookup.to_virtinfo

    with suppress(ObjectDoesNotExist):
        db.get_one_related(raw_data_model, path_to_virtinfo, domain_name__ne='Primary')
        raise IgnoranceError('This machine is not directly located on the physical hardware.')


def related_vpars(value, raw_data_model):
    path_to_all_vpars = raw_paths.UnixSiblingLookup.to_vparstatus_virtual_partition_resource_summary
    vpars_information = db.get_related_iter(raw_data_model, path_to_all_vpars, cpu_max__ne=None)

    for vpar in vpars_information:
        base_validators.host_name(vpar.virtual_partition_name, raw_data_model)
        base_validators.is_integer(vpar.virtual_partition_num, raw_data_model, allow_none=True)


def related_virsh_cpu(value, raw_data_model):
    path_to_virsh_cpu = raw_paths.UnixVirsh.to_cpu

    virsh_cpus = db.get_related_iter(raw_data_model, path_to_virsh_cpu)
    if not virsh_cpus:
        raise ValidationError(f"There are no related CPUs for Oracle Linux KVM Virtual machine '{raw_data_model}'.")

    unique_affinity = {cpu.cpu_affinity for cpu in virsh_cpus}
    if len(unique_affinity) == 0:
        raise ValidationError(f"There are no cpu affinities related to virtual machine '{raw_data_model}'")

    base_validators.is_not_none(next(iter(unique_affinity)), raw_data_model)


def is_not_ldom(value, raw_data_model):
    path_to_virtinfo = raw_paths.UnixSiblingLookup.to_virtinfo
    virtinfo_entry = db.get_related(raw_data_model, path_to_virtinfo)
    if virtinfo_entry:
        raise IgnoranceError('This SunOS machine has LDOMs.')


def is_physical_machine(value, raw_data_model):
    path_to_prtdiag = raw_paths.UnixSiblingLookup.to_prtdiag
    prtdiag_entry = db.get_related(raw_data_model, path_to_prtdiag)

    if prtdiag_entry:
        is_combined_physical_machine_model(prtdiag_entry[0].system_configuration, raw_data_model)
    else:
        raise IgnoranceError('Unknown hardware details for this machine.')


def lookup_psr_cpu(value, raw_data_model):
    messages = set()
    is_not_ldom(value, raw_data_model)

    path_to_psrinfo = raw_paths.UnixSiblingLookup.to_psrinfo
    psrinfo_entries = db.get_related(
        raw_data_model,
        path_to_psrinfo,
    )

    for psrinfo_entry in psrinfo_entries:
        if psrinfo_entry.line.startswith('x86 (chipid'):
            continue

        matches = re.search(
            r'The (physical processor|core) has ((?P<number_of_cores>\d{1,2}) cores and )?(?P<number_of_virtual_processors>\d+) virtual processors?.+',
            psrinfo_entry.line,
        )
        if matches:
            try:
                base_validators.is_integer(matches.group('number_of_virtual_processors'), raw_data_model)
            except ValidationError:
                raise ValidationError(
                    f'The number_of_virtual_processors count {matches.group("number_of_virtual_processors")} can not be parsed as integer',
                )
            if matches.group('number_of_cores'):
                try:
                    base_validators.is_integer(matches.group('number_of_cores'), raw_data_model)
                except ValidationError:
                    raise ValidationError(
                        f'The number_of_cores count {matches.group("number_of_cores")} can not be parsed as integer',
                    )

        else:
            lookup_value = base_validators.make_lookup_key(psrinfo_entry.line)

            cpu_match = re.search(r'Intel.+@ \d.\d+GHz|(Ultra)?SPARC((?! \().)+', psrinfo_entry.line)
            if cpu_match:
                message = base_validators.is_in_lookup_table_soft(
                    psrinfo_entry.line,
                    raw_data_model,
                    table=lookup_tables.cpu.MODELS,
                    table_name='cpu.MODELS',
                )
                if message:
                    messages.update(message)
            else:
                raise ValidationError(f"Unknown variant of psrinfo: '{psrinfo_entry}'")

            regex_lookup_result, _regex_pattern = base_validators.is_in_regex_table(
                lookup_value,
                table=lookup_tables.hardware_configurations.PSR_INFO_THREAD_COUNTS,
            )
            if regex_lookup_result is None:
                message = (
                    f"Value '{lookup_value}' could not be matched with any of the regexes in table 'lookup_tables.hardware_configurations.PSR_INFO_THREAD_COUNTS'",
                )
                messages.update(message)

    return messages


def related_numa_nodes(value, raw_data_model):
    path_to_numa_nodes = raw_paths.UnixLscpu.to_numa_nodes
    numa_nodes = db.get_related(
        raw_data_model,
        path_to_numa_nodes,
    )

    threads_per_core = int(raw_data_model.threads_per_core) if hasattr(raw_data_model, 'threads_per_core') else None

    for numa_node in numa_nodes:
        if numa_node.cpus.count(',') == 0:
            try:
                numa_vcpus = count_between_dashed(numa_node.cpus)
            except ValueError:
                raise ValidationError(
                    f"non-integer value found in NUMA CPU range '{numa_node.cpus}'.",
                )

            if not threads_per_core:
                raise ValidationError(
                    f"Unable to validate threads per core for '{raw_data_model._id}'",
                )
            if threads_per_core and numa_vcpus % threads_per_core != 0:
                raise ValidationError(
                    f"The number of vCPUs for NUMA CPU range '{numa_node.cpus}' divided by the number of threads per core '{threads_per_core}' is not an integer value. Please investigate. ",
                )
        elif numa_node.cpus.count(',') == 1:
            numa_ranges = numa_node.cpus.split(',')
            try:
                if count_between_dashed(numa_ranges[0]) != count_between_dashed(numa_ranges[1]):
                    raise ValidationError(
                        f"NUMA ranges '{numa_ranges[0]}' and '{numa_ranges[1]}' have different range lengths. Please investigate this scenario.",
                    )
            except ValueError:
                raise ValidationError(
                    f"non-integer value found in NUMA CPU range '{numa_ranges[0]}' or '{numa_ranges[1]}'.",
                )
        elif numa_node.cpus.count(',') > 1:
            numa_ids = numa_node.cpus.split(',')
            for numa_id in numa_ids:
                if not numa_id.isdigit():
                    raise ValidationError(
                        f"Value '{numa_id}' in NUMA CPU range '{numa_node.cpus}' is not an integer.",
                    )
            if threads_per_core and len(numa_ids) % threads_per_core != 0:
                raise ValidationError(
                    f"The number of vCPUs for NUMA CPU range '{numa_node.cpus}' divided by the number of threads per core '{threads_per_core}' is not an integer value. Please investigate. ",
                )
