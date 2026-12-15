from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.DcOverview
MAPPING = {
    'Cluster': 'cluster',
    'Host': 'host',
    'NumCPU': 'number_of_processors',
    'NumCores': 'number_of_cores',
    'CoresPerProc': 'cores_per_processor',
    'NumThreads': 'number_of_threads',
    'Hyperthreading': 'hyperthreading',
    'AllVMs': 'all_vms',
    'ActiveVMs': 'active_vms',
    'InactiveVMs': 'inactive_vms',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'DC Overview',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'cluster',
                    'host',
                    'number_of_processors',
                    'cores_per_processor',
                    'number_of_threads',
                    'hyperthreading',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['DC Overview', 'DC_Overview', 'Cluster_Overview']
        ],
    },
]
