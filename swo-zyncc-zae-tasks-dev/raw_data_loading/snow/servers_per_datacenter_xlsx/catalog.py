# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'Physical and virtual servers per datacenter',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'computer_name',
            'host_computer_name',
        ],
        'mapping': {
            'Organization': 'organisation',
            'Organisation': 'organisation',
            'Datacenter name': 'datacenter',
            'Host computer name': 'host_computer_name',
            'Computer name': 'computer_name',
            'Operating system': 'operating_system',
            'Virtual': 'virtual',
            'Last scanned': 'last_scanned',
            'Status': 'status',
            'Power state': 'power_state',
            'Processors': 'processors',
            'Host cores': 'host_cores',
            'Logical processors': 'logical_processors',
            'High availability enabled': 'high_availability_enabled',
            'DRS enabled': 'drs_enabled',
            'Processor type': 'processor_type',
            'Inventoried': 'inventoried',
            'Hypervisor type': 'hypervisor_type',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.PhysicalAndVirtualServersPerDatacenter,
        ),
    },
]
