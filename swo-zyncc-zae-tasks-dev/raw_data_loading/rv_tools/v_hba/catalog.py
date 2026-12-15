# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VHba
MAPPING = {
    'Bus': 'bus',
    'Cluster': 'cluster',
    'Datacenter': 'datacenter',
    'Device': 'device',
    'Driver': 'driver',
    'Host': 'esxi_host',
    'Model': 'model',
    'Pci': 'pci',
    'Status': 'status',
    'Type': 'type',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'WWN': 'world_wide_name',
    'vHBABus': 'bus',
    'vHBACluster': 'cluster',
    'vHBADatacenter': 'datacenter',
    'vHBADevice': 'device',
    'vHBADriver': 'driver',
    'vHBAHostName': 'esxi_host',
    'vHBAInstanceUUID': 'vi_sdk_uuid',
    'vHBAModel': 'model',
    'vHBAPci': 'pci',
    'vHBAStatus': 'status',
    'vHBAType': 'type',
    'vHBAVISDKServer': 'vi_sdk_server',
    'vHBAWorldWideName': 'world_wide_name',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vHBA',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
