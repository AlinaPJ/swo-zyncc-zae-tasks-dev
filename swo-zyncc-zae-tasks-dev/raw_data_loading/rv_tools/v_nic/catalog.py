# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VNic
MAPPING = {
    'Cluster': 'cluster',
    'Datacenter': 'datacenter',
    'Driver': 'driver',
    'Duplex': 'duplex',
    'Host': 'esxi_host',
    'MAC': 'mac',
    'Network Device': 'network_device',
    'PCI': 'pci',
    'Speed': 'speed',
    'Switch': 'switch',
    'Uplink port': 'uplink_port',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'WakeOn': 'wakeon',
    'vNICInstanceUUID': 'vi_sdk_uuid',
    'vNICVISDKServer': 'vi_sdk_server',
    'vNicCluster': 'cluster',
    'vNicDatacenter': 'datacenter',
    'vNicDevice': 'network_device',
    'vNicDriver': 'driver',
    'vNicDuplex': 'duplex',
    'vNicHostName': 'esxi_host',
    'vNicMac': 'mac',
    'vNicPci': 'pci',
    'vNicSpeed': 'speed',
    'vNicSwitch': 'switch',
    'vNicUplinkPort': 'uplink_port',
    'vNicWakeOn': 'wakeon',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vNIC',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
