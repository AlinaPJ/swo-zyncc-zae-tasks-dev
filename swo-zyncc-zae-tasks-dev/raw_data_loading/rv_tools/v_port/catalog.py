# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VPort
MAPPING = {
    'Burst': 'burst_size',
    'Cluster': 'cluster',
    'Datacenter': 'datacenter',
    'Forged Transmits': 'forged_transmits',
    'Host': 'esxi_host',
    'Mac Changes': 'mac_changes',
    'Notify Switch': 'notify_switches',
    'Offload': 'csum_offload',
    'Peak': 'peak_bandwidth',
    'Policy': 'policy',
    'Port Group': 'port_name',
    'Promiscuous Mode': 'allow_promiscuous',
    'Reverse Policy': 'reverse_policy',
    'Rolling Order': 'rolling_order',
    'Switch': 'switch',
    'TSO': 'tcp_segmentation_offloading',
    'Traffic Shaping': 'traffic_shaping',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'VLAN': 'vlan',
    'Width': 'average_bandwidth',
    'Zero Copy Xmit': 'zero_copy_xmit',
    'vPortAllowPromiscuous': 'allow_promiscuous',
    'vPortAverageBandwidth': 'average_bandwidth',
    'vPortBurstSize': 'burst_size',
    'vPortCluster': 'cluster',
    'vPortCsumOffload': 'csum_offload',
    'vPortDatacenter': 'datacenter',
    'vPortForgedTransmits': 'forged_transmits',
    'vPortHost': 'esxi_host',
    'vPortInstanceUUID': 'vi_sdk_uuid',
    'vPortMacChanges': 'mac_changes',
    'vPortName': 'port_name',
    'vPortNotifySwitches': 'notify_switches',
    'vPortPeakBandwidth': 'peak_bandwidth',
    'vPortPolicy': 'policy',
    'vPortReversePolicy': 'reverse_policy',
    'vPortRollingOrder': 'rolling_order',
    'vPortSwitch': 'switch',
    'vPortTCPSegmentation': 'tcp_segmentation_offloading',
    'vPortTrafficShaping': 'traffic_shaping',
    'vPortVISDKServer': 'vi_sdk_server',
    'vPortVLAN': 'vlan',
    'vPortZeroCopyXmit': 'zero_copy_xmit',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vPort',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
