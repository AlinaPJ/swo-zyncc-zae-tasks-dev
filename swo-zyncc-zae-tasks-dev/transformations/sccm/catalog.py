# %%
from functools import partial

from zae_data_models import sccm

from transformations import base_transformers, base_validators, lookup_tables
from transformations.sccm import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine and PhysicalMachine from sccm.VGsComputerSystem',
        'model_class': sccm.VGsComputerSystem,
        'validators': {
            'name': base_validators.host_name,
            'domain': validators.is_domain_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'number_of_processors': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'domain': transformers.domain_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
            ),
            'number_of_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_cpus',
                allow_none=True,
            ),
            'primary_owner_name': partial(base_transformers.make_tag, key='primary_owner_name', allow_none=True),
        },
        'loader': loaders.v_gs_computer_system_physical_information,
    },
    {
        'name': 'AbstractMachine and VirtualConfiguration from sccm.VGsComputerSystem',
        'model_class': sccm.VGsComputerSystem,
        'validators': {
            'name': base_validators.host_name,
            'domain': validators.is_domain_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'domain': transformers.domain_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='virtual',
            ),
            'primary_owner_name': partial(base_transformers.make_tag, key='primary_owner_name', allow_none=True),
            '_id': transformers.virtual_or_cloud_related_v_r_system,
        },
        'loader': loaders.v_gs_computer_system_virtual_information,
    },
    {
        'name': 'AbstractMachine and CloudConfiguration from sccm.VGsComputerSystem',
        'model_class': sccm.VGsComputerSystem,
        'validators': {
            'name': base_validators.host_name,
            'domain': validators.is_domain_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'domain': transformers.domain_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='cloud',
            ),
            'primary_owner_name': partial(base_transformers.make_tag, key='primary_owner_name', allow_none=True),
        },
        'loader': loaders.v_gs_computer_system_cloud_information,
    },
    {
        'name': 'AbstractMachine from sccm.VGsComputerSystem',
        'model_class': sccm.VGsComputerSystem,
        'validators': {
            'name': base_validators.host_name,
            'domain': validators.is_domain_name,
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'domain': transformers.domain_name,
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='unknown',
                allow_none=True,
            ),
            'primary_owner_name': partial(base_transformers.make_tag, key='primary_owner_name', allow_none=True),
        },
        'loader': loaders.v_gs_computer_system_unknown_information,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from sccm.VGsOperatingSystem',
        'model_class': sccm.VGsOperatingSystem,
        'validators': {
            'resource_id': validators.related_machine_name,
            'caption': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
                table_name='operating_system.OPERATING_SYSTEMS',
            ),
            'manufacturer': validators.operating_system_publisher,
            'os_architecture': base_validators.bitness,
        },
        'transformers': {
            'resource_id': transformers.related_machine_name,
            'caption': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            ),
            'manufacturer': transformers.operating_system_publisher,
            'os_architecture': base_transformers.bitness,
        },
        'loader': loaders.v_gs_operating_system_information,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine and Cpu from sccm.VGsProcessor',
        'model_class': sccm.VGsProcessor,
        'validators': {
            'resource_id': validators.v_gs_computer_system_indicates_physical,
            '_id': validators.singular_processor,
            'system_name': base_validators.host_name,
            'number_of_logical_processors': base_validators.is_integer,
            'number_of_cores': base_validators.is_integer,
            'manufacturer': partial(
                base_validators.is_in_lookup_table_tuple_soft,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('name', 'manufacturer'),
                table_name='cpu.MODELS_MANUFACTURERS',
            ),
            'norm_speed': base_validators.is_processor_speed,
        },
        'transformers': {
            'system_name': base_transformers.process_host_name,
            'number_of_logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
            ),
            'number_of_cores': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'norm_speed': transformers.processor_speed,
            'manufacturer': partial(
                base_transformers.lookup_tuple_or_empty,
                table=lookup_tables.cpu.MODELS_MANUFACTURERS,
                fields=('name', 'manufacturer'),
            ),
            '_id': transformers.threads_per_core,
        },
        'loader': loaders.v_gs_processor_information,
    },
    {
        'name': 'AbstractMachine or AbstractMachine, VirtualConfiguration and SoftwareComponent from sccm.VRSystem',
        'model_class': sccm.VRSystem,
        'validators': {
            'name': base_validators.host_name,
            'full_domain_name': validators.is_domain_name,
            'smbios_guid': partial(base_validators.is_uuid, allow_none=True),
            'virtual_machine_host_name': partial(base_validators.host_name, allow_none=True),
        },
        'transformers': {
            'name': base_transformers.process_host_name,
            'full_domain_name': transformers.domain_name,
            'smbios_guid': partial(base_transformers.uuid, field_name='uuid', allow_none=True),
            'resource_id': transformers.machine_type_distinction,
            'virtual_machine_host_name': partial(base_transformers.process_host_name, allow_none=True),
        },
        'loader': loaders.v_r_system_information,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from sccm.v_ADD_REMOVE_PROGRAMS',
        'model_class': sccm.VAddRemovePrograms,
        'validators': {
            'resource_id': validators.related_machine_name,
            'display_name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.sccm.sccm_software.SCCM_INSTALLED_SOFTWARE,
                fields=('publisher', 'display_name', 'version'),
                table_name='sccm.sccm_software.SCCM_INSTALLED_SOFTWARE',
            ),
        },
        'transformers': {
            'resource_id': transformers.related_machine_name,
            'display_name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.sccm.sccm_software.SCCM_INSTALLED_SOFTWARE,
                fields=('publisher', 'display_name', 'version'),
            ),
        },
        'loader': loaders.v_add_remove_programs,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from sccm.v_GS_SoftwareProduct',
        'model_class': sccm.VGsSoftwareProduct,
        'validators': {
            'resource_id': validators.related_machine_name,
            'product_name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.sccm.sccm_software.SCCM_INSTALLED_SOFTWARE,
                fields=('company_name', 'product_name', 'product_version'),
                table_name='sccm.sccm_software.SCCM_INSTALLED_SOFTWARE',
            ),
        },
        'transformers': {
            'resource_id': transformers.related_machine_name,
            'product_name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.sccm.sccm_software.SCCM_INSTALLED_SOFTWARE,
                fields=('company_name', 'product_name', 'product_version'),
            ),
        },
        'loader': loaders.v_gs_software_product,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from sccm.v_GS_SoftwareFile using Installation Paths lookup table',
        'model_class': sccm.VGsSoftwareFile,
        'filters': {
            'file_description': None,
            'file_version': None,
            'file_path__regex': r'(?i)(java|jre|jdk|jmc)',
        },
        'validators': {
            'resource_id': validators.related_machine_name,
            'file_path': validators.java_file_is_in_lookup,
        },
        'transformers': {
            'resource_id': transformers.related_machine_name,
            'file_path': transformers.lookup_java_file,
        },
        'loader': loaders.v_gs_software_file,
    },
    {
        'name': 'SoftwareComponent and AbstractMachine from sccm.v_GS_SoftwareFile (simplified transformation)',
        'model_class': sccm.VGsSoftwareFile,
        'filters': {
            'file_description__regex': r'(?i)^(java\(tm\) platform se binary|java\(tm\) 2 platform standard edition binary|java platform se binary)$',
        },
        'validators': {
            'resource_id': validators.related_machine_name,
            'file_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.fmw.versions.java.VERSIONS,
                table_name='fmw.versions.java.VERSIONS',
            ),
        },
        'transformers': {
            'resource_id': transformers.related_machine_name,
            'file_version': partial(base_transformers.lookup_or_empty, table=lookup_tables.fmw.versions.java.VERSIONS),
        },
        'loader': loaders.v_gs_software_file_simplified,
    },
]
