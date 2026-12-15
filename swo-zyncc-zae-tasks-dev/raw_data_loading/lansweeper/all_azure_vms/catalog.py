from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AllAzureVms
MAPPING = {
    'Name': 'name',
    'Region': 'region',
    'ProvisioningState': 'provisioning_state',
    'IsManagedDiskEnabled': 'is_managed_disk_enabled',
    'LicenseType': 'license_type',
    'PowerState': 'power_state',
    'Size': 'size',
    'OsType': 'os_type',
    'OsName': 'os_name',
    'OsVersion': 'os_version',
    'DiskImageOffer': 'disk_image_offer',
    'DiskImagePublisher': 'disk_image_publisher',
    'DiskImageSku': 'disk_image_sku',
    'DiskImageVersion': 'disk_image_version',
    'MaxDataDiskCount': 'max_data_disk_count',
    'MemoryInMb': 'memory_in_mb',
    'NumberOfCores': 'number_of_cores',
    'OsDiskSizeInMb': 'os_disk_size_in_mb',
    'ResourceDiskSizeInMb': 'resource_disk_size_in_mb',
    'Created at': 'created_at',
    'Last successful scan': 'last_successful_scan',
    'Last scan attempt': 'last_scan_attempt',
    'Statename': 'state_name',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'All Azure VMs',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [
                    'name',
                    'license_type',
                    'power_state',
                    'os_type',
                    'os_name',
                    'os_version',
                    'number_of_cores',
                    'last_successful_scan',
                ],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['All_AzureVMs', 'All_AzureMachines']
        ],
    },
]
