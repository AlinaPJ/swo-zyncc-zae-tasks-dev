# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.DvSwitch
MAPPING = {
    '# Ports': 'number_of_ports',
    '# VMs': 'number_of_vms',
    'Admin Name': 'contact_info_name',
    'CDP Operation': 'cdp_operation',
    'CDP Type': 'cdp_protocol',
    'Contact': 'contact_info_contact',
    'Created': 'created',
    'Datacenter': 'datacenter',
    'Description': 'description',
    'Host members': 'host_members',
    'In Avg': 'in_traffic_average',
    'In Burst': 'in_traffic_burst',
    'In Peak': 'in_traffic_peak',
    'In Traffic Shaping': 'in_traffic_shaping',
    'LACP Load Balance Alg.': 'lacp_load_balance_alg',
    'LACP Mode': 'lacp_mode',
    'LACP Name': 'lacp_name',
    'Max MTU': 'max_mtu',
    'Max Ports': 'max_ports',
    'Name': 'product_info_name',
    'Object ID': 'object_id',
    'Out Avg': 'out_traffic_average',
    'Out Burst': 'out_traffic_burst',
    'Out Peak': 'out_traffic_peak',
    'Out Traffic Shaping': 'out_traffic_shaping',
    'Switch': 'switch_name',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'Vendor': 'product_info_vendor',
    'Version': 'product_info_version',
    'dvSwitchCDPProtocol': 'cdp_protocol',
    'dvSwitchCDPoperation': 'cdp_operation',
    'dvSwitchContactInfoContact': 'contact_info_contact',
    'dvSwitchContactInfoName': 'contact_info_name',
    'dvSwitchCreateTime': 'created',
    'dvSwitchDatacenter': 'datacenter',
    'dvSwitchDescription': 'description',
    'dvSwitchHostMembers': 'host_members',
    'dvSwitchInTrafficAvg': 'in_traffic_average',
    'dvSwitchInTrafficBurst': 'in_traffic_burst',
    'dvSwitchInTrafficEnabled': 'in_traffic_shaping',
    'dvSwitchInTrafficPeak': 'in_traffic_peak',
    'dvSwitchInstanceUUID': 'vi_sdk_uuid',
    'dvSwitchLacpLoadBalance': 'lacp_load_balance_alg',
    'dvSwitchLacpMode': 'lacp_mode',
    'dvSwitchLacpName': 'lacp_name',
    'dvSwitchMaxMtu': 'max_mtu',
    'dvSwitchMaxPorts': 'max_ports',
    'dvSwitchName': 'switch_name',
    'dvSwitchNumPorts': 'number_of_ports',
    'dvSwitchNumVms': 'number_of_vms',
    'dvSwitchObjectID': 'object_id',
    'dvSwitchOutTrafficAvg': 'out_traffic_average',
    'dvSwitchOutTrafficBurst': 'out_traffic_burst',
    'dvSwitchOutTrafficEnabled': 'out_traffic_shaping',
    'dvSwitchOutTrafficPeak': 'out_traffic_peak',
    'dvSwitchProductInfoName': 'product_info_name',
    'dvSwitchProductInfoVendor': 'product_info_vendor',
    'dvSwitchProductInfoVersion': 'product_info_version',
    'dvSwitchVISDKServer': 'vi_sdk_server',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Application Name',
    'Application Owner',
    'Classification',
    'ClusterInvariantVMMId',
    'Creation Date',
    'Department',
    'Deprtment',
    'DPMLastRefreshTimeTicks_AZ-BACKUP02.CITAR.local',
    'DPMServer',
    'Environment',
    'Financial Owner',
    'SRM-com.vmware.vcDr:::protected',
    'Slot',
]

SECTIONS = [
    {
        'name': 'dvSwitch',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
