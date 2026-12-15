# %%
from functools import partial

from zae_data_models import infrastructure, vmw_pcli

from shared import raw_paths
from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.vmw_pcli import loaders, transformers, validators

TRANSFORMATIONS = [
    # VMware Infrastructure
    {
        'name': 'AbstractMachine from Vmhost',
        'model_class': vmw_pcli.Vmhost,
        'validators': {
            'extension_data_name': base_validators.host_name,
        },
        'transformers': {
            'extension_data_name': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    # ESXi hosts physical machines
    {
        'name': 'Cpu, PhysicalMachine, ESXi (SoftwareComponent), VirtualConfiguration and vCenter (SoftwareComponent on AbstractMachine) from Vmhost',
        'model_class': vmw_pcli.Vmhost,
        'filters': {
            'extension_data_summary_hardware_vendor__notlike': 'Amazon EC2',
            'extension_data_client_serviceurl__ne': None,
        },
        'validators': {
            'extension_data_client_serviceurl': base_validators.host_name,
            'extension_data_name': base_validators.host_name,
            'extension_data_summary_hardware_num_cpu_pkgs': base_validators.is_positive_integer,
            'extension_data_summary_hardware_cpu_mhz': partial(base_validators.is_positive_integer, allow_none=True),
            'extension_data_summary_hardware_num_cpu_cores': base_validators.is_positive_integer,
            'extension_data_summary_hardware_num_cpu_threads': partial(
                base_validators.is_positive_integer,
                allow_none=True,
            ),
            'hyper_threading_active': partial(base_validators.is_boolean, allow_none=True),
            'is_standalone': partial(base_validators.is_boolean, allow_none=True),
            'extension_data_summary_hardware_cpu_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'extension_data_summary_hardware_model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='extension_data_summary_hardware_vendor',
                table_type='physical',
            ),
            'extension_data_config_product_name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'extension_data_hardware_systeminfo_uuid': partial(base_validators.is_uuid, allow_none=True),
        },
        'transformers': {
            'is_standalone': partial(base_transformers.make_boolean, field_name='standalone_host', allow_none=True),
            'extension_data_client_serviceurl': base_transformers.process_host_name,
            'extension_data_name': base_transformers.process_host_name,
            'extension_data_summary_hardware_cpu_model': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.cpu.MODELS,
            ),
            'extension_data_summary_hardware_model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='extension_data_summary_hardware_vendor',
                table_type='physical',
            ),
            'extension_data_config_product_name': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'extension_data_summary_hardware_num_cpu_pkgs': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
            ),
            'extension_data_summary_hardware_num_cpu_cores': transformers.cores_per_cpu,
            'extension_data_summary_hardware_num_cpu_threads': transformers.threads_per_core,
            'extension_data_summary_hardware_cpu_mhz': partial(
                base_transformers.make_integer,
                field_name='speed',
                allow_none=True,
            ),
            'extension_data_hardware_systeminfo_uuid': partial(
                base_transformers.uuid,
                field_name='uuid',
                allow_none=True,
            ),
        },
        'loader': loaders.vm_host_information,
    },
    # TODO: Please revise this after fully figuring out how to represent Vmware virtuals acting as ESXi hosts
    # ESXi hosts virtual machines
    {
        'name': 'AbstractMachine, ESXi (SoftwareComponent), VirtualConfiguration and vCenter (SoftwareComponent on AbstractMachine) from Vmhost',
        'model_class': vmw_pcli.Vmhost,
        'filters': {
            'extension_data_summary_hardware_vendor__notlike': 'Amazon EC2',
            'extension_data_client_serviceurl__ne': None,
        },
        'validators': {
            'extension_data_client_serviceurl': base_validators.host_name,
            'extension_data_name': base_validators.host_name,
            'is_standalone': partial(base_validators.is_boolean, allow_none=True),
            'extension_data_summary_hardware_model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='extension_data_summary_hardware_vendor',
                table_type='virtual',
            ),
            'extension_data_config_product_name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'extension_data_hardware_systeminfo_uuid': partial(base_validators.is_uuid, allow_none=True),
        },
        'transformers': {
            'is_standalone': partial(base_transformers.make_boolean, field_name='standalone_host', allow_none=True),
            'extension_data_client_serviceurl': base_transformers.process_host_name,
            'extension_data_name': base_transformers.process_host_name,
            'extension_data_summary_hardware_model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='extension_data_summary_hardware_vendor',
                table_type='virtual',
            ),
            'extension_data_config_product_name': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'extension_data_hardware_systeminfo_uuid': partial(
                base_transformers.uuid,
                field_name='uuid',
                allow_none=True,
            ),
        },
        'loader': loaders.vm_host_virtual_information,
    },
    # ESXi hosts Cloud machines
    {
        'name': 'CloudConfiguration, ESXi (SoftwareComponent), VirtualConfiguration and vCenter (SoftwareComponent on AbstractMachine) from Vmhost',
        'model_class': vmw_pcli.Vmhost,
        'filters': {
            'extension_data_summary_hardware_vendor__like': 'Amazon EC2',
            'extension_data_client_serviceurl__ne': None,
        },
        'validators': {
            'extension_data_client_serviceurl': base_validators.host_name,
            'extension_data_name': base_validators.host_name,
            'hyper_threading_active': base_validators.is_boolean,
            'is_standalone': base_validators.is_boolean,
            'extension_data_summary_hardware_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.CLOUD_MODELS,
                table_name='machine_models.CLOUD_MODELS',
            ),
            'extension_data_summary_hardware_vendor': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.CLOUD_VENDORS,
                table_name='machine_models.CLOUD_VENDORS',
            ),
            'extension_data_config_product_name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'extension_data_hardware_systeminfo_uuid': partial(base_validators.is_uuid, allow_none=True),
        },
        'transformers': {
            'is_standalone': partial(base_transformers.make_boolean, field_name='standalone_host'),
            'hyper_threading_active': partial(base_transformers.make_boolean, field_name='hyperthreading'),
            'extension_data_client_serviceurl': base_transformers.process_host_name,
            'extension_data_name': base_transformers.process_host_name,
            'extension_data_summary_hardware_model': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.machine_models.CLOUD_MODELS,
            ),
            'extension_data_summary_hardware_vendor': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.machine_models.CLOUD_VENDORS,
            ),
            'extension_data_config_product_name': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'extension_data_hardware_systeminfo_uuid': partial(
                base_transformers.uuid,
                field_name='uuid',
                allow_none=True,
            ),
        },
        'loader': loaders.vm_host_cloud_information,
    },
    {
        'name': 'AbstractMachine, ESXi (SoftwareComponent) and VirtualConfiguration from Vmhost through VMs Data file',
        'model_class': vmw_pcli.Vmhost,
        'filters': {
            'extension_data_client_serviceurl': None,
        },
        'validators': {
            'extension_data_name': base_validators.host_name,
        },
        'transformers': {
            'extension_data_name': base_transformers.process_host_name,
        },
        'loader': loaders.vm_host_through_vm_information,
    },
    {
        'name': 'AbstractMachine from Virtualmachine',
        'model_class': vmw_pcli.Virtualmachine,
        'filters': {
            raw_paths.VmwPcliVmhostContainedBy.to_vm_host_from: True,
        },
        'validators': {
            'name': base_validators.host_name,
            '_id': validators.related_vcenter_and_esxi_host,
        },
        'transformers': {
            'name': transformers.process_vm_hostname,
            '_id': transformers.related_vcenter_and_esxi_host,
        },
        'loader': loaders.virtual_machine_information_from_hw_inventory_information,
    },
    {
        'name': 'VirtualConfiguration from Cluster',
        'model_class': vmw_pcli.Cluster,
        'filters': {
            'name__ne': None,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.VirtualConfiguration,
        ),
    },
    {
        'name': 'VirtualConfiguration from Datacenter',
        'model_class': vmw_pcli.Datacenter,
        'filters': {
            'name__ne': None,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='datacenter_name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.VirtualConfiguration,
        ),
    },
    {
        'name': 'vCenter SoftwareComponent version from Defaultviserver',
        'model_class': vmw_pcli.Defaultviserver,
        'validators': {
            'version': validators.vcenter_version_check_soft,
            '_rev': validators.unique_vcenter_in_evidence_set,
        },
        'transformers': {
            'version': transformers.lookup_vcenter_version_soft,
        },
        'loader': loaders.store_vcenter_software,
    },
    {
        'name': 'Virtual Machines and their Operating Systems from Virtualmachine',
        'model_class': vmw_pcli.Virtualmachine,
        'filters': {
            'extension_data_guest_hostname__ne': None,
            raw_paths.VmwPcliVmhostContainedBy.to_vm_host_from: False,
        },
        'validators': {
            'extension_data_guest_hostname': base_validators.host_name,
            'extension_data_guest_ipaddress': partial(validators.parse_ipaddress, allow_none=True),
            'guest_os_full_name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'extension_data_config_uuid': partial(base_validators.is_uuid, allow_none=True),
            '_id': validators.related_hw_inventory_information_info,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='vm_name'),
            'extension_data_guest_hostname': base_transformers.process_host_name,
            'extension_data_guest_ipaddress': partial(transformers.parse_ipaddress, allow_none=True),
            'guest_os_full_name': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'extension_data_config_uuid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            '_id': transformers.related_hw_inventory_information_info,
        },
        'loader': loaders.load_virtual_machine_information_from_vm_info,
    },
]
