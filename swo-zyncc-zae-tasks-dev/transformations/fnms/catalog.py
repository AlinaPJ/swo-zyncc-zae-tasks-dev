# %%
from functools import partial

from zae_data_models import fnms, infrastructure

from shared import raw_paths
from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.fnms import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine from InventoryDevice',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'VM Host',
            'processor_type__notlike': 'PowerPC%',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine VM_host from InventoryDevice',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__ne': 'VM Host',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'SoftwareComponent from Application',
        'model_class': fnms.Application,
        'filters': {
            raw_paths.FnmsApplication.to_inventory_device_joined_name_ne: None,
        },
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'name'),
                table_name='installed_software_components.SOFTWARE_COMPONENTS',
            ),
        },
        'transformers': {
            'name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'name'),
            ),
        },
        'loader': base_loaders.store_software_and_related,
    },
    {
        'name': 'SoftwareComponent and Abstract Machine from Installation',
        'model_class': fnms.Installation,
        'filters': {
            raw_paths.FnmsInstallation.to_each_via_inventory_device_and_application: False,
        },
        'validators': {
            'inventory_device_name': base_validators.host_name,
            'application_name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'application_name'),
                table_name='installed_software_components.SOFTWARE_COMPONENTS',
            ),
        },
        'transformers': {
            'inventory_device_name': base_transformers.process_host_name,
            'application_name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'application_name'),
            ),
        },
        'loader': loaders.fnms_installation,
    },
    {
        'name': 'SoftwareComponent from EvidenceProperties',
        'model_class': fnms.EvidenceProperties,
        'filters': {
            raw_paths.FnmsEvidencePropertiesRaw.to_inventory_device_joined_name_ne: None,
        },
        'validators': {
            'file_name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('publisher', 'file_name', 'version'),
                table_name='installed_software_components_version.SOFTWARE_COMPONENTS_VERSION',
            ),
        },
        'transformers': {
            'file_name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('publisher', 'file_name', 'version'),
            ),
        },
        'loader': base_loaders.store_software_and_related,
    },
    {
        'name': 'Check if inventory device type is a known value',
        'model_class': fnms.InventoryDevice,
        'validators': {
            'inventory_device_type': partial(
                base_validators.is_one_of,
                values=lookup_tables.fnms.device_type.DEVICE_TYPE,
                allow_none=True,
            ),
        },
        'transformers': {
            'inventory_device_type': partial(base_transformers.noop, field_name='inventory device type'),
        },
        'loader': loaders.fnms_dummy_loader,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from InventoryDevice with type Computer or VM Host',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Computer', 'VM Host'),
            'model__ne': None,
            'manufacturer__ne': None,
            'processor_type__notregex': r'(PowerPC|POWER)',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'cores_number': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'clock_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'cores_number': transformers.number_of_cores,
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'clock_speed_mhz': transformers.clock_speed,
            'threads_number': partial(transformers.threads_per_core, cores_attribute='cores_number'),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number', allow_none=True),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from InventoryDevice with type Computer or VM Host',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Computer',
            'model__ne': None,
            'manufacturer__ne': None,
            'processor_type__regex': r'(PowerPC|POWER)',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'cores_number': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'clock_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'cores_number': transformers.number_of_cores,
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'clock_speed_mhz': transformers.clock_speed,
            'threads_number': partial(transformers.threads_per_core, cores_attribute='cores_number'),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'serial_number': transformers.lpar_host_serial_number,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer,
    },
    {
        'name': 'PhysicalMachine and Cpu from InventoryDevice with type VM Host',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'VM Host',
            'model__ne': None,
            'manufacturer__ne': None,
            'processor_type__regex': r'(PowerPC|POWER)',
        },
        'validators': {
            'cores_number': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
            'clock_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': partial(base_transformers.make_lowercase, field_name='serial_number'),
            'cores_number': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'clock_speed_mhz': transformers.clock_speed,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer_lpar_physical_machine,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration and SoftwareComponent from InventoryDevice with type Computer or VM Host',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Computer', 'VM Host'),
            'manufacturer__ne': None,
            'model__ne': None,
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'host': partial(base_transformers.process_host_name, allow_none=True),
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
        },
        'loader': loaders.fnms_inventory_device_type_none_virtual_cloud,
    },
    {
        'name': 'AbstractMachine, CloudConfiguration and SoftwareComponent from InventoryDevice with type Computer or VM Host and without OS VMware ESXi',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Computer', 'VM Host'),
            'manufacturer__notin': ('VMware, Inc.', None),
            'model__ne': None,
            'operating_system__ne': 'VMware ESXi',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
        },
        'loader': loaders.fnms_inventory_device_type_none_cloud,
    },
    {
        'name': 'AbstractMachine, CloudConfiguration and SoftwareComponent from InventoryDevice with type Computer or VM Host and OS VMware ESXi',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Computer', 'VM Host'),
            'manufacturer__notin': ('VMware, Inc.', None),
            'model__ne': None,
            'operating_system': 'VMware ESXi',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(base_transformers.make_integer, field_name='number_of_logical_processors'),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_type_none_cloud_esxi,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from InventoryDevice with type Computer or VM Host that can not be linked to physical, virtual or cloud',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Computer', 'VM Host'),
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer_type_none_unknown_hardware,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine, Cpu and SoftwareComponent for physical machines without manufacturer information from InventoryDevice',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Computer',
            'manufacturer': None,
            'model__ne': None,
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'cores_number': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'threads_number': partial(transformers.threads_per_core, cores_attribute='cores_number'),
            'model': partial(base_transformers.lookup, table=lookup_tables.machine_models.PHYSICAL_MODELS),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer_manufacturer_none,
    },
    {
        'name': 'AbstractMachine, VirtualConfiguration, VmwareVirtualConfiguration and SoftwareComponent from InventoryDevice with type Computer and manufacturer "VMware, Inc."',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Computer',
            'manufacturer': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'host': partial(base_validators.host_name, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'serial_number': transformers.vmware_uuid,
            'host': partial(base_transformers.process_host_name, allow_none=True),
        },
        'loader': loaders.fnms_inventory_device_virtual_machine,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu and LparConfiguration from InventoryDevice with type Virtual Machine',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Virtual Machine',
            'vm_type__ne': 'Zone',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'cores_number': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'clock_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'cores_number': transformers.number_of_cores,
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'clock_speed_mhz': transformers.clock_speed,
            'threads_number': partial(transformers.threads_per_core, cores_attribute='cores_number'),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'serial_number': transformers.lpar_host_serial_number,
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name', allow_none=True),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_virtual_machine_type_whilst_physical_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and ZoneConfiguration from InventoryDevice with type Virtual Machine',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Virtual Machine',
            'vm_type': 'Zone',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'vm_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_virtual_machine_type_solaris_zone,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, (Vmware)VirtualConfiguration from InventoryDevice with type Virtual Machine',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Virtual Machine',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'host': partial(base_validators.host_name, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'serial_number': transformers.vmware_uuid,
            'host': partial(base_transformers.process_host_name, allow_none=True),
        },
        'loader': loaders.fnms_inventory_device_virtual_machine,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from InventoryDevice with type Virtual Machine',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Virtual Machine',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_cloud_machine,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from InventoryDevice with type Virtual Machine that can not be linked to physical, virtual or cloud',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': 'Virtual Machine',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer_type_none_unknown_hardware,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from InventoryDevice with type None',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': None,
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'cores_number': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'clock_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'cores_number': transformers.number_of_cores,
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'clock_speed_mhz': transformers.clock_speed,
            'threads_number': partial(transformers.threads_per_core, cores_attribute='cores_number'),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number', allow_none=True),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration or CloudConfiguration from InventoryDevice with type None',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': None,
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_type_none_virtual_cloud,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from InventoryDevice with type None',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': None,
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
                report_none=False,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_type_none_cloud,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from InventoryDevice with type None that can not be linked to physical, virtual or cloud',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': None,
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_computer_type_none_unknown_hardware,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from InventoryDevice with type None',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type': None,
            'manufacturer': 'VMware, Inc.',
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'threads_number': partial(base_validators.is_integer, allow_none=True),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': validators.lookup_operating_system_name_version,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'threads_number': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'operating_system': transformers.lookup_operating_system_name_version,
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_type_none_vmware_virtual,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from OracleJavaWorksheet',
        'model_class': fnms.OracleJavaWorksheet,
        'filters': {
            'open_source__notin': ('Yes', 'Y'),
            'version__ne': None,
        },
        'validators': {
            'virtual_machine_name': partial(
                base_validators.host_name,
                allow_none=True,
            ),
            'physical_machine_name': base_validators.host_name,
            'version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.fmw.versions.java.VERSIONS,
                table_name='java.VERSIONS',
            ),
        },
        'transformers': {
            'virtual_machine_name': partial(
                base_transformers.process_host_name,
                allow_none=True,
            ),
            'physical_machine_name': base_transformers.process_host_name,
            'publisher': transformers.process_publisher,
            'version': partial(
                transformers.lookup_or_empty_and_process_path,
                table=lookup_tables.fmw.versions.java.VERSIONS,
            ),
            'unlock_commercial_features': partial(
                transformers.process_commercial_feature,
                field_name='unlock_commercial_features',
            ),
            'amc_agent': partial(
                transformers.process_commercial_feature,
                field_name='amc_agent',
            ),
            'usagetracker': partial(
                transformers.process_commercial_feature,
                field_name='usagetracker',
            ),
            'mission_control': partial(
                transformers.process_commercial_feature,
                field_name='mission_control',
            ),
        },
        'loader': loaders.fnms_oracle_java_worksheet,
    },
    # TODO: identify if assigned cores in the output is the same as the vCPU count of the cloud providers
    {
        'name': 'AbstractMachine and CloudConfiguration from CloudServiceProvider',
        'model_class': fnms.CloudServiceProvider,
        'validators': {
            'cloud_service_provider': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.CLOUD_VENDORS,
                table_name='machine_models.CLOUD_VENDORS',
            ),
            'instance_type': validators.strip_cloud_model_and_lookup,
            'device_name': base_validators.host_name,
        },
        'transformers': {
            'cloud_service_provider': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.machine_models.CLOUD_VENDORS,
            ),
            'instance_type': transformers.strip_cloud_model_and_lookup,
            'device_name': base_transformers.process_host_name,
        },
        'loader': loaders.fnms_cloud_service_provider,
    },
    {
        'name': 'AbstractMachine from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'validators': {
            'name': base_validators.host_name,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'Check if VM type is a handled type',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
        },
        'validators': {
            'vm_type': partial(
                base_validators.is_one_of,
                values=lookup_tables.fnms.vm_type.VM_TYPE,
            ),
        },
        'transformers': {
            'vm_type': partial(base_transformers.noop, field_name='vm type'),
        },
        'loader': loaders.fnms_dummy_loader,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Host',
        },
        'validators': {
            'name': base_validators.host_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'clock_speed': partial(base_validators.is_float, allow_none=True),
            'sockets': partial(base_validators.is_integer, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores': partial(base_validators.is_positive_integer, allow_none=True),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'clock_speed': transformers.clock_speed,
            'sockets': partial(base_transformers.make_integer, field_name='number_of_sockets', allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores': transformers.number_of_cores,
            'threads': partial(transformers.threads_per_core, cores_attribute='cores'),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_host,
    },
    # VMware
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'VMware',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                allow_none=True,
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name', allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                allow_none=True,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'serial_number': transformers.vmware_uuid,
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_vmware_virtual,
    },
    # AWS EC2
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'AWS EC2',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_amazon_cloud,
    },
    # LPAR
    # TODO: pool information see store_lparstat_configuration (unix)?
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, PhysicalConfiguration, CpuPoolConfiguration and LparConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'LPAR',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'clock_speed': partial(base_validators.is_float, allow_none=True),
            'cores': base_validators.is_positive_integer,
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'clock_speed': transformers.clock_speed,
            'serial_number': transformers.lpar_host_serial_number,
            'cores': partial(base_transformers.make_integer, field_name='number_of_active_cores'),
            'threads': transformers.threads_per_core_virtual,
            'vm_name': partial(base_transformers.make_lowercase, field_name='partition_name', allow_none=True),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_lpar,
    },
    # Solaris Zone
    # NOTE: The VirtualDevicesAndClusters report does not report on if these Zones run in LDOMs or directly on physical
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu and ZoneConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Zone',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'clock_speed': partial(base_validators.is_float, allow_none=True),
            'cores': partial(base_validators.is_positive_integer, allow_none=True),
            'threads': base_validators.is_integer,
            'processors': base_validators.is_integer,
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'clock_speed': transformers.clock_speed,
            'vm_name': partial(base_transformers.make_lowercase, field_name='zone_name', allow_none=True),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_solaris_zones,
    },
    # Unknown
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Unknown',
            'manufacturer': 'Amazon EC2',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_amazon_cloud,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Unknown',
            'manufacturer': 'VMware, Inc.',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                allow_none=True,
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name', allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                allow_none=True,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_vmware_virtual,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Unknown',
            'manufacturer__notin': ('Amazon EC2', 'VMware, Inc.'),
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_unknown,
    },
    # nPar
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and NparConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'nPar',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'partial_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'partial_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_npar,
    },
    # vPar
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VparConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'vPar',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'partial_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'partial_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_vpar,
    },
    # WPAR
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, PhysicalConfiguration, CpuPoolConfiguration and WparConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'WPAR',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'clock_speed': partial(base_validators.is_float, allow_none=True),
            'cores': partial(base_validators.is_positive_integer, allow_none=True),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'clock_speed': transformers.clock_speed,
            'serial_number': transformers.lpar_host_serial_number,
            'cores': partial(base_transformers.make_integer, field_name='number_of_active_cores', allow_none=True),
            'threads': transformers.threads_per_core_virtual,
            'vm_name': partial(base_transformers.make_lowercase, field_name='partition_name', allow_none=True),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_wpar,
    },
    # Hyper-V
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Hyper-V',
            'hosted_in__notin': ['Microsoft Azure', None],
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'partial_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'partial_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_hyperv,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Hyper-V',
            'hosted_in': 'Microsoft Azure',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_hyperv_azure,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Hyper-V',
            'hosted_in': None,
            'location__notregex': r'(AZURE|Azure|azure)',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'partial_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'partial_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_hyperv,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Hyper-V',
            'hosted_in': None,
            'location__regex': r'(AZURE|Azure|azure)',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_hyperv_azure,
    },
    # Linux KVM
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Linux KVM',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'threads': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'threads': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_linux_kvm,
    },
    # Oracle VM
    {
        'name': 'AbstractMachine, SoftwareComponent, OvmConfiguration and VirtualConfiguration from VirtualDevicesAndClusters',
        'model_class': fnms.VirtualDevicesAndClusters,
        'filters': {
            'type': 'Virtual machine',
            'vm_type': 'Oracle VM',
        },
        'validators': {
            'name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'cores': partial(base_validators.is_integer, allow_none=True),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name', allow_none=True),
            'cpu_affinity': partial(base_transformers.noop, field_name='cpu_affinity'),
            'cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            '_id': transformers.related_objects_virtual,
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_virtual_devices_and_clusters_ovm,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from InventoryDevice remote device type',
        'model_class': fnms.InventoryDevice,
        'filters': {
            'inventory_device_type__in': ('Remote Device', 'VDI Template', 'Container image'),
            'inventory_device_name__ne': None,
        },
        'validators': {
            'inventory_device_name': validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_inventory_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'inventory_device_name': transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'corporate_structure': partial(base_transformers.make_tag, key='corporate_structure', allow_none=True),
            'last_inventory_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_inventory_device_type_remote_device,
    },
]

