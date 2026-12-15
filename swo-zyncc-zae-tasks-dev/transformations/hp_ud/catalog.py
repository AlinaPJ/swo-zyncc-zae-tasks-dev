# %%
from functools import partial

from zae_data_models import hp_ud

from transformations import base_transformers, base_validators, lookup_tables
from transformations.hp_ud import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'Check if device model is a known value',
        'model_class': hp_ud.Virtual,
        'validators': {
            'device_model': partial(
                base_validators.is_one_of,
                values=lookup_tables.hp_ud.device_model.DEVICE_MODEL,
            ),
        },
        'transformers': {
            'device_model': partial(base_transformers.noop, field_name='device_model'),
        },
        'loader': loaders.hp_ud_device_model,
    },
    {
        'name': 'AbstractMachine and SoftwareComponent from hp_ud.Installations',
        'model_class': hp_ud.Installations,
        'validators': {
            'device_name': base_validators.host_name,
            'product': partial(
                base_validators.is_in_lookup_table_tuple,
                table=lookup_tables.hp_ud.hp_ud_software.HP_UD_SOFTWARE,
                fields=('product', 'version'),
                table_name='hp_ud.hp_ud_software.HP_UD_SOFTWARE',
            ),
        },
        'transformers': {
            'device_name': base_transformers.process_host_name,
            'product': partial(
                base_transformers.lookup_tuple,
                table=lookup_tables.hp_ud.hp_ud_software.HP_UD_SOFTWARE,
                fields=('product', 'version'),
            ),
        },
        'loader': loaders.installations_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and DbInstance from hp_ud.Instances',
        'model_class': hp_ud.Instances,
        'filters': {
            'instance_name__ne': None,
        },
        'validators': {
            'host_name': base_validators.host_name,
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': loaders.instances_information,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent and DbInstance from hp_ud.Instances',
        'model_class': hp_ud.Instances,
        'filters': {
            'instance_name': None,
        },
        'validators': {
            'host_name': base_validators.host_name,
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
        },
        'loader': loaders.instances_no_name_information,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine and Cpu from hp_ud.Physical with hardware information',
        'model_class': hp_ud.Physical,
        'filters': {
            'cpus__ne': '0',
            'device_model__notlike': '%/vmware virtual machine environment/',
        },
        'validators': {
            'device_name': base_validators.host_name,
            'device_model': validators.physical_device_model_and_manufacturer,
            'cpus': base_validators.is_integer,
            'cores_per_socket': base_validators.is_integer,
            'total_cores': partial(
                validators.total_cores,
                cpu_attribute='cpus',
                cores_per_socket_attribute='cores_per_socket',
            ),
            'cpu_version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.cpu.MODELS,
                table_name='cpu.MODELS',
            ),
            'cpu_speed': base_validators.is_processor_speed,
        },
        'transformers': {
            'device_name': base_transformers.process_host_name,
            'device_model': transformers.physical_device_model_and_manufacturer,
            'cpus': partial(base_transformers.make_integer, field_name='number_of_cpus'),
            'cores_per_socket': partial(base_transformers.make_integer, field_name='number_of_cores'),
            'cpu_version': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
            'cpu_speed': base_transformers.processor_speed,
        },
        'loader': loaders.physical_information,
    },
    {
        'name': 'AbstractMachine, PhysicalMachine and Cpu from hp_ud.Physical without hardware information',
        'model_class': hp_ud.Physical,
        'filters': {
            'cpus': '0',
            'device_model__notlike': '%/vmware virtual machine environment/',
        },
        'validators': {
            'device_name': base_validators.host_name,
            'device_model': validators.physical_device_model_and_manufacturer,
        },
        'transformers': {
            'device_name': base_transformers.process_host_name,
            'device_model': transformers.physical_device_model_and_manufacturer,
        },
        'loader': loaders.physical_without_hardware_information,
    },
    {
        'name': 'AbstractMachine and (VMware)VirtualConfiguration from hp_ud.Physical',
        'model_class': hp_ud.Physical,
        'filters': {
            'device_model__like': '%/vmware virtual machine environment/',
        },
        'validators': {
            'device_name': base_validators.host_name,
        },
        'transformers': {
            'device_name': base_transformers.process_host_name,
        },
        'loader': loaders.virtual_machine_from_hp_ud_physical,
    },
    *[
        {
            'name': 'AbstractMachine, VirtualConfiguration, VmwareVirtualConfiguration, SoftwareComponent, PhysicalMachine and Cpu from hp_ud.Virtual with ESXi host',
            'model_class': hp_ud.Virtual,
            'filters': {
                'device_model__like': device_model,
                'esx_device_name__ne': None,
            },
            'validators': {
                'device_name': base_validators.host_name,
                'esx_device_name': base_validators.host_name,
                'esx_model': validators.physical_device_model_and_manufacturer,
                'esx_cpus': base_validators.is_integer,
                'esx_cores_per_socket': base_validators.is_integer,
                'esx_total_cores': partial(
                    validators.total_cores,
                    cpu_attribute='esx_cpus',
                    cores_per_socket_attribute='esx_cores_per_socket',
                ),
                'esx_cpu_version': partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.cpu.MODELS,
                    table_name='cpu.MODELS',
                ),
                'esx_cpu_speed': base_validators.is_processor_speed,
            },
            'transformers': {
                'device_name': base_transformers.process_host_name,
                'esx_device_name': base_transformers.process_host_name,
                'esx_model': transformers.physical_device_model_and_manufacturer,
                'esx_cpus': partial(base_transformers.make_integer, field_name='number_of_cpus'),
                'esx_cores_per_socket': partial(base_transformers.make_integer, field_name='number_of_cores'),
                'esx_cpu_version': partial(base_transformers.lookup_or_empty, table=lookup_tables.cpu.MODELS),
                'esx_cpu_speed': base_transformers.processor_speed,
            },
            'loader': loaders.virtual_with_host_information,
        }
        for device_model in ['%/virtual machine environment/', '%/vmware virtual machine environment/']
    ],
    *[
        {
            'name': 'AbstractMachine and VirtualConfiguration from hp_ud.Virtual without host',
            'model_class': hp_ud.Virtual,
            'filters': {
                'device_model__like': device_model,
                'esx_device_name': None,
            },
            'validators': {
                'device_name': base_validators.host_name,
            },
            'transformers': {
                'device_name': base_transformers.process_host_name,
            },
            'loader': loaders.virtual_without_host_information,
        }
        for device_model in ['%/virtual machine environment/', '%/vmware virtual machine environment/']
    ],
    {
        'name': 'AbstractMachine and CloudConfiguration from hp_ud.Virtual for cloud machines',
        'model_class': hp_ud.Virtual,
        'filters': {
            'device_model__like': '%/virtual machine environment amazon ec2/',
        },
        'validators': {
            'device_name': base_validators.host_name,
        },
        'transformers': {
            'device_name': base_transformers.process_host_name,
        },
        'loader': loaders.amazon_ec2_cloud_information,
    },
]
