# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VSource
MAPPING = {
    'API type': 'api_type',
    'API version': 'api_version',
    'Build': 'build',
    'Fullname': 'full_name',
    'Name': 'name',
    'OS type': 'os_type',
    'Patch level': 'patch_level',
    'Product line': 'product_line',
    'Product name': 'product_name',
    'Product version': 'product_version',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'Vendor': 'vendor',
    'Version': 'version',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vSource',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
