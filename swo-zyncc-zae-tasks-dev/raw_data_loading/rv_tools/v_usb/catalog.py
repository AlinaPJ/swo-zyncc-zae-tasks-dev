# %%
from functools import partial

from zae_data_models import rv_tools

from raw_data_loading.rv_tools import processors

MODEL_CLASS = rv_tools.VUsb
MAPPING = {
    'Annotation': 'annotation',
    'Auto connect': 'auto_connect',
    'Bus number': 'bus_number',
    'Cluster': 'cluster',
    'Connected': 'connected',
    'Datacenter': 'datacenter',
    'Device Node': 'device_node',
    'Device Type': 'device_type',
    'EHCI enabled': 'ehci_enabled',
    'Family': 'family',
    'Folder': 'folder',
    'Host': 'host',
    'OS according to the VMware tools': 'os_according_to_vmware_tools',
    'OS according to VMware tools': 'os_according_to_vmware_tools',
    'OS according to the configuration file': 'os_according_to_the_configuration_file',
    'Powerstate': 'powerstate',
    'SRM Placeholder': 'srm_placeholder',
    'Select': 'select',
    'Speed': 'speed',
    'Template': 'template',
    'Unit number': 'unit_number',
    'VI SDK Server': 'vi_sdk_server',
    'VI SDK UUID': 'vi_sdk_uuid',
    'VM ID': 'vm_id',
    'VM UUID': 'vm_uuid',
    'VM': 'vm_name',
    'VMRef': 'vmref',
    'vUSBAutoConnect': 'auto_connect',
    'vUSBBusNumber': 'bus_number',
    'vUSBCluster': 'cluster',
    'vUSBConnected': 'connected',
    'vUSBDatacenter': 'datacenter',
    'vUSBEHCIEnabled': 'ehci_enabled',
    'vUSBFamily': 'family',
    'vUSBFolder': 'folder',
    'vUSBHost': 'host',
    'vUSBInstanceUUID': 'vi_sdk_uuid',
    'vUSBLabel': 'device_node',
    'vUSBNotes': 'annotation',
    'vUSBOS': 'os_according_to_the_configuration_file',
    'vUSBOSTools': 'os_according_to_vmware_tools',
    'vUSBObjectID': 'vm_id',
    'vUSBPowerstate': 'powerstate',
    'vUSBSRMPlaceholder': 'srm_placeholder',
    'vUSBSpeed': 'speed',
    'vUSBSummary': 'device_type',
    'vUSBTemplate': 'template',
    'vUSBUUID': 'vm_uuid',
    'vUSBUnitNumber': 'unit_number',
    'vUSBVISDKServer': 'vi_sdk_server',
    'vUSBVMName': 'vm_name',
    'vUSBVMRef': 'vmref',
}

CUSTOM_FIELDS_TO_IGNORE = [
    'Dell EMC vProxy Cleanup Descriptor',
    'Dell EMC vProxy FLR Session',
    'Dell EMC vProxy Session',
    'DPMLastRefreshTimeTicks_AZ-BACKUP02.CITAR.local',
    'DPMServer',
    'EMC vProxy Cleanup Descriptor',
    'EMC vProxy FLR Session',
    'EMC vProxy Session',
    'Last EMC vProxy Backup',
]

SECTIONS = [
    {
        'name': 'vUSB',
        'header': [],  # Empty to allow any header
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=MODEL_CLASS,
        ),
    },
]
