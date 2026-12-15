# %%
from functools import partial

from zae_data_models import fnms

from raw_data_loading.fnms_reports.cloud_service_provider import processors

SECTIONS = [
    {
        'name': 'Cloud Service Provider Inventory',
        'header': [
            'cloud_service_provider',
            'device_name',
            'instance_type',
        ],
        'mapping': {
            'Availability type': 'availability_type',
            'Cloud service provider': 'cloud_service_provider',
            'Cloud service provider date': 'cloud_service_provider_date',
            'Cores': 'cores',
            'Creation date': 'creation_date',
            'Device name': 'device_name',
            'Instance ID': 'instance_id',
            'Instance region': 'instance_region',
            'Instance type': 'instance_type',
            'Inventoried': 'inventoried',
            'Inventory date': 'inventory_date',
            'Last known state': 'last_known_state',
            'MAC address': 'mac_address',
            'Threads per core': 'threads_per_core',
        },
        'ignored_columns': [
            'Account',
            'Availability zone',
            'Host',
            'Image ID',
            'Network ID',
            'Purchased option',
            'RDS license type',
            'SQL Server mobility',
            'Service type',
            'Subscription ID',
            'Tenant ID',
            'Windows Server AHB',
        ],
        'processor': partial(
            processors.process_csv_rows,
            model_class=fnms.CloudServiceProvider,
        ),
    },
]
