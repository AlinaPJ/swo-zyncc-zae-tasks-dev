import textwrap

from functools import partial

from zae_data_models import provided

from identification.utils import MachineTypes
from transformations import base_transformers, base_validators, lookup_tables
from transformations.provided.hardware_infrastructure import loaders, validators

OS_VALIDATOR = {
    'os': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.operating_system.OPERATING_SYSTEMS,
        table_name='manual.operating_system.OPERATING_SYSTEMS',
    ),
}
PHYSICAL_VALIDATORS = {
    'machine_name': base_validators.is_not_none,
    'manufacturer': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.PHYSICAL_VENDORS,
        table_name='manual.machine.PHYSICAL_VENDORS',
    ),
    'server_model': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.PHYSICAL_MODELS,
        table_name='manual.machine.PHYSICAL_MODELS',
    ),
    'cpu_info': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.cpu.MODELS,
        table_name='manual.cpu.MODELS',
    ),
}

CLOUD_VALIDATORS = {
    'manufacturer': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.CLOUD_VENDORS,
        table_name='manual.machine.CLOUD_VENDORS',
    ),
    'server_model': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.CLOUD_MODELS,
        table_name='manual.machine.CLOUD_MODELS',
    ),
}

TAG_TRANSFORMERS = {
    'bu_location': partial(base_transformers.make_tag, key='business_unit', provided=True, allow_none=True),
    'environment': partial(base_transformers.make_tag, key='environment_designation', provided=True, allow_none=True),
}

