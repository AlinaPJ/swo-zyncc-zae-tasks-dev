from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllDevices
MAPPING = {
    'ExistsInAD': 'exists_in_ad',
    'EnabledInAD': 'enabled_in_ad',
    'Type': 'type',
    'AssetID': 'asset_id',
    'AssetName': 'asset_name',
    'Domain': 'domain',
    'IPAddress': 'ip_address',
    'Manufacturer': 'manufacturer',
    'Model': 'model',
    'OperatingSystem': 'operating_system',
    'AD OU': 'ad_ou',
    'LastLogonAD': 'last_logon_ad',
    'OperatingSystemAD': 'operating_system_ad',
    'Last successful disco': 'last_successful_discovery',
    'Count in Review': 'count_in_review',
    'Computer Type': 'computer_type',
    'LastScanResult': 'last_scan_result',
    'ErrorText': 'error_text',
    'ErrorMessage': 'error_message',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Memory',
    'Disks',
    'TotalSize',
    'TotalFree',
]

SECTIONS = [
    {
        'name': 'All Devices',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'type',
                    'asset_name',
                    'domain',
                    'ip_address',
                    'manufacturer',
                    'model',
                    'operating_system',
                    'ad_ou',
                    'operating_system_ad',
                    'last_successful_discovery',
                    'count_in_review',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All Devices', 'All_Devices', 'All_devices']
        ],
    },
]
