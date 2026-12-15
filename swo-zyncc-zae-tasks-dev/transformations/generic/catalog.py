# %%
from functools import partial

from zae_data_models import generic, infrastructure, relations, tangible

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.generic import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine from RawAbstractMachine',
        'model_class': generic.RawAbstractMachine,
        'validators': {
            'hostname': partial(
                base_validators.host_name,
                allow_none=True,
                strip_trailing_hyphen=True,
                blank_as_none=True,
            ),
            'ip_address': base_validators.has_usable_ip_address,
            'number_of_logical_processors': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'domain_name': partial(base_transformers.make_lowercase, field_name='domain_name', allow_none=True),
            'name': partial(base_transformers.make_lowercase, field_name='name', allow_none=True),
            'number_of_logical_processors': partial(
                base_transformers.make_integer,
                field_name='number_of_logical_processors',
                allow_none=True,
            ),
            'vm_name': partial(base_transformers.make_lowercase, field_name='vm_name', allow_none=True),
            'hostname': partial(
                base_transformers.process_host_name,
                allow_none=True,
                strip_trailing_hyphen=True,
                blank_as_none=True,
            ),
            'ip_address': base_transformers.process_usable_ip_address,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    {
        'name': 'Cpu from RawCpu',
        'model_class': generic.RawCpu,
        'validators': {
            '_id': validators.related_raw_physical_machine_indicates_physical,
            'model': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.generic.cpu.MODELS,
                table_name='generic.cpu.MODELS',
                allow_none=True,
            ),
            'number_of_cores': partial(base_validators.is_integer, allow_none=True),
            'speed': partial(base_validators.is_processor_speed, allow_none=True),
            'threads_per_core': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'family': partial(base_transformers.make_lowercase, field_name='family', allow_none=True),
            'manufacturer': partial(base_transformers.make_lowercase, field_name='manufacturer', allow_none=True),
            'model': partial(base_transformers.lookup, table=lookup_tables.generic.cpu.MODELS, allow_none=True),
            'number_of_cores': partial(base_transformers.make_integer, field_name='number_of_cores', allow_none=True),
            'speed': partial(base_transformers.processor_speed, allow_none=True),
            'threads_per_core': partial(base_transformers.make_integer, field_name='threads_per_core', allow_none=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=tangible.Cpu,
            froms=[(tangible.PhysicalMachine, relations.Contains)],
        ),
    },
    {
        'name': 'PhysicalMachine from RawPhysicalMachine with populated manufacturer',
        'model_class': generic.RawPhysicalMachine,
        'filters': {
            'manufacturer__ne': None,
        },
        'validators': {
            'model': partial(
                base_validators.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                generic=True,
            ),
            'number_of_cpus': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'model': partial(
                base_transformers.lookup_machine_model_and_vendor,
                vendor_attribute='manufacturer',
                table_type='physical',
                generic=True,
            ),
            'number_of_cpus': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number', allow_none=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=tangible.PhysicalMachine,
            froms=[(infrastructure.AbstractMachine, relations.IsOn)],
        ),
    },
    {
        'name': 'PhysicalMachine from RawPhysicalMachine without populated manufacturer',
        'model_class': generic.RawPhysicalMachine,
        'filters': {
            'manufacturer': None,
        },
        'validators': {
            'model': validators.lookup_physical_machine,
            'number_of_cpus': partial(base_validators.is_integer, allow_none=True),
            'number_of_sockets': partial(base_validators.is_integer, allow_none=True),
        },
        'transformers': {
            'model': partial(base_transformers.lookup, table=lookup_tables.generic.machine.PHYSICAL_MODELS),
            'number_of_cpus': partial(base_transformers.make_integer, field_name='number_of_cpus', allow_none=True),
            'number_of_sockets': partial(
                base_transformers.make_integer,
                field_name='number_of_sockets',
                allow_none=True,
            ),
            'serial_number': partial(base_transformers.make_lowercase, field_name='serial_number', allow_none=True),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=tangible.PhysicalMachine,
            froms=[(infrastructure.AbstractMachine, relations.IsOn)],
        ),
    },
    {
        'name': 'SoftwareComponent from RawSoftwareComponent with Version',
        'model_class': generic.RawSoftwareComponent,
        'filters': {
            'name__ne': None,
            'version__ne': None,
        },
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('publisher', 'name', 'version'),
                table_name='generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION',
            ),
        },
        'transformers': {
            'name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.generic.installed_software_components_version.SOFTWARE_COMPONENTS_VERSION,
                fields=('publisher', 'name', 'version'),
            ),
        },
        'loader': loaders.software_component_with_sql_server_db_instance,
    },
    {
        'name': 'SoftwareComponent from RawSoftwareComponent',
        'filters': {
            'version': None,
        },
        'model_class': generic.RawSoftwareComponent,
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.generic.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'name'),
                table_name='generic.installed_software_components.SOFTWARE_COMPONENTS',
            ),
        },
        'transformers': {
            'name': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.generic.installed_software_components.SOFTWARE_COMPONENTS,
                fields=('publisher', 'name'),
            ),
        },
        'loader': loaders.software_component_with_sql_server_db_instance,
    },
    {
        'name': 'SoftwareComponent from RawSoftwareComponent Version Info',
        'model_class': generic.RawSoftwareComponent,
        'filters': {
            'version_info__ne': None,
        },
        'validators': {
            'version_info': validators.is_in_lookup_version_info,
        },
        'transformers': {
            'version_info': transformers.lookup_version_info,
        },
        'loader': base_loaders.store_software_and_related,
    },
    # disabled for the current Java Analysis
    # {
    #     'name': 'SoftwareComponent from RawSoftwareComponent Path and Version',
    #     'model_class': generic.RawSoftwareComponent,
    #     'filters': {
    #         'version__ne': None,
    #     },
    #     'validators': {
    #         'path': partial(
    #             base_validators.is_in_lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #             table_name='fmw.installation_paths.INSTALLATION_PATHS',
    #             partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
    #         ),
    #         'version': partial(
    #             base_validators.is_in_lookup_table,
    #             table=lookup_tables.fmw.versions.java.VERSIONS,
    #             table_name='lookup_tables.fmw.versions.java.VERSIONS',
    #         ),
    #     },
    #     'transformers': {
    #         'path': partial(
    #             base_transformers.lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #         ),
    #         'version': partial(
    #             base_transformers.lookup,
    #             table=lookup_tables.fmw.versions.java.VERSIONS,
    #         ),
    #     },
    #     'loader': base_loaders.store_software_and_related,
    # },
    # {
    #     'name': 'SoftwareComponent from RawSoftwareComponent Path and Blank Version',
    #     'model_class': generic.RawSoftwareComponent,
    #     'filters': {
    #         'version': None,
    #     },
    #     'validators': {
    #         'path': partial(
    #             base_validators.is_in_lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #             table_name='fmw.installation_paths.INSTALLATION_PATHS',
    #             partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
    #         ),
    #     },
    #     'transformers': {
    #         'path': partial(
    #             base_transformers.lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #         ),
    #     },
    #     'loader': base_loaders.store_software_and_related,
    # },
    *[
        {
            'name': 'SoftwareComponent from RawSoftwareComponent Path and Version Info',
            'model_class': generic.RawSoftwareComponent,
            'filters': {
                'version_info__like': condition,
                'version_info__notregex': '(ibm j9|ibm build|ibm windows|sap java server|sapmachine|zulu|openjdk)',
            },
            'validators': {
                'path': partial(
                    base_validators.is_in_lookup_or_partial,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                    table_name='fmw.installation_paths.INSTALLATION_PATHS',
                    partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                ),
                'version_info': partial(
                    base_validators.is_in_lookup_or_partial,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                    table_name='fmw.installation_paths.INSTALLATION_PATHS',
                    partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
                ),
            },
            'transformers': {
                'path': partial(
                    base_transformers.lookup_or_partial,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                ),
                'version_info': partial(
                    base_transformers.lookup_or_partial,
                    table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
                    partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
                ),
            },
            'loader': partial(
                base_loaders.store_software_and_related,
            ),
        }
        for condition in ['%no execution permission%', '%error%', '%get_java_info.sh%', None]
    ],
    {
        'name': 'SoftwareComponent from RawSoftwareComponentOperatingSystem',
        'model_class': generic.RawSoftwareComponentOperatingSystem,
        'filters': {
            'name__ne': None,
        },
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.generic.operating_system.OPERATING_SYSTEMS,
                table_name='generic.operating_system.OPERATING_SYSTEMS',
            ),
        },
        'transformers': {
            'name': partial(
                base_transformers.lookup_or_empty,
                table=lookup_tables.generic.operating_system.OPERATING_SYSTEMS,
            ),
        },
        'loader': base_loaders.store_software_and_related,
    },
    # disabled for the FMW Analysis
    # {
    #     'name': 'SoftwareComponent from File',
    #     'model_class': generic.File,
    #     'validators': {
    #         'path': partial(
    #             base_validators.is_in_lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #             table_name='fmw.installation_paths.INSTALLATION_PATHS',
    #             partial_table_name='fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS',
    #         ),
    #     },
    #     'transformers': {
    #         'path': partial(
    #             base_transformers.lookup_or_partial,
    #             table=lookup_tables.fmw.installation_paths.INSTALLATION_PATHS,
    #             partial_table=lookup_tables.fmw.partial_installation_paths.PARTIAL_INSTALLATION_PATHS,
    #         ),
    #     },
    #     'loader': base_loaders.store_software_and_related,
    # },
]
