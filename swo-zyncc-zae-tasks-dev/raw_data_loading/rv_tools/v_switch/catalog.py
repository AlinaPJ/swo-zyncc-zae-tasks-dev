# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VSwitch
MAPPING = {
    '# Ports': 'number_of_ports',
    'Burst': 'burst_size',
    'Cluster': 'cluster',
    'Datacenter': 'datacenter',
    'Forged Transmits': 'forged_transmits',
    'Free Ports': 'free_ports',
    'Host': 'esxi_host',
    'MTU': 'mtu',
    'Mac Changes': 'mac_changes',
    'Notify Switch': 'notify_switch',
    'Offload': 'csum_offload',
    'Peak': 'peak_bandwidth',
    'Policy': 'policy',
    'Promiscuous Mode': 'allow_promiscuous',
    'Reverse Policy': 'reverse_policy',
    'Rolling Order': 'rolling_order',
    'Switch': 'switch',
    'TSO': 'tcp_segmentation_offloading',
    'Traffic Shaping': 'traffic_shaping',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'Width': 'average_bandwidth',
    'Zero Copy Xmit': 'zero_copy_xmit',
    'vSwitchAllowPromiscuous': 'allow_promiscuous',
    'vSwitchAverageBandwidth': 'average_bandwidth',
    'vSwitchBurstSize': 'burst_size',
    'vSwitchCluster': 'cluster',
    'vSwitchCsumOffload': 'csum_offload',
    'vSwitchDatacenter': 'datacenter',
    'vSwitchForgedTransmits': 'forged_transmits',
    'vSwitchFreePorts': 'free_ports',
    'vSwitchHost': 'esxi_host',
    'vSwitchInstanceUUID': 'vi_sdk_uuid',
    'vSwitchMTU': 'mtu',
    'vSwitchMacChanges': 'mac_changes',
    'vSwitchName': 'switch',
    'vSwitchNotifySwitches': 'notify_switch',
    'vSwitchNumPorts': 'number_of_ports',
    'vSwitchPeakBandwidth': 'peak_bandwidth',
    'vSwitchPolicy': 'policy',
    'vSwitchReversePolicy': 'reverse_policy',
    'vSwitchRollingOrder': 'rolling_order',
    'vSwitchTCPSegmentation': 'tcp_segmentation_offloading',
    'vSwitchTrafficShaping': 'traffic_shaping',
    'vSwitchVISDKServer': 'vi_sdk_server',
    'vSwitchZeroCopyXmit': 'zero_copy_xmit',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'vSwitch',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
