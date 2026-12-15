from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllVirtualMachines
MAPPING = {
    'AssetName': 'asset_name',
    'OperatingSystem': 'operating_system',
    'Computer Procs': 'number_of_processors',
    'vCPU': 'number_of_sockets',
    'vCores': 'virtual_cores',
    'IsRunning': 'is_running',
    'HostName': 'host_name',
    'Cluster': 'cluster',
    'Manufacturer': 'manufacturer',
    'Model': 'model',
    'IsTemplate': 'is_template',
    'Created at': 'created_at',
    'Last successful scan': 'last_successful_scan',
    'Last scan attempt': 'last_scan_attempt',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Disks',
    'memory',
    'TotalSize',
    'TotalFree',
]

SECTIONS = [
    {
        'name': 'All Virtual Machines',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'asset_name',
                    'operating_system',
                    'virtual_cores',
                    'is_running',
                    'host_name',
                    'cluster',
                    'last_successful_scan',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All Virtual Machine', 'All_VirtualMachines', 'All_Virtualmachines']
        ],
    },
]
