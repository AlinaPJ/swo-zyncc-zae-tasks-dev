# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VHealth
MAPPING = {
    'Message type': 'message_type',
    'Message': 'message',
    'Name': 'name',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'vHealthInstanceUUID': 'vi_sdk_uuid',
    'vHealthMessage': 'message',
    'vHealthMessageType': 'message_type',
    'vHealthName': 'name',
    'vHealthVISDKServer': 'vi_sdk_server',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vHealth',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