HARDWARE_TRANSFORMATIONS = [
    {
        'name': 'Physical Machines from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.PHYSICAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_physical_machine,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'standalone_physical',
                    'Infrastructure Technology': MachineTypes.PHYSICAL,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'OS': 'Linux 4.18.0-553.8.1.el8_10.x86_64',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a standalone Physical machine not hosting any virtualization technologies.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Lpar from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.LPAR.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_lpar,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'lpar1',
                    'Host Server Name': 'lpar_host_serial_number',
                    'Infrastructure Technology': MachineTypes.LPAR,
                    'Cluster / Pool': '1',
                    'OS': 'AIX 6.1',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '6',
                    'Comments': 'Not capped LPAR',
                },
                'example2': {
                    'Machine Name': 'lpar2',
                    'Host Server Name': 'lpar_host_serial_number',
                    'Infrastructure Technology': MachineTypes.LPAR,
                    'OS': 'AIX 6.1',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2.0',
                    'Comments': 'Capped LPAR',
                },
            },
            'height': 250,
            'content': textwrap.dedent(
                """
                This entry represents a LPAR virtual machine.

                The Host Server Name column needs to be populated with the serial number of the physical machine.

                When the LPAR is not capped, the Online Virtual CPUs should be filled in the 'Total CPU cores / Cloud vCPUs / Allocated cores'. Please make sure to fill this without a '.' character.
                When the LPAR is capped, the Entitled Capacity should be filled in the 'Total CPU cores / Cloud vCPUs / Allocated cores'. Please make sure it is a float (for example '3.0') with a '.' character.

                The mandatory fields are:
                - Machine Name, Host Server Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Cluster / Pool, OS, Manufacturer, Server Model, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Physical Lpar from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.LPAR_MACHINE.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_physical_lpar,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'lpar_host_serial_number',
                    'Infrastructure Technology': MachineTypes.LPAR_MACHINE,
                    'Manufacturer': 'IBM',
                    'Server Model': '8231-e2c',
                    'CPU Info': 'Power7',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '12',
                    'Core Factor': '1.0',
                },
            },
            'height': 220,
            'content': textwrap.dedent(
                """
                This entry represents the physical machine hosting LPAR virtual machines.

                The machine name column needs to be populated with the serial number of the physical machine.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, Core Factor, BU / Location

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'LPAR CPU Pool from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': 'LPAR CPU Pool'.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_lpar_cpu_pool,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'lpar_host_serial_number',
                    'Cluster / Pool': '1',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '3',
                    'Infrastructure Technology': 'LPAR CPU Pool',
                },
            },
            'height': 220,
            'content': textwrap.dedent(
                """
                This entry represents a CPU Pool with capping applied for the LPAR technology.

                For this entry the Machine Name field needs to be populated with the serial number of the Physical Machine object.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' has to be populated with the CPU Pool's active CPUs integer value.

                The mandatory fields are:
                - Machine Name, Cluster / Pool, Total CPU cores / Cloud vCPUs / Allocated cores, Infrastructure Technology

                The optional fields are:
                - N/A

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Amazon, Azure or generic cloud from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology__in': (
                MachineTypes.AZURE_INSTANCE.lower(),
                MachineTypes.EC2_INSTANCE.lower(),
                MachineTypes.RDS_INSTANCE.lower(),
                MachineTypes.GENERIC_CLOUD_INSTANCE.lower(),
            ),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **CLOUD_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_cloud,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'azure_machine',
                    'Infrastructure Technology': MachineTypes.AZURE_INSTANCE,
                    'Manufacturer': 'Microsoft',
                    'Server Model': 'Standard_M128S',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '128',
                },
                'example2': {
                    'Machine Name': 'ec2_machine',
                    'Infrastructure Technology': MachineTypes.EC2_INSTANCE,
                    'Manufacturer': 'Amazon EC2',
                    'Server Model': 'M4.xlarge',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '4',
                },
                'example3': {
                    'Machine Name': 'rds_machine',
                    'Infrastructure Technology': MachineTypes.RDS_INSTANCE,
                    'Manufacturer': 'Amazon',
                    'Server Model': 'db.M4.xlarge',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '4',
                },
                'example4': {
                    'Machine Name': 'generic_cloud_machine',
                    'Infrastructure Technology': MachineTypes.GENERIC_CLOUD_INSTANCE,
                    'Manufacturer': 'unknown',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '8',
                },
            },
            'height': 150,
            'content': textwrap.dedent(
                """
                This entry represents cloud machines.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filters to target this technology grouping is any of the following:
                """,
            ),
        },
    },
    {
        'name': 'Virtual VMware from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.VMWARE_VIRTUAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_virtual_vmware,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'vmware_virtual',
                    'Infrastructure Technology': MachineTypes.VMWARE_VIRTUAL,
                    'Datacenter': 'datacenter1',
                    'Cluster / Pool': 'cluster1',
                    'vCenter Name': 'vCenter_server',
                    'vCenter Version': '6.0.0',
                },
            },
            'height': 135,
            'content': textwrap.dedent(
                """
                This entry represents a VMware virtual machine.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, vCenter Name, vCenter Version, OS, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'ESXi host from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.VMWARE_ESXI_HOST.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_esxi_host,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'ESXi_host',
                    'Infrastructure Technology': MachineTypes.VMWARE_ESXI_HOST,
                    'Datacenter': 'datacenter1',
                    'Cluster / Pool': 'cluster1',
                    'vCenter Name': 'vCenter_server',
                    'vCenter Version': '6.0.0',
                    'OS': 'ESXi 6.0.0',
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
            },
            'height': 205,
            'content': textwrap.dedent(
                """
                This entry represents an ESXi host for the VMware technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, vCenter Name, vCenter Version, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Virtual OVM x86 from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.OVM_VIRTUAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_virtual_ovm,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'ovm_x86_virtual1',
                    'Infrastructure Technology': MachineTypes.OVM_VIRTUAL,
                    'Host Server Name': 'ovm_x86_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2',
                },
                'example2': {
                    'Machine Name': 'ovm_x86_virtual2',
                    'Infrastructure Technology': MachineTypes.OVM_VIRTUAL,
                    'Host Server Name': 'ovm_x86_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2,3',
                },
                'example3': {
                    'Machine Name': 'ovm_x86_virtual3',
                    'Infrastructure Technology': MachineTypes.OVM_VIRTUAL,
                    'Host Server Name': 'ovm_x86_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2-6',
                },
                'example4': {
                    'Machine Name': 'ovm_x86_virtual4',
                    'Infrastructure Technology': MachineTypes.OVM_VIRTUAL,
                    'Host Server Name': 'ovm_x86_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2-6,8',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents an OVM x86 virtual machine.

                If the 'Total CPU cores / Cloud vCPUs / Allocated cores' is populated it needs to be populated with the CPU Affinity. This can be an integer, a comma separated entries, dash separated range or the combination of these.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Physical OVM x86 from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.OVM_HOST.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_physical_ovm,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'ovm_x86_host',
                    'Infrastructure Technology': MachineTypes.OVM_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a physical host that hosts the OVM x86 virtual technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Virtual Hyper-V from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.HYPER_V_VIRTUAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_virtual_hyperv,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'hyper_v_virtual',
                    'Infrastructure Technology': MachineTypes.HYPER_V_VIRTUAL,
                    'Host Server Name': 'hyper_v_host',
                },
            },
            'height': 135,
            'content': textwrap.dedent(
                """
                This entry represents an Hyper-V virtual machine.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, Host Server Name, OS, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Physical Hyper-V from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.HYPER_V_HOST.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_physical_hyperv,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'hyper_v_host',
                    'Infrastructure Technology': MachineTypes.HYPER_V_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a physical host that hosts the Hyper-V virtual technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Virtual OLKVM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.OLKVM_VIRTUAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            'cluster_pool': partial(base_transformers.make_tag, key='cluster_pool', provided=True, allow_none=True),
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_virtual_olkvm,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'virtual_olkvm1',
                    'Infrastructure Technology': MachineTypes.OLKVM_VIRTUAL,
                    'Host Server Name': 'olkvm_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2',
                },
                'example2': {
                    'Machine Name': 'virtual_olkvm2',
                    'Infrastructure Technology': MachineTypes.OLKVM_VIRTUAL,
                    'Host Server Name': 'olkvm_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2,3',
                },
                'example3': {
                    'Machine Name': 'virtual_olkvm3',
                    'Infrastructure Technology': MachineTypes.OLKVM_VIRTUAL,
                    'Host Server Name': 'olkvm_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2-6',
                },
                'example4': {
                    'Machine Name': 'virtual_olkvm4',
                    'Infrastructure Technology': MachineTypes.OLKVM_VIRTUAL,
                    'Host Server Name': 'olkvm_host',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '2-6,8',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents an Oracle Linux KVM (OLKVM) virtual machine.

                If the 'Total CPU cores / Cloud vCPUs / Allocated cores' is populated it needs to be populated with the CPU Affinity. This can be an integer, a comma separated entries, dash separated range or the combination of these.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Physical OLKVM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.OLKVM_HOST.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            'cluster_pool': partial(base_transformers.make_tag, key='cluster_pool', provided=True, allow_none=True),
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_physical_olkvm,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'olkvm_host',
                    'Infrastructure Technology': MachineTypes.OLKVM_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
                'example2': {
                    'Machine Name': 'olkvm_host2',
                    'Infrastructure Technology': MachineTypes.OLKVM_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                    'NUMA Nodes': '0: 0-15, 1: 16-31,',
                },
                'example3': {
                    'Machine Name': 'olkvm_host3',
                    'Infrastructure Technology': MachineTypes.OLKVM_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                    'NUMA Nodes': '0: 0-7,16-23, 1: 8-15,24-31,',
                },
                'example4': {
                    'Machine Name': 'olkvm_host4',
                    'Infrastructure Technology': MachineTypes.OLKVM_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                    'NUMA Nodes': '0: 0,2,4,6,8,10, 1: 1,3,5,7,9,11,',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a physical host that hosts the Oracle Linux KVM (OLKVM) virtual technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Cluster / Pool, OS, Manufacturer, Server Model, CPU Info, NUMA Nodes, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Non-global Solaris zone from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.NON_GLOBAL_ZONE.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_non_global_solaris_zone,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'non_global_machine1',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE,
                    'Host Server Name': 'global_machine',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '(4)',
                    'Comments': 'Capped on PSET level',
                },
                'example2': {
                    'Machine Name': 'non_global_machine2',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE,
                    'Host Server Name': 'global_machine',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '4',
                    'Comments': 'Capped on Zone level',
                },
                'example3': {
                    'Machine Name': 'non_global_machine3',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE,
                    'Host Server Name': 'global_machine',
                    'OS': 'SunOS 5.10',
                    'Comments': 'Not capped',
                },
            },
            'height': 220,
            'content': textwrap.dedent(
                """
                This entry represents a non-global Solaris zone not part of LDOM technology.

                There are various capping options for this technology to be filled in the 'Total CPU cores / Cloud vCPUs / Allocated cores' column.
                - If capping is applied on PSET level, brackets are placed around the integer number (for example: '(3)').
                - If capping is applied on a Solaris zone level, an integer without added syntax is placed in the column.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Global Solaris zone from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.GLOBAL_ZONE.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_global_solaris_zone,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'global_machine',
                    'Infrastructure Technology': MachineTypes.GLOBAL_ZONE,
                    'OS': 'SunOS 5.10',
                    'Manufacturer': 'Oracle',
                    'Server Model': 'Sparc M8-8',
                    'CPU Info': 'sparc-m8',
                    'No. of Sockets Occupied': '8',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '256',
                },
            },
            'height': 175,
            'content': textwrap.dedent(
                """
                This entry represents a global Solaris zone not part of LDOM technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Global Solaris zone in Primary LDOM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_global_solaris_zone_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'global_zone_in_primary_ldom',
                    'Infrastructure Technology': MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM,
                    'OS': 'SunOS 5.10',
                    'Manufacturer': 'Oracle',
                    'Server Model': 'Sparc M8-8',
                    'CPU Info': 'sparc-m8',
                    'No. of Sockets Occupied': '8',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '256',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a global Solaris zone inside a Primary LDOM.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Global Solaris zone in Non-Primary LDOM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_global_solaris_zone_non_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'global_zone_in_non_primary_ldom1',
                    'Infrastructure Technology': MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_primary_ldom',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '8',
                    'Comments': 'Capped',
                },
                'example2': {
                    'Machine Name': 'global_zone_in_non_primary_ldom2',
                    'Infrastructure Technology': MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_primary_ldom',
                    'OS': 'SunOS 5.10',
                    'Comments': 'Not capped',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a global Solaris zone inside a non-Primary LDOM.

                If capping is applied the 'Total CPU cores / Cloud vCPUs / Allocated cores' is populated with the LDOMs Max Cores integer value.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Non-Global Solaris zone in Primary LDOM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_non_global_solaris_zone_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'non_global_zone_in_primary_ldom1',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_primary_ldom',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '(8)',
                    'Comments': 'Capped on PSET level',
                },
                'example2': {
                    'Machine Name': 'non_global_zone_in_primary_ldom2',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_primary_ldom',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '8',
                    'Comments': 'Capped on Solaris zone level',
                },
                'example3': {
                    'Machine Name': 'non_global_zone_in_primary_ldom3',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_primary_ldom',
                    'OS': 'SunOS 5.10',
                    'Comments': 'Not capped',
                },
            },
            'height': 220,
            'content': textwrap.dedent(
                """
                This entry represents a non-global Solaris zone inside a Primary LDOM.

                There are various capping options for this technology to be filled in the 'Total CPU cores / Cloud vCPUs / Allocated cores' column.
                - If capping is applied on PSET level, brackets are placed around the integer number (for example: '(3)').
                - If capping is applied on a Solaris zone level, an integer without added syntax is placed in the column.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Non-Global Solaris zone in Non-Primary LDOM from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_non_global_solaris_zone_non_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'non_global_zone_in_non_primary_ldom1',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_non_primary_ldom1',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '(6)',
                    'Comments': 'Capping on PSET level',
                },
                'example2': {
                    'Machine Name': 'non_global_zone_in_non_primary_ldom2',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_non_primary_ldom1',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '*6*',
                    'Comments': 'Capping on LDOM level',
                },
                'example3': {
                    'Machine Name': 'non_global_zone_in_non_primary_ldom3',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_non_primary_ldom1',
                    'OS': 'SunOS 5.10',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '6',
                    'Comments': 'Capping on Solaris zone level',
                },
                'example4': {
                    'Machine Name': 'non_global_zone_in_non_primary_ldom4',
                    'Infrastructure Technology': MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
                    'Host Server Name': 'global_zone_in_non_primary_ldom1',
                    'OS': 'SunOS 5.10',
                    'Comments': 'No capping',
                },
            },
            'height': 235,
            'content': textwrap.dedent(
                """
                This entry represents a non-global Solaris zone inside a non-Primary LDOM.

                There are various capping options for this technology to be filled in the 'Total CPU cores / Cloud vCPUs / Allocated cores' column.
                - If capping is applied on PSET level, brackets are placed around the integer number (for example: '(3)').
                - If capping is applied on LDOM level, asterisks are placed around the integer number (for example: '*3*').
                - If capping is applied on a Solaris zone level, an integer without added syntax is placed in the column.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Non-Primary Domain LDOMs from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.NON_PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_non_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'non_primary_ldom1',
                    'Infrastructure Technology': MachineTypes.NON_PRIMARY_LDOM,
                    'Host Server Name': 'primary_ldom',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '6',
                    'Comments': 'Capping on LDOM level',
                },
                'example2': {
                    'Machine Name': 'non_primary_ldom2',
                    'Infrastructure Technology': MachineTypes.NON_PRIMARY_LDOM,
                    'Host Server Name': 'primary_ldom',
                    'Comments': 'No capping',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a non-Primary LDOM without any other virtualisation technology.

                If capping of the LDOM is applied, the 'Total CPU cores / Cloud vCPUs / Allocated cores' field can be filled with an integer value.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Host Server Name, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Primary Domain LDOMs from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.PRIMARY_LDOM.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_primary_domain,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'primary_ldom',
                    'Infrastructure Technology': MachineTypes.PRIMARY_LDOM,
                    'Manufacturer': 'Oracle',
                    'Server Model': 'Sparc M8-8',
                    'CPU Info': 'sparc-m8',
                    'No. of Sockets Occupied': '8',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '256',
                },
            },
            'height': 190,
            'content': textwrap.dedent(
                """
                This entry represents a Primary LDOM without any other virtualisation technology.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Generic Virtual machine from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.GENERIC_VIRTUAL.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            'type_of_virtualization': validators.validate_oracle_partitioning,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_virtual_unknown_technology,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'generic_virtual1',
                    'Infrastructure Technology': MachineTypes.GENERIC_VIRTUAL,
                    'Host Server Name': 'generic_host',
                    'Type of virtualization - Oracle Licensing perspective': 'Hard',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '4',
                    'Comments': 'Hard partitioned',
                },
                'example2': {
                    'Machine Name': 'generic_virtual2',
                    'Infrastructure Technology': MachineTypes.GENERIC_VIRTUAL,
                    'Host Server Name': 'generic_host',
                    'Type of virtualization - Oracle Licensing perspective': 'Soft',
                    'Comments': 'Soft partitioned',
                },
            },
            'height': 230,
            'content': textwrap.dedent(
                """
                This entry represents a virtual machine which is filled in a template for virtual machines.
                It can be used for any virtualisation not (yet) onboarded in ZAE.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column can be populated with the amount of allocated cores to the virtual machine.
                For license calculations the virtual machine can be considered either as Hard or Soft partitioned.

                The mandatory fields are:
                - Machine Name, Host Server Name, Type of virtualization - Oracle Licensing perspective, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, OS, Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Generic Physical Machine host from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.GENERIC_HOST.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_generic_host,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'generic_host',
                    'Infrastructure Technology': MachineTypes.GENERIC_HOST,
                    'Manufacturer': 'HP',
                    'Server Model': 'Proliant DL380 Gen10',
                    'No. of Sockets Occupied': '2',
                    'Total CPU cores / Cloud vCPUs / Allocated cores': '16',
                    'OS': 'Linux 4.18.0-553.8.1.el8_10.x86_64',
                    'CPU Info': 'Intel Xeon E5-2650 V2',
                },
            },
            'height': 220,
            'content': textwrap.dedent(
                """
                This entry represents a physical machine which hosts virtual machines that are filled in a template for virtual machines.
                It can be used for any virtualisation not (yet) onboarded in ZAE.

                The 'Total CPU cores / Cloud vCPUs / Allocated cores' column has to be populated with the total amount of cores (i.e., number of processors multiplied by cores per processor).

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, Cluster / Pool, OS, Manufacturer, Server Model, CPU Info, No. of Sockets Occupied, No. of Sockets (capacity), Total CPU cores / Cloud vCPUs / Allocated cores, BU / Location, Environment

                The filter to target this technology is:
                """,
            ),
        },
    },
    {
        'name': 'Machine Type (unknown) machines from HardwareInfrastructure',
        'model_class': provided.HardwareInfrastructure,
        'filters': {
            'infrastructure_technology': MachineTypes.UNKNOWN.lower(),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.hardware_infrastructure_unknown_technology,
        'comments': {
            'example_data': {
                'example1': {
                    'Machine Name': 'unknown_machine',
                    'Infrastructure Technology': MachineTypes.UNKNOWN,
                },
            },
            'height': 166,
            'content': textwrap.dedent(
                """
                This entry represents machines with unknown infrastructure technology that could not be classified into any specific category.
                This should be used sparingly and only when the infrastructure technology truly cannot be determined.

                The mandatory fields are:
                - Machine Name, Infrastructure Technology

                The optional fields are:
                - Domain Name, Datacenter, BU / Location, Environment, Total CPU cores / Cloud vCPUs / Allocated cores, OS

                The filter to target this technology is:
                """,
            ),
        },
    },
]
