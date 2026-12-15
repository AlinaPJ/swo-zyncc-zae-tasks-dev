from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.LoggedOnUsersPerDevice
MAPPING = {
    'Username': 'user_name',
    'Userdomain': 'user_domain',
    'Name': 'name',
    'logontime': 'logon_time',
    'AssetName': 'asset_name',
    'Manufacturer': 'manufacturer',
    'Model': 'model',
    'Computer Type': 'computer_type',
    'OperatingSystem': 'operating_system',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'Logged On Users Per Device',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['LoggedOnUsersPerDevice', 'LoggedOnUsersperDevice']
        ],
    },
]
