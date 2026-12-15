# %%
from functools import partial

from zae_data_models import hp_ud

from raw_data_loading import validators
from raw_data_loading.hp_ud.am_data import processors

SECTIONS = [
    {
        'name': 'Installations',
        'valid_if': validators.only_one,
        'matchers': [
            *[
                {
                    'name': sheet_name,
                    'sheet_name': sheet_name,
                    'header_rows': [0],
                    'header': ['device_name', 'product', 'version'],
                    'report_upto_here': True,
                    'mapping': {
                        'Device Name': 'device_name',
                        'Device Model': 'device_model',
                        'Product': 'product',
                        'Version': 'version',
                        'Installation Folder': 'installation_folder',
                        'Environment': 'environment',
                        'Function': 'function',
                    },
                    'processor': partial(
                        processors.process_xlsx_data,
                        model_class=hp_ud.Installations,
                    ),
                }
                for sheet_name in ['Installation', 'Installations']
            ],
        ],
    },
    {
        'name': 'Instances',
        'sheet_name': 'Instances',
        'header_rows': [0],
        'header': ['instance_name', 'host_name'],
        'mapping': {
            'Host name': 'host_name',
            'Instance Name': 'instance_name',
            'Environment': 'environment',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=hp_ud.Instances,
        ),
    },
    {
        'name': 'Physical',
        'sheet_name': 'Physical',
        'header_rows': [0],
        'header': [
            'device_name',
            'device_model',
            'cpus',
            'cores_per_socket',
            'total_cores',
            'cpu_type',
            'cpu_version',
            'cpu_speed',
        ],
        'mapping': {
            'Device Name': 'device_name',
            'Device Model': 'device_model',
            'Purchase Date': 'purchase_date',
            'Environment': 'environment',
            'Function': 'function',
            'Alt Function': 'alt_function',
            'CPUs': 'cpus',
            'Cores per Socket': 'cores_per_socket',
            'Total cores': 'total_cores',
            'CPU Type': 'cpu_type',
            'CPU Version': 'cpu_version',
            'CPU Speed': 'cpu_speed',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=hp_ud.Physical,
        ),
    },
    {
        'name': 'Virtual',
        'valid_if': validators.only_one,
        'matchers': [
            *[
                {
                    'name': sheet_name,
                    'sheet_name': sheet_name,
                    'header_rows': [0],
                    'header': [
                        'device_name',
                        'device_model',
                        'esx_device_name',
                        'esx_cluster',
                        'esx_model',
                        'esx_cpus',
                        'esx_cores_per_socket',
                        'esx_total_cores',
                        'esx_cpu_type',
                        'esx_cpu_version',
                        'esx_cpu_speed',
                    ],
                    'report_upto_here': True,
                    'mapping': {
                        'Device Name': 'device_name',
                        'Device Model': 'device_model',
                        'Environment': 'environment',
                        'Function': 'function',
                        'Alt Function': 'alt_function',
                        'ESX Device Name': 'esx_device_name',
                        'ESX Cluster': 'esx_cluster',
                        'ESX Model': 'esx_model',
                        'ESX CPUs': 'esx_cpus',
                        'ESX Cores per Socket': 'esx_cores_per_socket',
                        'ESX Total Cores': 'esx_total_cores',
                        'ESX CPU Type': 'esx_cpu_type',
                        'ESX CPU Version': 'esx_cpu_version',
                        'ESX CPU Speed': 'esx_cpu_speed',
                    },
                    'processor': partial(
                        processors.process_xlsx_data,
                        model_class=hp_ud.Virtual,
                    ),
                }
                for sheet_name in ['Virtual', 'VM']
            ],
        ],
    },
]
