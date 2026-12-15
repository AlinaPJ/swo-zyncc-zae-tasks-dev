# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'All DataCenters with Hosts and VMs',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'datacenter',
            'host_computer_name',
        ],
        'mapping': {
            'Organization': 'organisation',
            'Organisation': 'organisation',
            'DataCenterPlatform': 'datacenter_platform',
            'Datacenter name': 'datacenter',
            'DCCProcessorCount': 'dcc_processor_count',
            'DCCTotalCoreCount': 'dcc_total_core_count',
            'DRS enabled': 'drs_enabled',
            'High availability enabled': 'high_availability_enabled',
            'Computer name': 'host_computer_name',
            'HostConfigurationName': 'host_configuration_name',
            'HostOperatingSystem': 'host_operating_system',
            'HostProcessorCount': 'host_processor_count',
            'HostTotalCoreCount': 'host_total_core_count',
            'HostLogicalProcessorCount': 'host_logical_processor_count',
            'HostProcessorType': 'host_processor_type',
            'HostLastScanDate': 'host_last_scan_date',
            'HostStatus': 'host_status',
            'VirtualMachine': 'virtual_machine',
            'VMConfigurationName': 'vm_configuration_name',
            'VMManufacturer': 'vm_manufacturer',
            'VMModel': 'vm_model',
            'Operating system': 'operating_system',
            'VMType': 'vm_type',
            'Power state': 'power_state',
            'Processors': 'processors',
            'Processor cores': 'processor_cores',
            'Logical processors': 'logical_processors',
            'Processor type': 'processor_type',
            'VMLastScandate': 'vm_last_scan_date',
            'Inventoried': 'inventoried',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.AllDatacenters,
        ),
    },
]
