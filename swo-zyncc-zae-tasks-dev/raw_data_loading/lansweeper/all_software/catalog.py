from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllSoftware
MAPPING = {
    'AssetName': 'asset_name',
    'SoftwarePublisher': 'software_publisher',
    'softwareName': 'software_name',
    'InstallType': 'install_type',
    'categorization': 'categorization',
    'Installdate': 'install_date',
    'LastActiveScan': 'last_active_scan',
    'OperatingSystem': 'operating_system',
    'Manufacturer': 'manufacturer',
    'Model': 'model',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'All Software',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'asset_name',
                    'software_publisher',
                    'software_name',
                    'last_active_scan',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All Software', 'All_Software', 'All-softwares']
        ],
    },
]
