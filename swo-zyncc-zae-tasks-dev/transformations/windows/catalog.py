# %%
from functools import partial

from zae_data_models import infrastructure, relations, windows

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.windows import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine (without known OS) from Win32OperatingSystem',
        'model_class': windows.Win32OperatingSystem,
        'validators': {
            'cs_name': base_validators.host_name,
        },
        'transformers': {
            'cs_name': base_transformers.process_host_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'AbstractMachine and OS (SoftwareComponent) from Win32OperatingSystem',
        'model_class': windows.Win32OperatingSystem,
        'filters': {
            'caption__ne': None,
        },
        'validators': {
            'cs_name': base_validators.host_name,
            'caption': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'caption': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    {
        'name': 'PhysicalMachine from Win32ComputerSystem',
        'model_class': windows.Win32ComputerSystem,
        'validators': {
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'number_of_processors': partial(
                base_validators.is_integer,
                allow_none=True,
            ),
        },
        'transformers': {
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'number_of_processors': partial(base_transformers.make_integer, field_name='number_of_cpus'),
        },
        'loader': loaders.win32_computer_system_physical_information,
    },
    {
        'name': 'VirtualConfiguration from Win32ComputerSystem',
        'model_class': windows.Win32ComputerSystem,
        'validators': {
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
        },
        'transformers': {
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
        },
        'loader': loaders.win32_computer_system_virtual_information,
    },
    {
        'name': 'CloudConfiguration from Win32ComputerSystem',
        'model_class': windows.Win32ComputerSystem,
        'validators': {
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
        },
        'transformers': {
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
        },
        'loader': loaders.win32_computer_system_cloud_information,
    },
    {
        'name': 'AbstractMachine from Win32ComputerSystem that can not be linked to physical, virtual or cloud',
        'model_class': windows.Win32ComputerSystem,
        'validators': {
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
            ),
        },
        'transformers': {
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
            ),
        },
        'loader': loaders.win32_computer_system_unknown_information,
    },
    {
        'name': 'CPU from Win32Processor',
        'model_class': windows.Win32Processor,
        'validators': {
            '_id': validators.related_win32_computer_system_indicates_physical,
            'maximum_clock_speed': base_validators.is_processor_speed,
            'number_of_cores': partial(validators.is_integer_patch_not_available_error, allow_none=True),
            'number_of_logical_processors': partial(validators.is_integer_patch_not_available_error, allow_none=True),
            'name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
        },
        'transformers': {
            'maximum_clock_speed': base_transformers.processor_speed,
            'number_of_cores': partial(
                transformers.is_integer_patch_not_available_error,
                field_name='number_of_cores',
                allow_none=True,
            ),
            'number_of_logical_processors': partial(
                transformers.is_integer_patch_not_available_error,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'name': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
        },
        'loader': loaders.store_win32_processor_information,
    },
    {
        'name': 'AbstractMachine from ComputerName RegistryValue',
        'model_class': windows.RegistryValues,
        'filters': {
            'path': 'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\ComputerName\\ComputerName',
            'name': 'ComputerName',
            'registry_type': 'REG_SZ',
        },
        'validators': {
            'data': base_validators.host_name,
        },
        'transformers': {
            'data': base_transformers.process_host_name,
        },
        'loader': loaders.store_computer_name_registryvalue,
    },
    {
        'name': 'SoftwareComponent, AbstractMachine, and DbInstance from OracleService RegistryValue',
        'model_class': windows.RegistryValues,
        'filters': {
            'path': 'HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\services',
            'name': 'ImagePath',
            'registry_type': 'REG_EXPAND_SZ',
            'data__regex': r'OracleService\w+',
        },
        'validators': {
            'data': validators.contains_oracleservice,
        },
        'transformers': {
            'data': transformers.oracleservice_to_db_instance,
        },
        'loader': loaders.store_records_from_oracleservice_registryvalue,
    },
]

PROCESSES_TRANSFORMATIONS = [
    {
        'name': 'SoftwareComponent from Win32Process (executable)',
        'model_class': windows.Win32Process,
        'validators': {
            'executablepath': partial(
                base_validators.is_in_lookup_or_partial,
                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                table_name='fmw.installation_paths.INSTALLATION_PATHS',
                partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
            ),
        },
        'transformers': {
            'executablepath': partial(
                base_transformers.lookup_or_partial,
                table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
            ),
        },
        'loader': base_loaders.store_software_and_related,
    },
    {
        'name': 'SoftwareComponent from Win32Process (arguments)',
        'model_class': windows.Win32Process,
        'validators': {
            'commandline': validators.win32_process_arguments,
        },
        'transformers': {
            'commandline': transformers.win32_process_arguments,
        },
        'loader': loaders.store_win32_process_arguments,
    },
]
