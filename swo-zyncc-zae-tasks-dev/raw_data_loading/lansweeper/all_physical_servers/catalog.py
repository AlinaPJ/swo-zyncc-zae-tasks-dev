from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllPhysicalServers
MAPPING = {
    'AssetName': 'asset_name',
    'Caption': 'caption',
    'NumberOfProcessors': 'number_of_processors',
    'CoresPerProc': 'cores_per_processor',
    'Threads': 'number_of_threads',
    'Hyperthreading': 'hyperthreading',
    'model': 'model',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Memory',
    'TotalFree',
    'TotalSize',
    'Disks',
]

SECTIONS = [
    {
        'name': 'All Physical Servers',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'asset_name',
                    'caption',
                    'number_of_processors',
                    'cores_per_processor',
                    'number_of_threads',
                    'model',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All Physical Servers', 'All_PhysicalServers', 'All_Physicalmachines']
        ],
    },
]
