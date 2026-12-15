# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.servers_per_datacenter import processors

SECTIONS = [
    {
        'name': 'Servers per datacenter',
        'valid_if': all,
        'matchers': [
            {
                'name': 'Servers per datacenter - old and new format',
                # TODO: figure out if any of the ignored columns need to be migrated inside the data model
                'ignored_columns': [
                    'Logical processors',
                ],
                'processor': partial(
                    processors.process_servers_per_datacenter,
                    model_class=snow.PhysicalAndVirtualServersPerDatacenter,
                ),
                'mapping': {
                    '': 'datacenter_name',
                    'Datacenter name': 'datacenter_name',
                    'Computer name': 'computer_name',
                    'DRS enabled': 'drs_enabled',
                    'High availability enabled': 'high_availability_enabled',
                    'Host computer name': 'host_computer_name',
                    'Host cores': 'host_cores',
                    'Hypervisor type': 'hypervisor_type',
                    'Inventoried': 'inventoried',
                    'Last scanned': 'last_scanned',
                    'Operating system': 'operating_system',
                    'Organisation': 'organisation',
                    'Organization': 'organisation',
                    'Power state': 'power_state',
                    'Processor type': 'processor_type',
                    'Processors': 'processors',
                    'Status': 'status',
                    'Virtual': 'virtual',
                },
                'header': [
                    'datacenter_name',
                    'computer_name',
                    'host_computer_name',
                    'host_cores',
                    'hypervisor_type',
                    'last_scanned',
                    'processor_type',
                    'processors',
                ],
                'remove_empty': False,
            },
        ],
    },
]
