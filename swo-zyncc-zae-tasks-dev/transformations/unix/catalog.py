# %%
from functools import partial

from zae_data_models import infrastructure, relations, tangible, unix

from shared import raw_paths
from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.unix import loaders, transformers, validators

TRANSFORMATIONS = [
    # Hardware Infrastructure from CPU Queries
    {
        'name': 'AbstractMachine (without known OS) from Uname',
        'model_class': unix.Uname,
        'validators': {
            'n': base_validators.host_name,
        },
        'transformers': {
            'n': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine and OS SoftwareComponent from Uname',
        'model_class': unix.Uname,
        'filters': {
            's__ne': None,
        },
        'validators': {
            'n': base_validators.host_name,
            's': partial(
                validators.os_release_version_is_in_lookup_table,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
                r='r',
                v='v',
            ),
        },
        'transformers': {
            's': partial(
                transformers.lookup_os_release_version,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                r='r',
                v='v',
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    {
        'name': 'PhysicalMachine from DmiType1DecodedValues',
        'model_class': unix.DmiType1DecodedValues,
        'filters': {
            'uuid': None,
        },
        'validators': {
            'product_name': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
        },
        'transformers': {
            'product_name': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
        },
        'loader': loaders.store_abstract_machine_ghost_on_physical_machine,
    },
    {
        'name': 'VirtualConfiguration from DmiType1DecodedValues',
        'model_class': unix.DmiType1DecodedValues,
        'filters': {
            'uuid': None,
        },
        'validators': {
            'product_name': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
        },
        'transformers': {
            'product_name': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
        },
        'loader': loaders.dmidecode_type_1_virtual_information,
    },
    {
        'name': 'CloudConfiguration from DmiType1DecodedValues',
        'model_class': unix.DmiType1DecodedValues,
        'filters': {
            'uuid': None,
        },
        'validators': {
            'product_name': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
        },
        'transformers': {
            'product_name': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
        },
        'loader': loaders.dmidecode_type_1_cloud_information,
    },
    {
        'name': 'AbstractMachine from DmiType1DecodedValues that can not be linked to physical, virtual or cloud',
        'model_class': unix.DmiType1DecodedValues,
        'filters': {
            'uuid': None,
        },
        'validators': {
            'product_name': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
            ),
        },
        'transformers': {
            'product_name': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
            ),
        },
        'loader': loaders.dmidecode_type_1_unknown_information,
    },
    {
        'name': 'AbstractMachine from DmiType1DecodedValues that only contains UUID',
        'model_class': unix.DmiType1DecodedValues,
        'filters': {
            'product_name': None,
            'manufacturer': None,
            'uuid__ne': None,
        },
        'validators': {
            'uuid': base_validators.is_uuid,
        },
        'transformers': {
            'uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=False),
        },
        'loader': loaders.dmidecode_type_1_only_uuid,
    },
    {
        'name': 'Cpu from DmiType4DecodedValues',
        'model_class': unix.DmiType4DecodedValues,
        'filters': {
            'status__ne': 'Unpopulated',
        },
        'validators': {
            '_id': validators.related_dmidecode_type_1_indicates_physical,
            'status': partial(base_validators.is_one_of, values=lookup_tables.cpu.SOCKET_STATUS),
            'core_count': partial(base_validators.is_integer, allow_none=True),
            'core_enabled': partial(base_validators.is_integer, allow_none=True),
            'thread_count': partial(base_validators.is_integer, allow_none=True),
            'current_speed': base_validators.is_processor_speed,
            # version, manufacturer and current_speed are checked in combination if they are in the lookup table in
            # this next validator
            'manufacturer': partial(
                base_validators.is_in_lookup_table_tuple_soft,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('version', 'manufacturer'),
                table_name='cpu.MODELS_MANUFACTURERS',
            ),
            'version': validators.only_one_combination_of_dmi_type4_decoded_values_unique_per_evidence_set,
        },
        'transformers': {
            'current_speed': base_transformers.processor_speed,
            # These keys are just dummy keys; they are not used, but must be valid
            'version': partial(base_transformers.count_records_in_same_evidence_set, field_name='number_of_sockets'),
            'status': partial(
                base_transformers.count_records_in_same_evidence_set,
                field_name='number_of_cpus',
                status__in=('Populated, Enabled', 'Populated, Idle', 'Populated, Disabled By BIOS'),
            ),
            'manufacturer': partial(
                base_transformers.lookup_tuple_or_empty,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('version', 'manufacturer'),
            ),
            'core_count': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'core_enabled': partial(base_transformers.make_integer, field_name='enabled_cores', allow_none=True),
            'thread_count': partial(base_transformers.make_integer, field_name='thread_count', allow_none=True),
        },
        'loader': loaders.store_dmi_type4_decode_information,
    },
    {
        'name': 'Cpu from Cpuinfo',
        'model_class': unix.Cpuinfo,
        'validators': {
            '_id': validators.related_dmidecode_type_1_indicates_physical,
            'flags': validators.is_physical,
            'physical_id': base_validators.is_integer,
            'cpu_mhz': base_validators.is_processor_speed,
            # Multiple fields are used in the validator
            'vendor_id': partial(
                base_validators.is_in_lookup_table_tuple_soft,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('model_name', 'vendor_id'),
                table_name='cpu.MODELS_MANUFACTURERS',
            ),
            'model_name': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('model_name', 'vendor_id'),
            ),
        },
        'transformers': {
            'cpu_mhz': base_transformers.processor_speed,
            # Dummy field names, must be valid
            'physical_id': partial(
                base_transformers.count_distinct_values_in_same_evidence_set,
                field_name='number_of_cpus',
                fields=['physical_id'],
            ),
            'vendor_id': partial(
                base_transformers.lookup_tuple_or_empty,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('model_name', 'vendor_id'),
            ),
        },
        'loader': loaders.store_cpuinfo,
    },
    {
        'name': 'Virtual machine AbstractMachine from Cpuinfo',
        'model_class': unix.Cpuinfo,
        'validators': {
            '_id': validators.related_dmidecode_type_1_indicates_virtual,
        },
        'transformers': {
            '_id': transformers.count_vcpus_virtual_machine,
        },
        'loader': loaders.store_cpuinfo_virtual,
    },
    {
        'name': 'SoftwareComponent and ghost AbstractMachine from OracleRelease',
        'model_class': unix.OracleRelease,
        'validators': {
            'release': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'release': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.store_oracle_release,
    },
    {
        'name': 'Cpu, PhysicalMachine and AbstractMachine from Lscpu',
        'model_class': unix.Lscpu,
        'validators': {
            '_id': validators.related_dmidecode_type_1_indicates_physical,
            'vendor_id': partial(
                base_validators.is_in_lookup_table_tuple_soft,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('model_name', 'vendor_id'),
                table_name='cpu.MODELS_MANUFACTURERS',
            ),
            'threads_per_core': base_validators.is_integer,
            'cores_per_socket': base_validators.is_integer,
            'sockets': base_validators.is_integer,
            'bios_model_name': partial(
                base_validators.is_equal,
                comparison_field='model_name',
                allow_none=True,
            ),
            '_key': validators.related_numa_nodes,
        },
        'transformers': {
            'vendor_id': partial(
                base_transformers.lookup_tuple_or_empty,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('model_name', 'vendor_id'),
            ),
            'threads_per_core': partial(base_transformers.make_integer, field_name='threads_per_core'),
            'cores_per_socket': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'sockets': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            '_key': transformers.related_numa_nodes,
        },
        'loader': loaders.store_lscpu,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration, KvmConfiguration and SoftwareComponent from VirshList',
        'model_class': unix.VirshList,
        'validators': {
            'name': base_validators.host_name,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
        },
        'loader': loaders.store_virsh_list,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration, KvmConfiguration and SoftwareComponent from VirshVirtual',
        'model_class': unix.VirshVirtual,
        'validators': {
            'name': base_validators.host_name,
            '_id': validators.related_virsh_cpu,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            '_id': transformers.related_virsh_cpu,
        },
        'loader': loaders.store_virsh_virtual,
    },
    # IBM LPAR
    {
        'name': 'LparConfiguration from LparstatIw',
        'model_class': unix.LparstatIw,
        'validators': {
            'type': partial(base_validators.is_one_of, values=lookup_tables.hardware_configurations.LPARSTAT_TYPES),
            'mode': partial(base_validators.is_one_of, values=lookup_tables.hardware_configurations.LPARSTAT_MODES),
            'entitled_capacity': base_validators.is_float,
            'partition_number': base_validators.is_integer,
            'shared_pool_id': validators.is_dash_or_integer,
            'online_virtual_cpus': base_validators.is_integer,
            'active_physical_cpus_in_system': base_validators.is_integer,
            'active_cpus_in_pool': validators.is_dash_or_integer,
        },
        'transformers': {
            'node_name': partial(base_transformers.make_lowercase, field_name='name'),
            'partition_name': partial(base_transformers.make_lowercase, field_name='partition_name'),
            'partition_number': partial(base_transformers.make_integer, field_name='partition_number'),
            'type': partial(base_transformers.make_lowercase, field_name='type'),
            'mode': partial(base_transformers.make_lowercase, field_name='mode'),
            'entitled_capacity': partial(base_transformers.make_float, field_name='entitled_capacity'),
            'online_virtual_cpus': partial(base_transformers.make_integer, field_name='online_virtual_cpus'),
            'active_physical_cpus_in_system': partial(
                base_transformers.make_integer,
                field_name='number_of_active_cores',
            ),
            'active_cpus_in_pool': partial(transformers.make_integer_or_none, field_name='active_cpus'),
            'shared_pool_id': partial(transformers.make_integer_or_none, field_name='id'),
        },
        'loader': loaders.store_lparstat_configuration,
    },
    # TODO: revise the attributes stored through the '_id' below as this is how DP does it currently. Very likely is
    # incorrect and requires adding commands to the CPU Queries script to do properly.
    {
        'name': 'LparConfiguration from Prtconf',
        'model_class': unix.Prtconf,
        'validators': {
            'system_model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'number_of_processors': base_validators.is_integer,
            'processor_clock_speed': base_validators.is_processor_speed,
            '_id': validators.lpar_machine_attributes,
        },
        'transformers': {
            'machine_serial_number': transformers.serial_number,
            'number_of_processors': partial(base_transformers.make_integer, field_name='number_of_active_cores'),
            'processor_clock_speed': base_transformers.processor_speed,
            'lpar_info': transformers.split_lpar_info,
            'system_model': partial(base_transformers.lookup, table=lookup_tables.machine_models.PHYSICAL_MODELS),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            '_id': transformers.lpar_machine_attributes,
        },
        'loader': loaders.store_prtconf_configuration,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine and LparConfiguration from Errpt',
        'model_class': unix.Errpt,
        'validators': {
            'date_time': validators.is_alternative_datetime,
            'label': validators.get_related_migration,
        },
        'transformers': {
            'node_id': partial(base_transformers.make_lowercase, field_name='name'),
            'label': transformers.get_related_migration,
        },
        'loader': loaders.store_errpt_information,
    },
    # SunOS Virtualization
    # TODO: create physical machine with correct attributes if the Solaris zones are not part of LDOMs
    {
        'name': 'PhysicalMachine from Prtdiag',
        'model_class': unix.Prtdiag,
        'validators': {
            'system_configuration': validators.is_combined_physical_machine_model,
        },
        'transformers': {
            'system_configuration': transformers.lookup_physical_machine_model,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=tangible.PhysicalMachine,
            froms=[(infrastructure.AbstractMachine, relations.IsOn)],
        ),
    },
    {
        'name': '(VMware)VirtualConfiguration from Prtdiag',
        'model_class': unix.Prtdiag,
        'filters': {
            'system_configuration__like': '%VMware Virtual Platform',
        },
        'loader': loaders.store_virtual_prtdiag_configuration,
    },
    {
        'name': 'Cpu from PrtdiagCpu',
        'model_class': unix.PrtdiagCpu,
        'validators': {
            'cpu_implementation': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'frequency': base_validators.is_processor_speed,
            '_id': validators.related_physical_machine,
            '_rev': validators.identify_if_ldom,
        },
        'transformers': {
            'cpu_implementation': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'frequency': base_transformers.processor_speed,
            '_rev': transformers.number_of_processors_prtdiag,
        },
        'loader': loaders.prtdiag_cpu_information,
    },
    {
        'name': 'Cpu from PrtdiagVirtualCpus',
        'model_class': unix.PrtdiagVirtualCpus,
        'validators': {
            'implementation': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'frequency': base_validators.is_processor_speed,
            '_id': validators.related_physical_machine,
        },
        'transformers': {
            'implementation': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'frequency': base_transformers.processor_speed,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=tangible.Cpu,
            froms=[(tangible.PhysicalMachine, relations.Contains)],
        ),
    },
    {
        'name': 'ZoneConfiguration and AbstractMachine from Zonename',
        'model_class': unix.Zonename,
        'validators': {
            'zonename': base_validators.host_name,
        },
        'transformers': {
            'zonename': partial(base_transformers.make_lowercase, field_name='zone_name'),
        },
        'loader': loaders.zonename_information,
    },
    {
        'name': 'ZoneConfiguration and AbstractMachine from ZoneadmCp',
        'model_class': unix.ZoneadmCp,
        'validators': {
            'zonename': base_validators.host_name,
            'zone_id': validators.is_dash_or_integer,
            '_id': validators.related_zonename,
        },
        'transformers': {
            'zonename': transformers.zoneadm_vm_name_or_name,
            'zone_id': partial(transformers.make_integer_or_none, field_name='zone_id'),
        },
        'loader': loaders.zoneadm_information,
    },
    {
        'name': 'ZoneConfiguration and ZonePoolConfiguration from Zonecfg',
        'model_class': unix.Zonecfg,
        'validators': {
            'zonename': base_validators.host_name,
            'pool': validators.poolname,
            '_id': validators.contained_capped_cpus,
        },
        'transformers': {
            'zonename': partial(base_transformers.make_lowercase, field_name='zone_name'),
            'pool': transformers.poolname,
            '_id': transformers.contained_capped_cpus,
        },
        'loader': loaders.zonecfg_information,
    },
    {
        'name': 'PsetConfiguration from PooladmPsets',
        'model_class': unix.PooladmPsets,
        'validators': {
            'pset_name': base_validators.host_name,
            'pset_size': base_validators.is_integer,
        },
        'transformers': {
            'pset_name': partial(base_transformers.make_lowercase, field_name='name'),
            'pset_size': partial(base_transformers.make_integer, field_name='size'),
            'pset_min': partial(base_transformers.make_integer, field_name='min'),
            'pset_max': partial(base_transformers.make_integer, field_name='max'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.PsetConfiguration,
        ),
    },
    {
        'name': 'ZonePoolConfiguration and PsetConfiguration from PooladmPools',
        'model_class': unix.PooladmPools,
        'validators': {
            'pool_name': base_validators.host_name,
            'pset_name': base_validators.host_name,
        },
        'transformers': {
            'pool_name': partial(base_transformers.make_lowercase, field_name='pool_name'),
            'pset_name': partial(base_transformers.make_lowercase, field_name='pset_name'),
        },
        'loader': loaders.pooladmpools_information,
    },
    {
        'name': 'Cpu, PhysicalMachine and AbstractMachine from Psrinfo',
        'model_class': unix.Psrinfo,
        'validators': {
            '_id': validators.is_not_ldom,
            '_rev': validators.is_physical_machine,
            'line': validators.lookup_psr_cpu,
        },
        'transformers': {
            'line': transformers.lookup_psr_cpu,
        },
        'loader': loaders.psrinfo_non_ldom_information,
    },
    {
        'name': 'LdomConfiguration and AbstractMachine from Virtinfo -ap',
        'model_class': unix.Virtinfo,
        'validators': {
            'domain_control_name': base_validators.host_name,
        },
        'transformers': {
            'domain_name': partial(base_transformers.make_lowercase, field_name='name'),
            'domain_control_name': base_transformers.process_host_name,
        },
        'loader': loaders.virtinfo_information,
    },
    {
        'name': 'SoftwareComponent from LdmV',
        'model_class': unix.LdmV,
        'validators': {
            'logical_domains_manager_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.ldom_manager.VERSIONS,
            ),
        },
        'transformers': {
            'logical_domains_manager_version': partial(base_transformers.noop, field_name='version'),
        },
        'loader': loaders.ldmv_information,
    },
    # TODO: improve on logic to get machine attributes (under '_id' field). Implemented as is to mimic DP
    {
        'name': 'SoftwareComponent, LdomConfiguration and AbstractMachine from LdmList',
        'model_class': unix.LdmList,
        'validators': {
            'name': base_validators.host_name,
            'vcpu': partial(base_validators.is_integer, allow_none=True),
            '_id': validators.primary_ldom_machine_attributes,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='name'),
            'vcpu': partial(base_transformers.make_integer, field_name='number_of_logical_processors', allow_none=True),
            '_id': transformers.primary_ldom_machine_attributes,
        },
        'loader': loaders.ldm_list_information,
    },
    {
        'name': 'AbstractMachine and LdomConfiguration from LdmListOResgmt',
        'model_class': unix.LdmListOResgmt,
        'validators': {
            'name': base_validators.host_name,
            '_id': validators.related_constraints,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='name'),
            '_id': transformers.related_constraints,
            '_key': transformers.related_cores,
        },
        'loader': loaders.ldm_list_resmgmt_information,
    },
    # OVM Virtualization
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and CPU from xminfo',
        'model_class': unix.XmInfo,
        'validators': {
            'host': base_validators.host_name,
            'release': partial(
                validators.ovm_release,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'nr_cpus': partial(base_validators.is_integer, allow_none=True),
            'cores_per_socket': partial(base_validators.is_integer, allow_none=True),
            'nr_nodes': partial(base_validators.is_integer, allow_none=True),
            'threads_per_core': partial(base_validators.is_integer, allow_none=True),
            'cpu_mhz': base_validators.is_processor_speed,
        },
        'transformers': {
            'host': base_transformers.process_host_name,
            'release': partial(transformers.ovm_version, table=lookup_tables.operating_system.OPERATING_SYSTEMS),
            'nr_cpus': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'cores_per_socket': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'nr_nodes': transformers.determine_number_of_cpus,
            'threads_per_core': partial(base_transformers.make_integer, field_name='threads_per_core', allow_none=True),
            'cpu_mhz': base_transformers.processor_speed,
        },
        'loader': loaders.xminfo_information,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration and OVMConfiguration from VmCfg with name = "oakDom1"',
        'model_class': unix.VmCfg,
        'filters': {
            'name': 'oakDom1',
        },
        'validators': {
            'vcpus': partial(base_validators.is_integer, allow_none=True),
            'cpus': validators.cpu_affinity_vmcfg,
            'uuid': base_validators.is_uuid,
        },
        'transformers': {
            'ovm_simple_name': partial(base_transformers.process_host_name, allow_none=True),
            'cpus': partial(base_transformers.noop, field_name='cpu_affinity'),
            'vcpus': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'name': partial(base_transformers.make_lowercase, field_name='vm_name'),
            'uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=False),
            '_id': transformers.related_ovm_x86_cluster,
        },
        'loader': loaders.vmcfg_information,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration and OVMConfiguration from VmCfg with name != "oakDom1"',
        'model_class': unix.VmCfg,
        'filters': {
            'name__ne': 'oakDom1',
        },
        'validators': {
            'vcpus': partial(base_validators.is_integer, allow_none=True),
            'cpus': validators.cpu_affinity_vmcfg,
            'name': base_validators.is_alphanumeric,
            'uuid': base_validators.is_uuid,
        },
        'transformers': {
            'ovm_simple_name': transformers.vm_name_as_host_name,
            'cpus': partial(base_transformers.noop, field_name='cpu_affinity'),
            'vcpus': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=False),
            '_id': transformers.related_ovm_x86_cluster,
        },
        'loader': loaders.vmcfg_information,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration and OvmConfiguration from XmVcpuList',
        'model_class': unix.XmVcpuList,
        'filters': {
            'name__ne': 'Domain-0',
        },
        'validators': {
            'name': validators.is_alphanumeric_including_dots,
            'vcpu': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'name': transformers.uuid_or_vm_name,
            'vcpu': transformers.vcpu_xmvcpulist,
            '_id': transformers.related_host_machine,
            '_rev': transformers.related_ovm_x86_cluster,
        },
        'loader': loaders.xmvcpulist_information,
    },
    # TODO: when revising how virtualisation technologies work take into account that the pool_master_ip
    # of OvsAgentDbServerPool indicates location OVM manager is installed
    {
        'name': 'AbstractMachine, SoftwareComponent, and (Ovm)VirtualConfiguration from OvsAgentDbServerPool',
        'model_class': unix.OvsAgentDbServerPool,
        'validators': {
            'pool_member_ip_list': validators.pool_member_ip_list,
            'pool_master_ip': base_validators.host_name,
        },
        'transformers': {
            'pool_alias': partial(base_transformers.make_lowercase, field_name='cluster_name'),
            'pool_member_ip_list': transformers.pool_member_ip_list,
        },
        'loader': loaders.server_pool_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and (Ovm)VirtualConfiguration from OvsAgentDbServerPoolServers',
        'model_class': unix.OvsAgentDbServerPoolServers,
        'validators': {
            'host_name': base_validators.host_name,
            'registered_ip': base_validators.host_name,
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'registered_ip': base_transformers.process_host_name,
        },
        'loader': loaders.server_pool_servers_information,
    },
    # TODO: revamp this/remove this when no longer needed to populate a warning in the Software Deployment Details report
    {
        'name': 'AbstractMachine from OakcliValidate',
        'model_class': unix.OakcliValidate,
        'transformers': {
            '_id': transformers.related_host_machine,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration, OvmConfiguration from OvsAgentLog',
        'model_class': unix.OvsAgentLog,
        'validators': {
            'line': validators.ovs_agent_log_line,
        },
        'transformers': {
            'line': transformers.ovs_agent_log_line,
        },
        'loader': loaders.ovs_agent_log_information,
    },
    {
        'name': 'SoftwareComponent, AbstractMachine, and DbInstance from db_list Ps',
        'model_class': unix.Ps,
        'filters': {
            raw_paths.UnixSiblingLookup.to_evidence_file_identified_type_in: ('db_list_csv', 'db_list_txt'),
        },
        'validators': {
            'command': validators.contains_ora_pmon,
        },
        'transformers': {
            'command': transformers.ora_pmon_pid_to_db_instance,
        },
        'loader': loaders.store_records_from_ora_pmon_ps,
    },
    # HP-UX
    *[
        {
            'name': f'Cpu, PhysicalMachine and AbstractMachine from Machinfo for HP-UX version {uname_r}',
            'model_class': unix.Machinfo,
            'filters': {
                'platform_info_model__notlike': '%Integrity Virtual%',
                raw_paths.UnixSiblingLookup.to_sibling_uname_r: uname_r,
            },
            'validators': {
                'os_info_nodename': base_validators.host_name,
                'os_info_release': partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                    table_name='operating_system.OPERATING_SYSTEMS',
                ),
                'platform_info_model': partial(
                    base_validators.is_in_lookup_table,
                    table=lookup_tables.machine_models.PHYSICAL_MODELS,
                    table_name='machine_models.PHYSICAL_MODELS',
                ),
                '_id': validator,
            },
            'transformers': {
                'os_info_nodename': base_transformers.process_host_name,
                'os_info_release': partial(
                    base_transformers.lookup_or_empty,
                    table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                ),
                'platform_info_model': partial(
                    base_transformers.lookup,
                    table=lookup_tables.machine_models.PHYSICAL_MODELS,
                ),
                'platform_info_machine_serial_number': partial(
                    base_transformers.make_lowercase,
                    field_name='serial_number',
                ),
                '_id': transformer,
            },
            'loader': loaders.store_machinfo_information,
        }
        for uname_r, validator, transformer in [
            ('B.11.31', validators.machinfo_related_cpu_v31, transformers.machinfo_related_cpu_v31),
            ('B.11.23', validators.machinfo_related_cpu_v23, transformers.machinfo_related_cpu_v23),
        ]
    ],
    {
        'name': 'AbstractMachine and PhysicalMachine from Getconf',
        'model_class': unix.Getconf,
        'filters': {
            'machine_model__notlike': '%Integrity Virtual%',
        },
        'validators': {
            'machine_model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
        },
        'transformers': {
            'machine_model': partial(base_transformers.lookup, table=lookup_tables.machine_models.PHYSICAL_MODELS),
        },
        'loader': loaders.store_abstract_machine_ghost_on_physical_machine,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration and IvmConfiguration or VparConfiguration from Getconf',
        'model_class': unix.Getconf,
        'filters': {
            'machine_model__like': '%Integrity Virtual%',
        },
        'validators': {
            'machine_model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.VIRTUAL_MODELS,
                table_name='machine_models.VIRTUAL_MODELS',
            ),
        },
        'transformers': {
            'machine_model': partial(base_transformers.lookup, table=lookup_tables.machine_models.VIRTUAL_MODELS),
        },
        'loader': loaders.getconf_virtual_machine,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine and Cpu from Setboot',
        'model_class': unix.Setboot,
        'filters': {
            'hyperthreading__ne': None,
        },
        'validators': {
            '_id': validators.setboot_information,
        },
        'transformers': {
            '_id': transformers.setboot_information,
        },
        'loader': loaders.setboot_information,
    },
    {
        'name': 'PhysicalMachine, AbstractMachine, SoftwareComponent and NparConfiguration from ParstatusComplex, ParstatusPartition, ParstatusCell and ParstatusBlade',
        'model_class': unix.ParstatusComplex,
        'validators': {
            'model': validators.parstatus_model_lookup_if_not_na,
            '_id': validators.parstatus_related_partition_cell_blade,
            '_key': validators.obtain_correct_npar_for_vpars,
        },
        'transformers': {
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number'),
            'model': transformers.parstatus_model_lookup_if_not_na,
            '_id': transformers.parstatus_related_partition_cell_blade,
            '_rev': transformers.related_host_machine,
            '_key': transformers.obtain_correct_npar_for_vpars,
        },
        'loader': loaders.parstatus_information,
    },
    {
        'name': 'AbstractMachine and VparConfiguration from VparstatusW',
        'model_class': unix.VparstatusW,
        'validators': {
            'local_virtual_partition_name': base_validators.is_not_none,
        },
        'transformers': {
            'local_virtual_partition_name': partial(base_transformers.make_lowercase, field_name='partition_name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.VparConfiguration,
            tos=[(relations.RefersTo, infrastructure.AbstractMachine)],
        ),
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VparConfiguration from VparstatusVirtualPartitionResourceSummary',
        'model_class': unix.VparstatusVirtualPartitionResourceSummary,
        'filters': {
            'cpu_max__notin': [None, 'def'],
        },
        'validators': {
            'virtual_partition_name': base_validators.host_name,
            'virtual_partition_num': partial(base_validators.is_integer, allow_none=True),
            'num_cpus': partial(base_validators.is_integer, allow_none=True),
            'cpu_max': base_validators.is_integer,
            '_id': validators.related_vpars,
        },
        'transformers': {
            'virtual_partition_name': partial(base_transformers.make_lowercase, field_name='partition_name'),
            'virtual_partition_num': transformers.virtual_partition_number,
            'num_cpus': partial(base_transformers.make_integer, field_name='cpu_actual', allow_none=True),
            'cpu_max': partial(base_transformers.make_integer, field_name='cpu_max'),
        },
        'loader': loaders.vparstatus_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VparConfiguration from VparstatusVirtualPartitionResourceSummary with cpu_max = def',
        'model_class': unix.VparstatusVirtualPartitionResourceSummary,
        'filters': {
            'cpu_max': 'def',
        },
        'validators': {
            'virtual_partition_name': base_validators.host_name,
            'virtual_partition_num': partial(base_validators.is_integer, allow_none=True),
            'num_cpus': partial(base_validators.is_integer, allow_none=True),
            '_id': validators.related_vpars,
        },
        'transformers': {
            'virtual_partition_name': partial(base_transformers.make_lowercase, field_name='partition_name'),
            'virtual_partition_num': transformers.virtual_partition_number,
            'num_cpus': partial(base_transformers.make_integer, field_name='cpu_actual', allow_none=True),
        },
        'loader': loaders.vparstatus_information_def,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, NparConfiguration, VparConfiguration from Icapstatus, IcapstatusAllocationOfIcapResourcesAmongNpartitions, IcapstatusLocalNpartitionStatus, IcapstatusNpartitionResourceSummary, IcapstatusLocalVirtualPartitionStatus and IcapstatusVpartitionResourceSummary',
        'model_class': unix.Icapstatus,
        'validators': {
            'software_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.instant_capacity_client.VERSIONS,
            ),
            '_id': validators.npar_and_vpar_information,
        },
        'transformers': {
            'software_version': partial(base_transformers.make_lowercase, field_name='version'),
            '_id': transformers.npar_and_vpar_information,
            '_key': transformers.icapstatus_serial_number,
        },
        'loader': loaders.icapstatus_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, and VparConfiguration or IvmConfiguration from Hpvmstatus',
        'model_class': unix.Hpvmstatus,
        'validators': {
            'virtual_machine_uuid': base_validators.is_uuid,
            'virtual_machine_id': base_validators.is_integer,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'number_of_virtual_cpus': partial(base_validators.is_integer, allow_none=True),
            'virtual_cpu_maximum_virtual_cpus': partial(base_validators.is_integer, allow_none=True),
            'vms_model_name': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.VIRTUAL_MODELS,
                table_name='machine_models.VIRTUAL_MODELS',
            ),
        },
        'transformers': {
            'virtual_machine_name': partial(base_transformers.make_lowercase, field_name='partition_name'),
            'virtual_machine_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=False),
            'virtual_machine_id': partial(
                base_transformers.make_integer,
                field_name='partition_number',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            '_id': transformers.hpvmstatus_information,
        },
        'loader': loaders.hpvmstatus_information,
    },
    {
        'name': 'PhysicalMachine and Cpu from IoscanFkcProcessor',
        'model_class': unix.IoscanFkcProcessor,
        'filters': {
            'instance': 0,
        },
        'validators': {
            'instance': base_validators.is_integer,
        },
        'transformers': {
            '_id': transformers.ioscan_information,
        },
        'loader': loaders.ioscan_information,
    },
    {
        'name': 'SoftwareComponent, AbstractMachine, PhysicalMachine and NparConfiguration from IcodStat',
        'model_class': unix.IcodStat,
        'filters': {
            'system_id__ne': None,
        },
        'validators': {
            'system_id': base_validators.host_name,
            'unique_id': base_validators.is_uuid,
            'software_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.instant_capacity_client.VERSIONS,
            ),
            'local_hard_partition_total_processors': base_validators.is_integer,
            'local_hard_partition_active_processors': base_validators.is_integer,
        },
        'transformers': {
            'system_id': base_transformers.process_host_name,
            'unique_id': partial(base_transformers.uuid, field_name='uuid', allow_none=False),
            'software_version': partial(base_transformers.make_lowercase, field_name='version'),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number'),
            'local_hard_partition_total_processors': partial(base_transformers.make_integer, field_name='cpu_max'),
            'local_hard_partition_active_processors': partial(base_transformers.make_integer, field_name='cpu_ok'),
        },
        'loader': loaders.icodstat_information,
    },
]

PROCESSES_TRANSFORMATIONS = [
    {
        'name': 'SoftwareComponent from PS (executable)',
        'model_class': unix.Ps,
        'validators': {
            'command': validators.ps_command_executable,
        },
        'transformers': {
            'command': transformers.ps_command_executable,
        },
        'loader': loaders.store_ps_information,
    },
    {
        'name': 'SoftwareComponent from PS (arguments)',
        'model_class': unix.Ps,
        'validators': {
            'command': validators.ps_command_arguments,
        },
        'transformers': {
            'command': transformers.ps_command_arguments,
        },
        'loader': loaders.store_ps_information,
    },
]
