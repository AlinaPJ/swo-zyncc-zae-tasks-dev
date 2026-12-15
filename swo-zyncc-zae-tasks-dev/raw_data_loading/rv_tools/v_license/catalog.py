# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VLicense
MAPPING = {
    'Cost Unit': 'cost_unit',
    'Expiration Date': 'expiration_date',
    'Features': 'features',
    'Key': 'key',
    'Labels': 'labels',
    'Name': 'license_name',
    'Total': 'total',
    'Used': 'used',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'vLicenseCostUnit': 'cost_unit',
    'vLicenseExpirationDate': 'expiration_date',
    'vLicenseFeatures': 'features',
    'vLicenseInstanceUUID': 'vi_sdk_uuid',
    'vLicenseKey': 'key',
    'vLicenseLabels': 'labels',
    'vLicenseName': 'license_name',
    'vLicenseTotal': 'total',
    'vLicenseUsed': 'used',
    'vLicenseVISDKServer': 'vi_sdk_server',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vLicense',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
