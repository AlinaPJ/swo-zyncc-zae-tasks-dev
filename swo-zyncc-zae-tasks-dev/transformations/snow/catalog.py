# %%
from functools import partial

from zae_data_models import infrastructure, snow

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.azure_exports import transformers as azure_exports_transformers
from transformations.azure_exports import validators as azure_exports_validators
from transformations.snow import loaders, transformers, validators

TRANSFORMATIONS = [
    # Transformation for ApplicationsPerComputer
    {
        'name': 'SoftwareComponent and AbstractMachine from Applications per Computer',
        'model_class': snow.ApplicationsPerComputer,
        'validators': {
            'computer_name': base_validators.host_name,
            'application': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('application_manufacturer', 'application'),
                table_name='installed_software_components.SOFTWARE_COMPONENTS',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='lookup_tables.operating_system.OPERATING_SYSTEMS',
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'application': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('application_manufacturer', 'application'),
            ),
            'operating_system': partial(
                base_transformers.lookup,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.snow_applications_per_computer,
    },
    # Transformation for FilesPerComputer
    {
        'name': 'SoftwareComponent and AbstractMachine from Files per Computer with Application Manufacturer',
        'model_class': snow.FilesPerComputer,
        'filters': {
            'application_manufacturer__ne': None,
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'application': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE,
                fields=('application_manufacturer', 'application', 'file_description', 'product_version', 'version'),
                table_name='snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE',
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'application': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE,
                fields=('application_manufacturer', 'application', 'file_description', 'product_version', 'version'),
            ),
        },
        'loader': loaders.snow_files_per_computer,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from Files per Computer without Application Manufacturer',
        'model_class': snow.FilesPerComputer,
        'filters': {
            'application_manufacturer': None,
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'application': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE,
                fields=('manufacturer_file', 'application', 'file_description', 'product_version', 'version'),
                table_name='snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE',
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'application': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.snow.snow_files_per_computer.FILES_PER_COMPUTER_SOFTWARE,
                fields=('manufacturer_file', 'application', 'file_description', 'product_version', 'version'),
            ),
        },
        'loader': loaders.snow_files_per_computer,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from AllJavaInstallations',
        'model_class': snow.AllJavaInstallations,
        'filters': {
            'vendor__ne': None,
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'vendor': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('vendor', 'product_name', 'full_version'),
                table_name='generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION',
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'vendor': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('vendor', 'product_name', 'full_version'),
            ),
        },
        'loader': loaders.snow_all_java_installations,
    },
    # Transformation for PhysicalAndVirtualServersPerDatacenter
    # Filter 1: host_computer_name equals None or not equal to None
    # Filter 2: hypervisor_type equals 'Microsoft Hyper-V', 'VMware vSphere', None or 'Other', or does not equal any of these
    # Filter 3: for 'Other' only, virtual equals 'No' (without host) or 'Yes' (with host); any other combination
    # (e.g. a missing Virtual column) is reported by the 'Other' check sections below
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name__ne': None,
            'hypervisor_type': 'Microsoft Hyper-V',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_hyper_v_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, VirtualConfiguration and HypervConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name': None,
            'hypervisor_type': 'Microsoft Hyper-V',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'processors': base_validators.is_positive_integer,
            'host_cores': base_validators.is_integer,
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'host_cores': transformers.host_cores,
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_hyper_v_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name__ne': None,
            'hypervisor_type': 'VMware vSphere',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_vmware_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, VirtualConfiguration and VmwareVirtualConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name': None,
            'hypervisor_type': 'VMware vSphere',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'processors': base_validators.is_positive_integer,
            'host_cores': partial(base_validators.is_integer, allow_none=True),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'host_cores': transformers.host_cores,
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_vmware_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name__ne': None,
            'hypervisor_type': None,
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_unknown_technology_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu and VirtualConfiguration from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name': None,
            'hypervisor_type': None,
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'processors': base_validators.is_positive_integer,
            'host_cores': base_validators.is_integer,
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'host_cores': transformers.host_cores,
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_unknown_technology_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from PhysicalAndVirtualServersPerDatacenter (hypervisor type Other)',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name__ne': None,
            'hypervisor_type': 'Other',
            'virtual': 'Yes',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_unknown_technology_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu and VirtualConfiguration from PhysicalAndVirtualServersPerDatacenter (hypervisor type Other)',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name': None,
            'hypervisor_type': 'Other',
            'virtual': 'No',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'processors': base_validators.is_positive_integer,
            'host_cores': base_validators.is_integer,
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_validators.is_boolean,
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'host_cores': transformers.host_cores,
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.physical_and_virtual_servers_per_datacenter_unknown_technology_physical,
    },
    {
        'name': 'Hypervisor type check from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'hypervisor_type__notin': lookup_tables.snow.snow_transformation_filters.PHYSICAL_AND_VIRTUAL_SERVERS_PER_DATACENTER_HYPERVISORS,
        },
        'validators': {
            'hypervisor_type': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # 'Other' is only supported for virtual machines with a host and physical machines without a host,
    # so the other combinations (including a missing Virtual column) must not be silently skipped.
    {
        'name': 'Virtual check for hypervisor type Other with host from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name__ne': None,
            'hypervisor_type': 'Other',
            'virtual__ne': 'Yes',
        },
        'validators': {
            'hypervisor_type': partial(
                base_validators.raise_validation_error_custom,
                message="with a host computer name is only supported when 'Virtual' is 'Yes'. "
                'Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    {
        'name': 'Virtual check for hypervisor type Other without host from PhysicalAndVirtualServersPerDatacenter',
        'model_class': snow.PhysicalAndVirtualServersPerDatacenter,
        'filters': {
            'host_computer_name': None,
            'hypervisor_type': 'Other',
            'virtual__ne': 'No',
        },
        'validators': {
            'hypervisor_type': partial(
                base_validators.raise_validation_error_custom,
                message="without a host computer name is only supported when 'Virtual' is 'No'. "
                'Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for AllDatacenters
    # Each row contains a (datacenter, host, VM) triple.
    # datacenter_platform discriminates hypervisor type.
    # Host metadata (host_processor_count, host_total_core_count, etc.) is repeated on every VM row.
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine, Cpu, VirtualConfiguration and HypervConfiguration from AllDatacenters (Hyper-V)',
        'model_class': snow.AllDatacenters,
        'filters': {
            'host_computer_name__ne': None,
            'virtual_machine__ne': None,
            'datacenter_platform__in': lookup_tables.snow.snow_transformation_filters.ALL_DATACENTERS_HYPER_V_PLATFORMS,
        },
        'validators': {
            'virtual_machine': validators.all_datacenters_virtual_machine,
            'host_processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'host_processor_count': base_validators.is_positive_integer,
            'host_total_core_count': base_validators.is_integer,
            'host_logical_processor_count': partial(base_validators.is_integer, allow_none=True),
            'host_operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'host_last_scan_date': base_validators.is_date_or_null,
            'vm_last_scan_date': base_validators.is_date_or_null,
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
            'drs_enabled': partial(base_validators.is_boolean, allow_none=True),
            'high_availability_enabled': partial(base_validators.is_boolean, allow_none=True),
        },
        'transformers': {
            'virtual_machine': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'host_processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'host_processor_count': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'host_total_core_count': transformers.all_datacenters_host_cores,
            'host_operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': transformers.positive_logical_processors,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'host_last_scan_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'vm_last_scan_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'drs_enabled': partial(
                base_transformers.make_boolean,
                field_name='distributed_resource_scheduler_enabled',
                allow_none=True,
            ),
            'high_availability_enabled': partial(
                base_transformers.make_boolean,
                field_name='high_availability_enabled',
                allow_none=True,
            ),
        },
        'loader': loaders.all_datacenters_hyper_v,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from AllDatacenters (Microsoft Azure)',
        'model_class': snow.AllDatacenters,
        'filters': {
            'host_computer_name__ne': None,
            'virtual_machine__ne': None,
            'datacenter_platform': 'Microsoft Azure',
        },
        'validators': {
            'virtual_machine': validators.all_datacenters_virtual_machine,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'vm_last_scan_date': base_validators.is_date_or_null,
            'host_last_scan_date': base_validators.is_date_or_null,
            'power_state': azure_exports_validators.azure_power_state,
            'vm_model': validators.all_datacenters_azure_vm_model,
        },
        'transformers': {
            'virtual_machine': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'logical_processors': transformers.azure_logical_processors,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'vm_last_scan_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'host_last_scan_date': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'power_state': azure_exports_transformers.azure_power_state,
            'vm_model': transformers.all_datacenters_azure_vm_model,
        },
        'loader': loaders.all_datacenters_azure,
    },
    {
        'name': 'Datacenter platform check from AllDatacenters',
        'model_class': snow.AllDatacenters,
        'filters': {
            'datacenter_platform__notin': lookup_tables.snow.snow_transformation_filters.ALL_DATACENTERS_PLATFORMS
            | {None},
        },
        'validators': {
            'datacenter_platform': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for AllComputers
    {
        'name': 'AbstractMachine from AllComputers',
        'model_class': snow.AllComputers,
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    # Filter 1: virtual equals 'Yes' or 'No'
    # Filter 2 for virtual 'No': hypervisor equals 'Microsoft Hyper-V' or None
    {
        'name': 'AbstractMachine, SoftwareComponent, Cpu, PhysicalMachine, VirtualConfiguration and HypervConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': 'Microsoft Hyper-V',
            'computer_types': None,
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': base_validators.is_integer,
            'cores_per_processor': validators.cores_per_processor,
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_hyper_v_physical,
    },
    # Filter 3: operating_system_normalized contains and does not contain 'VMware ESXi' and 'Solaris 1'
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, VmwareVirtualConfiguration, Cpu and PhysicalMachine from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system_normalized__like': '%VMware ESXi%',
            'computer_types': None,
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_esxi_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, VmwareVirtualConfiguration, Cpu and PhysicalMachine from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system__like': '%VMware ESXi%',
            'computer_types': None,
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_esxi_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, ZoneConfiguration, Cpu and PhysicalMachine from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system_normalized__like': '%Solaris 1%',
            'computer_types': None,
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_solaris_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, ZoneConfiguration, Cpu and PhysicalMachine from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system__like': '%Solaris 1%',
            'computer_types': None,
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_solaris_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, Cpu and PhysicalMachine from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system_normalized__notregex': '(VMware ESXi|Solaris 1)',
            'computer_types__in': ['Notebook', 'Desktop', 'Physical Server', None],
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, Cpu and PhysicalMachine from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system__notregex': '(VMware ESXi|Solaris 1)',
            'computer_types__in': ['Notebook', 'Desktop', 'Physical Server', None],
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(validators.cores_per_processor, allow_none=True),
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_physical,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system_normalized__notregex': '(VMware ESXi|Solaris 1)',
            'computer_types': None,
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_unknown_hardware,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor': None,
            'operating_system__notregex': '(VMware ESXi|Solaris 1)',
            'computer_types': None,
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_unknown_hardware,
    },
    {
        'name': 'Hypervisor Physical type check from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'No',
            'hypervisor__notin': lookup_tables.snow.snow_transformation_filters.ALL_COMPUTERS_PHYSICAL_HYPERVISORS,
            'computer_types': None,
        },
        'validators': {
            'hypervisor': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Filter 2 for virtual 'Yes': hypervisor equals 'VMware Virtual Platform', 'Microsoft Hyper-V', ['Microsoft Azure', 'Amazon EC2']
    # or ['Citrix XenServer', 'Red Hat KVM Virtual Platform', 'Oracle Virtual Platform', 'Red Hat Enterprise Virtualization', None]
    # TODO: update taskrunner and transformations for the virtualisation technologies above that can not be differentiated in data model elements
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor__in': ('Microsoft Azure', 'Amazon EC2'),
            'computer_types__in': ['Virtual Server', 'Virtual Desktop (VDI)', None],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_cloud_hypervisor,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, HypervConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': 'Microsoft Hyper-V',
            'computer_types__in': ['Virtual Workstation', None],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_hyper_v_hypervisor_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': 'VMware Virtual Platform',
            'computer_types': None,
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_vmware_hypervisor_virtual,
    },
    {
        'name': 'AbstractMachine, ZoneConfiguration and SoftwareComponent from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': 'Solaris Zones',
            'computer_types': None,
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_solaris_hypervisor,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor__in': (
                'Citrix XenServer',
                'Oracle Virtual Platform',
                'Parallels Virtual Platform',
                'Red Hat Enterprise Virtualization',
                'Red Hat KVM Virtual Platform',
                'oVirt',
            ),
            'computer_types': None,
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_virtualization_hypervisor_virtual,
    },
    {
        'name': 'Hypervisor Virtual type check from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor__notin': lookup_tables.snow.snow_transformation_filters.ALL_COMPUTERS_VIRTUAL_HYPERVISORS,
            'computer_types': None,
        },
        'validators': {
            'hypervisor': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Virtual machines without a hypervisor value: the technology is derived from manufacturer and model,
    # similar to AllVirtualServers. Models containing 'Azure' are routed to CloudConfiguration first and
    # excluded from the other sections.
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers without hypervisor (Azure model)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'model__like': '%Azure%',
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.CLOUD_MODELS,
                table_name='machine_models.CLOUD_MODELS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': transformers.azure_cloud_model,
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_cloud_hypervisor,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers without hypervisor (Amazon)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__in': ('Amazon EC2', 'Amazon.com, Inc.'),
            'model__notlike': '%Azure%',
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_cloud_hypervisor,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from AllComputers without hypervisor',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__regex': '[Vv][Mm][Ww][Aa][Rr][Ee]',
            'model__notlike': '%Azure%',
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_vmware_hypervisor_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from AllComputers without hypervisor',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__in': ('Microsoft', 'Microsoft Corporation'),
            'model__in': ('Microsoft Virtual Platform HyperV', 'Virtual Machine'),
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_hyper_v_hypervisor_virtual,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllComputers without hypervisor',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__in': lookup_tables.snow.snow_transformation_filters.ALL_COMPUTERS_GENERIC_VIRTUAL_MANUFACTURERS,
            'model__notlike': '%Azure%',
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_virtualization_hypervisor_virtual,
    },
    {
        'name': 'Model check for Microsoft manufacturers without hypervisor from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__in': ('Microsoft', 'Microsoft Corporation'),
            'model__notin': ('Microsoft Virtual Platform HyperV', 'Virtual Machine'),
            'model__notlike': '%Azure%',
        },
        'validators': {
            'model': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    {
        'name': 'Manufacturer check for virtual machines without hypervisor from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': 'Yes',
            'hypervisor': None,
            'computer_types': None,
            'manufacturer__notin': (
                'Amazon EC2',
                'Amazon.com, Inc.',
                'Microsoft',
                'Microsoft Corporation',
                *lookup_tables.snow.snow_transformation_filters.ALL_COMPUTERS_GENERIC_VIRTUAL_MANUFACTURERS,
            ),
            'manufacturer__notregex': '[Vv][Mm][Ww][Aa][Rr][Ee]',
            'model__notlike': '%Azure%',
        },
        'validators': {
            'manufacturer': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # For variants of the All Computers without a 'Virtual' Column in the data, we use 'ComputerTypes' when available
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, VmwareVirtualConfiguration, Cpu and PhysicalMachine from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system_normalized__like': '%VMware ESXi%',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': base_validators.is_integer,
            'cores_per_processor': validators.cores_per_processor,
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_esxi_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, VmwareVirtualConfiguration, Cpu and PhysicalMachine from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system__like': '%VMware ESXi%',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': base_validators.is_integer,
            'cores_per_processor': validators.cores_per_processor,
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_esxi_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, Cpu and PhysicalMachine from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system_normalized__notregex': 'VMware ESXi',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': validators.cores_per_processor,
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_physical,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, Cpu and PhysicalMachine from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system__notregex': 'VMware ESXi',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': validators.cores_per_processor,
            'processor_speed': partial(base_validators.is_processor_speed, allow_none=True),
            'processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'cores_per_processor': transformers.cores_per_processor,
            'processor_speed': partial(base_transformers.processor_speed, allow_none=True),
            'processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_physical,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system_normalized__notregex': 'VMware ESXi',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__notin': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_unknown_hardware,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from AllComputers (original operating system fallback)',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': None,
            'operating_system__notregex': 'VMware ESXi',
            'computer_types__in': ['Desktop', 'Notebook', 'Physical Host', 'Physical Server'],
            'operating_system_normalized__in': [None, ''],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_no_hypervisor_unknown_hardware,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': 'Microsoft Azure',
            'computer_types__in': ['Virtual Desktop (VDI)', 'Virtual Server', 'Virtual Workstation'],
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'operating_system_normalized': validators.all_computers_operating_system,
            'ip_address': validators.is_ip_address,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_cloud_hypervisor,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, HypervConfiguration from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'hypervisor': 'Microsoft Hyper-V',
            'computer_types': 'Virtual Server',
        },
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
            'host_computer_name': base_validators.host_name,
            'operating_system_normalized': validators.all_computers_operating_system,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
            'architecture': base_validators.bitness,
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
            'host_computer_name': base_transformers.process_host_name,
            'operating_system_normalized': transformers.all_computers_operating_system,
            'ip_address': partial(transformers.ip_address, model_class=snow.AllComputers),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
            'architecture': base_transformers.bitness,
        },
        'loader': loaders.all_computers_hyper_v_hypervisor_virtual,
    },
    {
        'name': 'Combined ComputerTypes and Hypervisor check from AllComputers',
        'model_class': snow.AllComputers,
        'filters': {
            'virtual': None,
            'computer_types__ne': None,
        },
        'validators': {
            'computer_types': validators.combined_lookup_computer_types_hypervisor,
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for AllVirtualServers
    {
        'name': 'AbstractMachine from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'validators': {
            'computer_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
                ignore_empty=True,
            ),
        },
        'transformers': {
            'computer_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain_name',
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    # Filter 1: hypervisor equals 'Citrix XenServer', 'Microsoft Hyper-V', 'VMware Virtual Platform' or None
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllVirtualServers with hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor__in': [
                'Citrix XenServer',
                'oVirt',
                'Parallels Virtual Platform',
                'Red Hat Enterprise Virtualization',
            ],
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_generic_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and ZoneConfiguration from AllVirtualServers with hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': 'Solaris Zones',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_solaris_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from AllVirtualServers with hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': 'Microsoft Hyper-V',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_hyper_v_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from AllVirtualServers with hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': 'VMware Virtual Platform',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_vmware_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllVirtualServers with hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor__in': ['Amazon EC2', 'Microsoft Azure'],
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'operating_system': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
                allow_none=True,
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                allow_none=True,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
                allow_none=True,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_cloud,
    },
    {
        'name': 'Hypervisor Virtual type check from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor__notin': lookup_tables.snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_HYPERVISORS,
        },
        'validators': {
            'hypervisor': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Filter 2 for hypervisor None: manufacturer equals ['VMware, Inc.', 'VMware inc'], ['Amazon.com, Inc.', 'Amazon EC2'],
    # ['innotek GmbH', 'Nutanix', 'Red Hat', 'Xen'], 'Microsoft Corporation' with model (not) equal to 'Virtual Machine',
    # 'Microsoft' with model (not) equal to 'Azure' and 'Microsoft Virtual Platform HyperV'.
    # TODO: update taskrunner and transformations for the virtualisation technologies above that can not be differentiated in data model elements
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareVirtualConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer__in': ('VMware, Inc.', 'VMware inc'),
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_vmware_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer__in': (
                'Nutanix',
                'Open Virtualization Alliance',
                'Oracle Corporation/Innotek GmbH',
                'Parallels Software International Inc.',
                'Red Hat',
                'Xen',
                'innotek GmbH',
            ),
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_generic_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer__in': ('Amazon.com, Inc.', 'Amazon EC2'),
        },
        'validators': {
            'computer_name': base_validators.host_name,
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
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_cloud,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Microsoft Corporation',
            'model': 'Virtual Machine',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_generic_virtualisation,
    },
    {
        'name': 'Model check for manufacturer Microsoft Corporation from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Microsoft Corporation',
            'model__ne': 'Virtual Machine',
        },
        'validators': {
            'model': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and HypervConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Microsoft',
            'model': 'Microsoft Virtual Platform HyperV',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_hyper_v_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Microsoft',
            'model': 'Azure',
        },
        'validators': {
            'computer_name': base_validators.host_name,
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
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_cloud,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VmwareConfiguration from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Apple Inc.',
            'model__like': '%VMware%',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'host_computer_name': partial(base_validators.host_name, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'host_computer_name': partial(base_transformers.process_host_name, allow_none=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_vmware_virtualisation,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from AllVirtualServers without hypervisor',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'HP',
        },
        'validators': {
            'computer_name': base_validators.host_name,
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
            'ip_address': validators.is_ip_address,
            'virtual_cores': partial(base_validators.is_integer),
            'last_scanned': base_validators.is_date_or_null,
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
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
            'ip_address': partial(transformers.ip_address, model_class=snow.AllVirtualServers),
            'virtual_cores': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
            'last_scanned': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.snow.last_scanned_date.RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.all_virtual_servers_hp_physical,
    },
    {
        'name': 'Model check for manufacturer Microsoft from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Microsoft',
            'model__notin': ['Microsoft Virtual Platform HyperV', 'Azure'],
        },
        'validators': {
            'model': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    {
        'name': 'Model check for manufacturer Apple Inc. from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer': 'Apple Inc.',
            'model__notlike': '%VMware%',
        },
        'validators': {
            'model': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    {
        'name': 'Manufacturer check for manufacturer Microsoft from AllVirtualServers',
        'model_class': snow.AllVirtualServers,
        'filters': {
            'hypervisor': None,
            'manufacturer__notin': lookup_tables.snow.snow_transformation_filters.ALL_VIRTUAL_SERVERS_MANUFACTURERS,
        },
        'validators': {
            'manufacturer': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for ApplicationsPerDevice
    {
        'name': 'SoftwareComponent and AbstractMachine from Applications per Device',
        'model_class': snow.ApplicationsPerDevice,
        'validators': {
            'device_computer': partial(base_validators.host_name, strip_trailing_hyphen=True, ignore_empty=True),
            'application': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('application_manufacturer', 'application'),
                table_name='installed_software_components.SOFTWARE_COMPONENTS',
            ),
        },
        'transformers': {
            'device_computer': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'application': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('application_manufacturer', 'application'),
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.snow_applications_per_device,
    },
    # Transformation for DeploymentCheck
    {
        'name': 'AbstractMachine without host_computer_name from DeploymentCheck',
        'model_class': snow.DeploymentCheck,
        'filters': {
            'host_computer_name': None,
            'source__in': ('Active Directory', 'Virtual Management Option', None),
        },
        'validators': {
            'computer_name': partial(base_validators.host_name, strip_trailing_hyphen=True, ignore_empty=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
        },
        'loader': loaders.deployment_check_without_host,
    },
    {
        'name': 'AbstractMachine and CloudConfiguration from DeploymentCheck (Azure)',
        'model_class': snow.DeploymentCheck,
        'filters': {
            'source': 'Azure',
        },
        'validators': {
            'computer_name': partial(base_validators.host_name, strip_trailing_hyphen=True, ignore_empty=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'power_state': partial(azure_exports_validators.azure_power_state, allow_none=True),
        },
        'transformers': {
            'computer_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'power_state': partial(azure_exports_transformers.azure_power_state, allow_none=True),
        },
        'loader': loaders.deployment_check_cloud,
    },
    {
        'name': 'AbstractMachine with host_computer_name from DeploymentCheck',
        'model_class': snow.DeploymentCheck,
        'filters': {
            'host_computer_name__ne': None,
            'source__in': ('Active Directory', 'Virtual Management Option', None),
        },
        'validators': {
            'computer_name': partial(base_validators.host_name, strip_trailing_hyphen=True, ignore_empty=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'host_computer_name': partial(base_validators.host_name, strip_trailing_hyphen=True, ignore_empty=True),
            'power_state': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='lookup_tables.powerstates.POWERSTATES',
                allow_none=True,
            ),
        },
        'transformers': {
            'computer_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'host_computer_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'power_state': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
        },
        'loader': loaders.deployment_check_with_host,
    },
    {
        'name': 'Source check from DeploymentCheck (with host)',
        'model_class': snow.DeploymentCheck,
        'filters': {
            'source__notin': lookup_tables.snow.snow_transformation_filters.DEPLOYMENT_CHECK_SOURCES,
        },
        'validators': {
            'source': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for MicrosoftSqlServerHardwareComparison
    {
        'name': 'AbstractMachine and SoftwareComponent for virtual machines from MicrosoftSqlServerHardwareComparison',
        'model_class': snow.MicrosoftSqlServerHardwareComparison,
        'filters': {
            'virtual': 'Yes',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'application_name': validators.is_sql_server_application_name,
            'logical_processors': partial(base_validators.is_positive_integer, allow_none=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'application_name': transformers.lookup_sql_server_application_name,
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.microsoft_sql_server_hardware_comparison_virtual,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent for physical machines from MicrosoftSqlServerHardwareComparison',
        'model_class': snow.MicrosoftSqlServerHardwareComparison,
        'filters': {
            'virtual': 'No',
        },
        'validators': {
            'computer_name': base_validators.host_name,
            'application_name': validators.is_sql_server_application_name,
            'processors': base_validators.is_positive_integer,
            'total_cores': base_validators.is_integer,
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'computer_name': base_transformers.process_host_name,
            'application_name': transformers.lookup_sql_server_application_name,
            'processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'total_cores': transformers.number_of_cores,
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.microsoft_sql_server_hardware_comparison_physical,
    },
    {
        'name': 'Virtual check from MicrosoftSqlServerHardwareComparison',
        'model_class': snow.MicrosoftSqlServerHardwareComparison,
        'filters': {
            'virtual__notin': ['Yes', 'No'],
        },
        'validators': {
            'virtual': partial(
                base_validators.raise_validation_error_custom,
                message='is not supported. Please investigate this scenario and extend the transformations',
            ),
        },
        'loader': loaders.dummy_loader,
    },
    # Transformation for VirtualMachineHostHistory
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from VirtualMachineHostHistory',
        'model_class': snow.VirtualMachineHostHistory,
        'validators': {
            'virtual_machine_name': validators.virtual_machine_already_in_all_computers,
            'host_computer_name': base_validators.host_name,
        },
        'transformers': {
            'virtual_machine_name': base_transformers.process_host_name,
            'host_computer_name': base_transformers.process_host_name,
            'datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name', allow_none=True),
        },
        'loader': loaders.virtual_machine_host_history,
    },
    # Transformation for AllUsers
    {
        'name': 'Individual from AllUsers',
        'model_class': snow.AllUsers,
        'validators': {
            'user': base_validators.is_not_none,
        },
        'transformers': {
            'full_name': partial(
                transformers.split_full_name,
                first_name_field='first_name',
                last_name_field='last_name',
            ),
            'location': partial(base_transformers.make_lowercase, field_name='city', allow_none=True),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.load_all_users,
    },
    # Transformation from AllDevices
    {
        'name': 'AbstractMachine from AllDevices',
        'model_class': snow.AllDevices,
        'validators': {
            'device_computer': base_validators.host_name,
        },
        'transformers': {
            'device_computer': base_transformers.process_host_name,
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.load_all_devices,
    },
    # Transformation for ApplicationsPerUser
    {
        'name': 'Individual and GenericUser from ApplicationsPerUser',
        'model_class': snow.ApplicationsPerUser,
        'validators': {
            'name': base_validators.is_not_none,
            'email_address': base_validators.is_email_address,
        },
        'transformers': {
            'name': partial(
                transformers.split_full_name,
                first_name_field='first_name',
                last_name_field='last_name',
                extract_brackets=True,
            ),
            'email_address': partial(
                base_transformers.make_lowercase,
                field_name='email_address',
                allow_none=True,
            ),
            'user_type': partial(
                base_transformers.make_lowercase,
                field_name='user_type',
                allow_none=True,
            ),
            'organisation': partial(base_transformers.make_tag, key='organisation', allow_none=True),
        },
        'loader': loaders.load_applications_per_user,
    },
]
