# %%
from functools import partial

from zae_data_models import infrastructure, rv_tools

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.rv_tools import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'VirtualConfiguration from VCluster',
        'model_class': rv_tools.VCluster,
        'validators': {
            'cluster_name': base_validators.is_not_none,
            'drs_enabled': partial(base_validators.is_boolean, allow_none=True),
            'ha_enabled': partial(base_validators.is_boolean, allow_none=True),
        },
        'transformers': {
            'cluster_name': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'ha_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.VirtualConfiguration,
        ),
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VMwareConfiguration from VInfo',
        'model_class': rv_tools.VInfo,
        'validators': {
            'guest_host_name': validators.dns_name,
            'esxi_host': base_validators.host_name,
            'cpus': partial(base_validators.is_integer, allow_none=True),
            'powerstate': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
            ),
            'primary_ip_address': partial(validators.ipaddress_validator, allow_none=True),
            'os_according_to_the_vmware_tools': validators.operating_system,
            'vm_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vi_sdk_server_type': validators.vcenter_version_check_soft,
            'vi_sdk_server': base_validators.host_name,
            'vi_sdk_uuid': base_validators.is_uuid,
        },
        'transformers': {
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name'),
            'guest_host_name': transformers.process_dns_name,
            'esxi_host': base_transformers.process_host_name,
            'cpus': partial(base_transformers.make_integer, field_name='number_of_logical_processors', allow_none=True),
            'powerstate': partial(base_transformers.lookup, table=lookup_tables.powerstates.POWERSTATES),
            'primary_ip_address': transformers.ipaddress_transformer,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name'),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'os_according_to_the_vmware_tools': transformers.operating_system,
            'vm_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vi_sdk_server_type': transformers.lookup_vcenter_version_soft,
            'vi_sdk_server': base_transformers.process_host_name,
            'vi_sdk_uuid': partial(base_transformers.uuid, field_name='uuid'),
        },
        'loader': loaders.vinfo_information,
    },
    # Older versions of RvTools do not provide the HT Available information. We want to apply a validation on the
    # HT Available column to check if it's a boolean. If the HT Available column is there, we can use it to determine
    # the number_of_logical_processors for the abstract machine (see number_of_cores and ht_available transformers for
    # this transformation).
    {
        'name': 'AbstractMachine from VHost',
        'model_class': rv_tools.VHost,
        'validators': {
            'esxi_host': base_validators.host_name,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, PhysicalMachine and CPU from VHost with ht_available',
        'model_class': rv_tools.VHost,
        'filters': {
            'ht_available__ne': None,
        },
        'validators': {
            'esxi_host': base_validators.host_name,
            'cpu_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'cpu_mhz': base_validators.is_processor_speed,
            'number_of_cpu': base_validators.is_integer,
            'cores_per_cpu': base_validators.is_integer,
            'number_of_cores': base_validators.is_integer,
            'ht_available': base_validators.is_boolean,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='physical',
            ),
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vi_sdk_server': base_validators.host_name,
            'vi_sdk_uuid': base_validators.is_uuid,
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'cpu_model': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'cpu_mhz': base_transformers.processor_speed,
            'number_of_cpu': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_cpu': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'number_of_cores': transformers.logical_processors,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'serial_number': transformers.host_serial_number,
            'ht_available': transformers.hyperthreading,
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='physical',
            ),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vi_sdk_server': base_transformers.process_host_name,
            'vi_sdk_uuid': partial(base_transformers.uuid, field_name='uuid'),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and CloudConfiguration from VHost with ht_available',
        'model_class': rv_tools.VHost,
        'filters': {
            'ht_available__ne': None,
        },
        'validators': {
            'esxi_host': base_validators.host_name,
            'ht_available': base_validators.is_boolean,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='cloud',
            ),
            'vi_sdk_server': base_validators.host_name,
            'vi_sdk_uuid': base_validators.is_uuid,
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'ht_available': partial(base_transformers.make_boolean, field_name='hyperthreading'),
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='cloud',
            ),
            'vi_sdk_server': base_transformers.process_host_name,
            'vi_sdk_uuid': partial(base_transformers.uuid, field_name='uuid'),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_cloud_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, PhysicalMachine and CPU from VHost without ht_available',
        'model_class': rv_tools.VHost,
        'filters': {
            'ht_available': None,
        },
        'validators': {
            'esxi_host': base_validators.host_name,
            'cpu_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'cpu_mhz': base_validators.is_processor_speed,
            'number_of_cpu': base_validators.is_integer,
            'cores_per_cpu': base_validators.is_integer,
            'number_of_cores': base_validators.is_integer,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='physical',
            ),
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vi_sdk_server': base_validators.host_name,
            'vi_sdk_uuid': base_validators.is_uuid,
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'cpu_model': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'cpu_mhz': base_transformers.processor_speed,
            'number_of_cpu': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_cpu': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'serial_number': transformers.host_serial_number,
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='physical',
            ),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vi_sdk_server': base_transformers.process_host_name,
            'vi_sdk_uuid': partial(base_transformers.uuid, field_name='uuid'),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and CloudConfiguration from VHost without ht_available',
        'model_class': rv_tools.VHost,
        'filters': {
            'ht_available': None,
        },
        'validators': {
            'esxi_host': base_validators.host_name,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='cloud',
            ),
            'vi_sdk_server': base_validators.host_name,
            'vi_sdk_uuid': base_validators.is_uuid,
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='cloud',
            ),
            'vi_sdk_server': base_transformers.process_host_name,
            'vi_sdk_uuid': partial(base_transformers.uuid, field_name='uuid'),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_cloud_information,
    },
    # TODO: Please revise this after fully figuring out how to represent Vmware virtuals acting as ESXi hosts
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration from VHost',
        'model_class': rv_tools.VHost,
        'validators': {
            'esxi_host': base_validators.host_name,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='virtual',
            ),
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='virtual',
            ),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_virtual_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration from VHost',
        'model_class': rv_tools.VHost,
        'validators': {
            'esxi_host': base_validators.host_name,
            'esx_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='unknown',
            ),
            'esxi_uuid': partial(base_validators.is_uuid, allow_none=True),
            'vmotion_supported': base_validators.is_boolean,
        },
        'transformers': {
            'esxi_host': base_transformers.process_host_name,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'esx_version': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='vendor',
                table_type='unknown',
            ),
            'esxi_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'vmotion_supported': partial(base_transformers.make_boolean, field_name='vmotion_enabled'),
        },
        'loader': loaders.vhost_unknown_information,
    },
]