OSW_TRANSFORMATIONS = [
    {
        'name': 'AbstractMachines from physical_server_name in OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'physical_server_name__ne': None,
        },
        'validators': {
            'physical_server_name': base_validators.host_name,
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachines from virtual_server_name in OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtual_server_name__ne': None,
        },
        'validators': {
            'virtual_server_name': base_validators.host_name,
        },
        'transformers': {
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'Check if virtualization/partitioning technology type is a handled type',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology__ne': None,
        },
        'validators': {
            'virtualization_or_partitioning_technology': partial(
                base_validators.is_one_of,
                values=lookup_tables.fnms.vm_type.VIRTUALIZATION_PARTITIONING_TECHNOLOGY_OSW,
            ),
        },
        'transformers': {
            'virtualization_or_partitioning_technology': partial(
                base_transformers.noop,
                field_name='virtualization_or_partitioning_technology',
            ),
        },
        'loader': loaders.fnms_dummy_loader,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'physical_server_name__ne': None,
            'virtual_server_name': None,
            'server_model__ne': None,
        },
        'validators': {
            'physical_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'server_model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
            'processor_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'processor_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'total_number_of_processors_or_sockets': base_validators.is_integer,
            'cores_per_processor': base_validators.is_integer,
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'server_model': partial(base_transformers.lookup, table=lookup_tables.machine_models.PHYSICAL_MODELS),
            'processor_model': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'processor_speed_mhz': transformers.clock_speed,
            'total_number_of_processors_or_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
            ),
            'cores_per_processor': partial(base_transformers.make_integer, field_name='number_of_cores'),
        },
        'loader': loaders.fnms_oracle_server_worksheet_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'physical_server_name__ne': None,
            'virtual_server_name': None,
            'server_model': None,
        },
        'validators': {
            'physical_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_physical_unknown_hardware,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, CloudConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'AWS EC2',
        },
        'validators': {
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'server_model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.CLOUD_MODELS,
                table_name='machine_models.CLOUD_MODELS',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'server_model': partial(base_transformers.lookup, table=lookup_tables.machine_models.CLOUD_MODELS),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_aws_ec2,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, HypervConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'Hyper-V',
        },
        'validators': {
            'physical_server_name': partial(base_validators.host_name, allow_none=True),
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'physical_cores': base_validators.is_integer,
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'physical_cores': partial(base_transformers.make_integer, field_name='number_of_logical_processors'),
        },
        'loader': loaders.fnms_oracle_server_worksheet_hyper_v,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, LparConfiguration, PhysicalConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'LPAR',
        },
        'validators': {
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'server_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
            'processor_model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'processor_speed_mhz': partial(base_validators.is_float, allow_none=True),
            'physical_cores': base_validators.is_integer,
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='serial_number'),
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'server_model': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
            ),
            'processor_model': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'processor_speed_mhz': transformers.clock_speed,
            'physical_cores': partial(base_transformers.make_integer, field_name='number_of_active_cores'),
        },
        'loader': loaders.fnms_oracle_server_worksheet_lpar,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, ZoneConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'Zone',
        },
        'validators': {
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'physical_cores': base_validators.is_integer,
        },
        'transformers': {
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'physical_cores': partial(base_transformers.make_integer, field_name='number_of_logical_processors'),
        },
        'loader': loaders.fnms_oracle_server_worksheet_solaris_zone,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, VmwareVirtualConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'VMware',
        },
        'validators': {
            'physical_server_name': partial(base_validators.host_name, allow_none=True),
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_vmware,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'Linux KVM',
        },
        'validators': {
            'physical_server_name': base_validators.host_name,
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'physical_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_linux_kvm,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtualization_or_partitioning_technology': 'Unknown',
        },
        'validators': {
            'physical_server_name': base_validators.is_none,
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_virtualization_unknown,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, DbInstance, Database and DbFeature from OracleServerWorksheet',
        'model_class': fnms.OracleServerWorksheet,
        'filters': {
            'virtual_server_name__ne': None,
            'virtualization_or_partitioning_technology': None,
        },
        'validators': {
            'physical_server_name': base_validators.is_none,
            'virtual_server_name': base_validators.host_name,
            'db_instance_name': validators.databases_and_instance,
            'environment_usage': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.environment.ENVIRONMENT,
                table_name='lookup_tables.environment.ENVIRONMENT',
            ),
            'options_and_mgmt_packs_in_use': validators.options_and_packs_in_use,
            'product_version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
            ),
            'product_edition': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
                allow_none=True,
            ),
            'software_installation_date': base_validators.is_date_or_null,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'virtual_server_name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_instance_name': transformers.databases_and_instance,
            'environment_usage': partial(base_transformers.lookup, table=lookup_tables.environment.ENVIRONMENT),
            'options_and_mgmt_packs_in_use': transformers.options_and_packs_in_use,
            'product_version': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
            'product_edition': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
                allow_none=True,
            ),
            'software_installation_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': loaders.fnms_oracle_server_worksheet_virtualization_unknown,
    },
]
