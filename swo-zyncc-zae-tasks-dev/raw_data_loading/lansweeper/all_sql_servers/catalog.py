from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllSqlServers
MAPPING = {
    'Computer': 'computer',
    'IsRunning': 'is_running',
    'Manufacturer': 'manufacturer',
    'SQL-version': 'sql_version',
    'SQL-edition': 'sql_edition',
    'InstanceName': 'instance_name',
    'IsClustered': 'is_clustered',
    'ClusterName': 'cluster_name',
    'LastActiveScan': 'last_active_scan',
    'Computer Procs': 'number_of_processors',
    'Computer Cores': 'number_of_cores',
    'Logical Processors': 'logical_processors',
    'Computer-ProcType': 'computer_processor_type',
    'HostName': 'host_name',
    '#Host-Procs': 'host_number_of_processors',
    '#Host-Cores': 'host_number_of_cores',
    'CoresPerProc': 'cores_per_processor',
    '#Host-Threads': 'host_number_of_threads',
    'Hyperthreading': 'hyperthreading',
    'ServerType': 'server_type',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'All SQL Servers',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'computer',
                    'is_running',
                    'manufacturer',
                    'sql_version',
                    'sql_edition',
                    'instance_name',
                    'is_clustered',
                    'cluster_name',
                    'last_active_scan',
                    'number_of_processors',
                    'number_of_cores',
                    'logical_processors',
                    'computer_processor_type',
                    'host_name',
                    'host_number_of_processors',
                    'host_number_of_cores',
                    'cores_per_processor',
                    'host_number_of_threads',
                    'server_type',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All SQL Servers', 'SQL_Servers', 'All_SQLservers', 'All_SQLServers']
        ],
    },
]
