# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VScVmk
MAPPING = {
    'Cluster': 'cluster',
    'DHCP': 'dhcp',
    'Datacenter': 'datacenter',
    'Device': 'device',
    'Gateway': 'gateway',
    'Host': 'esxi_host',
    'IP 6 Address': 'ip_6_address',
    'IP 6 Gateway': 'ip_6_gateway',
    'IP Address': 'ip_4_address',
    'MTU': 'mtu',
    'Mac Address': 'mac_address',
    'Port Group': 'port_group',
    'Subnet mask': 'subnet_mask',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'vSC_VMKCluster': 'cluster',
    'vSC_VMKDHCP': 'dhcp',
    'vSC_VMKDatacenter': 'datacenter',
    'vSC_VMKDevice': 'device',
    'vSC_VMKGateway': 'gateway',
    'vSC_VMKGateway6': 'ip_6_gateway',
    'vSC_VMKHost': 'esxi_host',
    'vSC_VMKIP': 'ip_4_address',
    'vSC_VMKIP6': 'ip_6_address',
    'vSC_VMKInstanceUUID': 'vi_sdk_uuid',
    'vSC_VMKMAC': 'mac_address',
    'vSC_VMKMTU': 'mtu',
    'vSC_VMKMask': 'subnet_mask',
    'vSC_VMKPortGroup': 'port_group',
    'vSC_VMKVISDKServer': 'vi_sdk_server',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vSC_VMK',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
