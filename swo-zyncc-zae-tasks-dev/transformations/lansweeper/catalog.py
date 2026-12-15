# %%
from functools import partial

from zae_data_models import infrastructure, lansweeper

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.lansweeper import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine from AllSoftware',
        'model_class': lansweeper.AllSoftware,
        'validators': {
            'asset_name': partial(base_validators.host_name, strip_trailing_hyphen=True),
        },
        'transformers': {
            'asset_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'SoftwareComponent from AllSoftware',
        'model_class': lansweeper.AllSoftware,
        'validators': {
            'software_name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('software_publisher', 'software_name'),
                table_name='installed_software_components.SOFTWARE_COMPONENTS',
            ),
            'last_active_scan': base_validators.is_date_or_null,
        },
        'transformers': {
            'software_name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('software_publisher', 'software_name'),
            ),
            'last_active_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.store_software_and_db_instance,
    },
    {
        'name': 'AbstractMachine from AllSqlServers',
        'model_class': lansweeper.AllSqlServers,
        'validators': {
            'computer': base_validators.host_name,
        },
        'transformers': {
            'computer': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine, PhysicalMachine, Cpu, SoftwareComponent, DatabaseInstance and Database from physical AllSqlServers',
        'model_class': lansweeper.AllSqlServers,
        'filters': {
            'server_type': 'physical',
            'manufacturer__ne': 'VMware, Inc.',
        },
        'validators': {
            'computer': base_validators.host_name,
            'computer_processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'number_of_cores': partial(base_validators.is_integer, allow_none=True),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'sql_version': validators.combined_version_edition_lookup,
            'last_active_scan': base_validators.is_date_or_null,
            'is_running': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
                allow_none=True,
            ),
            'is_clustered': base_validators.is_boolean,
        },
        'transformers': {
            'computer': base_transformers.process_host_name,
            'computer_processor_type': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.cpu.MODELS,
            ),
            'number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
                allow_none=True,
            ),
            'number_of_cores': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'logical_processors': partial(transformers.threads_per_core, cores_field='number_of_cores'),
            'sql_version': transformers.combined_version_edition_lookup,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'last_active_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
            'is_running': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'is_clustered': partial(base_transformers.make_boolean, field_name='is_clustered'),
            'cluster_name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
        },
        'loader': loaders.store_physical_all_sql_servers,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, DatabaseInstance and Database from physical AllSqlServers',
        'model_class': lansweeper.AllSqlServers,
        'filters': {
            'server_type': 'physical',
            'manufacturer': 'VMware, Inc.',
        },
        'validators': {
            'computer': base_validators.host_name,
            'host_name': partial(base_validators.host_name, allow_none=True),
            'computer_processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'host_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(base_validators.is_integer, allow_none=True),
            'host_number_of_threads': partial(base_validators.is_integer, allow_none=True),
            'sql_version': validators.combined_version_edition_lookup,
            'manufacturer': partial(
                base_validators.is_one_of,
                values=lookup_tables.lansweeper.supported_types.SQL_SERVERS,
            ),
            'last_active_scan': base_validators.is_date_or_null,
            'is_running': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
                allow_none=True,
            ),
            'is_clustered': base_validators.is_boolean,
        },
        'transformers': {
            'computer': base_transformers.process_host_name,
            'host_name': partial(base_transformers.process_host_name, allow_none=True),
            'computer_processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'host_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
                allow_none=True,
            ),
            'cores_per_processor': partial(
                base_transformers.make_integer,
                field_name='number_of_cores',
                allow_none=True,
            ),
            'host_number_of_threads': partial(transformers.threads_per_core, cores_field='host_number_of_cores'),
            'sql_version': transformers.combined_version_edition_lookup,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'last_active_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
            'is_running': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'is_clustered': partial(base_transformers.make_boolean, field_name='is_clustered'),
            'cluster_name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
        },
        'loader': loaders.store_virtual_all_sql_servers,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration, DatabaseInstance and Database from virtual AllSqlServers',
        'model_class': lansweeper.AllSqlServers,
        'filters': {
            'server_type': 'virtual machine',
        },
        'validators': {
            'computer': base_validators.host_name,
            'host_name': partial(base_validators.host_name, allow_none=True),
            'computer_processor_type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'logical_processors': partial(base_validators.is_integer, allow_none=True),
            'host_number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(base_validators.is_integer, allow_none=True),
            'host_number_of_threads': partial(base_validators.is_integer, allow_none=True),
            'sql_version': validators.combined_version_edition_lookup,
            'manufacturer': partial(
                base_validators.is_one_of,
                values=lookup_tables.lansweeper.supported_types.SQL_SERVERS,
            ),
            'last_active_scan': base_validators.is_date_or_null,
            'is_running': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
                allow_none=True,
            ),
            'is_clustered': base_validators.is_boolean,
        },
        'transformers': {
            'computer': base_transformers.process_host_name,
            'host_name': partial(base_transformers.process_host_name, allow_none=True),
            'computer_processor_type': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'host_number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
                allow_none=True,
            ),
            'cores_per_processor': partial(
                base_transformers.make_integer,
                field_name='number_of_cores',
                allow_none=True,
            ),
            'host_number_of_threads': partial(transformers.threads_per_core, cores_field='host_number_of_cores'),
            'sql_version': transformers.combined_version_edition_lookup,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'last_active_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
            'is_running': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
            'is_clustered': partial(base_transformers.make_boolean, field_name='is_clustered'),
            'cluster_name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
        },
        'loader': loaders.store_virtual_all_sql_servers,
    },
    {
        'name': 'AbstractMachine from AllVirtualMachines',
        'model_class': lansweeper.AllVirtualMachines,
        'validators': {
            'asset_name': partial(base_validators.host_name, strip_trailing_hyphen=True),
        },
        'transformers': {
            'asset_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration and VMwareVirtualConfiguration from AllVirtualMachines',
        'model_class': lansweeper.AllVirtualMachines,
        'filters': {
            'host_name': None,
        },
        'validators': {
            'asset_name': partial(base_validators.host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'last_successful_scan': base_validators.is_date_or_null,
            'is_running': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
                allow_none=True,
            ),
        },
        'transformers': {
            'asset_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'last_successful_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
            'is_running': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
        },
        'loader': loaders.store_virtual_no_host_all_virtual_machines,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, VirtualConfiguration virtualisation specific Configuration from AllVirtualMachines',
        'model_class': lansweeper.AllVirtualMachines,
        'filters': {
            'host_name__ne': None,
        },
        'validators': {
            'asset_name': partial(base_validators.host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'virtual_cores': partial(base_validators.is_integer, allow_none=True),
            'host_name': base_validators.host_name,
            'last_successful_scan': base_validators.is_date_or_null,
            'is_running': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.powerstates.POWERSTATES,
                table_name='powerstates.POWERSTATES',
                allow_none=True,
            ),
        },
        'transformers': {
            'asset_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'virtual_cores': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'host_name': base_transformers.process_host_name,
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'last_successful_scan': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
            'is_running': partial(
                base_transformers.lookup,
                table=lookup_tables.powerstates.POWERSTATES,
                allow_none=True,
            ),
        },
        'loader': loaders.store_virtual_with_host_all_virtual_machines,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, PhysicalMachine and Cpu from AllPhysicalServers',
        'model_class': lansweeper.AllPhysicalServers,
        'validators': {
            'asset_name': partial(base_validators.host_name, strip_trailing_hyphen=True),
            'caption': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.machine_models.PHYSICAL_MODELS,
                table_name='machine_models.PHYSICAL_MODELS',
            ),
            'number_of_processors': base_validators.is_integer,
            'cores_per_processor': partial(base_validators.is_integer, allow_none=True),
            'number_of_threads': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'asset_name': partial(base_transformers.process_host_name, strip_trailing_hyphen=True),
            'caption': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'model': partial(base_transformers.lookup_or_empty, table=lookup_tables.machine_models.PHYSICAL_MODELS),
            'number_of_processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_processor': partial(
                base_transformers.make_integer,
                field_name='number_of_cores',
                allow_none=True,
            ),
            'number_of_threads': partial(transformers.threads_per_core, cores_field='cores_per_processor'),
        },
        'loader': loaders.store_all_physical_machines,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration from DcOverview',
        'model_class': lansweeper.DcOverview,
        'filters': {
            'cluster__ne': None,
        },
        'validators': {
            'host': base_validators.host_name,
            'number_of_processors': partial(base_validators.is_integer, allow_none=True),
            'cores_per_processor': partial(base_validators.is_integer, allow_none=True),
            '_id': validators.check_for_potential_virtuals,
        },
        'transformers': {
            'host': base_transformers.process_host_name,
            'cluster': partial(base_transformers.make_lowercase, field_name='cluster_name', allow_none=True),
            'number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
                allow_none=True,
            ),
            'cores_per_processor': partial(
                base_transformers.make_integer,
                field_name='number_of_cores',
                allow_none=True,
            ),
        },
        'loader': loaders.store_dc_overview_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and PhysicalMachine for physical machine types from AllDevices',
        'model_class': lansweeper.AllDevices,
        'validators': {
            'asset_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
                ignore_empty=True,
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'operating_system_ad': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                report_none=False,
            ),
            'ip_address': partial(base_validators.is_ipaddress, allow_none=True, attempt_reconstruction=True),
            'last_successful_discovery': base_validators.is_date_or_null,
        },
        'transformers': {
            'asset_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'operating_system_ad': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'type': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'ip_address': partial(transformers.parse_ip_address, attempt_reconstruction=True),
            'last_successful_discovery': partial(
                transformers.set_lansweeper_reliability,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.store_all_devices_physical_machines,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and VirtualConfiguration for virtual machine types from AllDevices',
        'model_class': lansweeper.AllDevices,
        'validators': {
            'asset_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
                ignore_empty=True,
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'operating_system_ad': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
                report_none=False,
            ),
            'ip_address': partial(base_validators.is_ipaddress, allow_none=True, attempt_reconstruction=True),
            'last_successful_discovery': base_validators.is_date_or_null,
        },
        'transformers': {
            'asset_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'operating_system_ad': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'type': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'ip_address': partial(transformers.parse_ip_address, attempt_reconstruction=True),
            'last_successful_discovery': partial(
                transformers.set_lansweeper_reliability,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.store_all_devices_virtual_machines,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and CloudConfiguration for cloud machine types from AllDevices',
        'model_class': lansweeper.AllDevices,
        'validators': {
            'asset_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
                ignore_empty=True,
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'operating_system_ad': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
                report_none=False,
            ),
            'ip_address': partial(base_validators.is_ipaddress, allow_none=True, attempt_reconstruction=True),
            'last_successful_discovery': base_validators.is_date_or_null,
        },
        'transformers': {
            'asset_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'operating_system_ad': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'type': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'ip_address': partial(transformers.parse_ip_address, attempt_reconstruction=True),
            'last_successful_discovery': partial(
                transformers.set_lansweeper_reliability,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.store_all_devices_cloud_machines,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent for unknown machine types from AllDevices',
        'model_class': lansweeper.AllDevices,
        'validators': {
            'asset_name': partial(
                base_validators.host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
                ignore_empty=True,
            ),
            'operating_system': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'operating_system_ad': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'type': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'ip_address': partial(base_validators.is_ipaddress, allow_none=True, attempt_reconstruction=True),
            'last_successful_discovery': base_validators.is_date_or_null,
        },
        'transformers': {
            'asset_name': partial(
                base_transformers.process_host_name,
                strip_trailing_hyphen=True,
                domain_field='domain',
            ),
            'operating_system': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'operating_system_ad': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'type': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                os_relative_reliability=False,
            ),
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'ip_address': partial(transformers.parse_ip_address, attempt_reconstruction=True),
            'last_successful_discovery': partial(
                transformers.set_lansweeper_reliability,
                table=lookup_tables.fnms.last_inventory_date.LS_RELIABILITIES,
                field_name='_reliability',
            ),
        },
        'loader': loaders.store_all_devices_base,
    },
]
