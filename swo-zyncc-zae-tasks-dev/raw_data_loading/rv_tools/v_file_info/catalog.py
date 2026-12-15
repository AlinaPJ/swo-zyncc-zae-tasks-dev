# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VFileInfo
MAPPING = {
    'File Name': 'file_name',
    'File Size in bytes': 'file_size_in_bytes',
    'File Type': 'file_type',
    'Friendly Path Name': 'friendly_path_name',
    'Internal Sort Column': 'sort_column',
    'Path': 'path',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'vFileInfoFileName': 'file_name',
    'vFileInfoFileSize': 'file_size_in_bytes',
    'vFileInfoFileType': 'file_type',
    'vFileInfoFriendlyPath': 'friendly_path_name',
    'vFileInfoPath': 'path',
    'vFileInfoSDKServer': 'vi_sdk_server',
    'vFileInfoSDKUUID': 'vi_sdk_uuid',
    'vFileInfoSortColumn': 'sort_column',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vFileInfo',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
