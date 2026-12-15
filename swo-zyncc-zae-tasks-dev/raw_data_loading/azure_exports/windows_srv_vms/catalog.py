# %%
from functools import partial

from zae_data_models import azure_exports

from raw_data_loading.azure_exports import processors

MODEL_MAPPINGS = [
    (azure_exports.SubscriptionProperties, ['offer_type']),
    (azure_exports.Subscription, ['subscription_name', 'subscription_id']),
    (azure_exports.ResourceGroup, ['resource_group']),
    (azure_exports.Resource, ['type', 'name']),
    (
        azure_exports.ResourceProperties,
        [
            'license_type',
            'os_publisher',
            'os_type',
            'os_version',
            'size',
            'vm_status',
        ],
    ),
]

MAPPING = {
    'VmName': 'name',
    'VMStatus': 'vm_status',
    'SubscriptionName': 'subscription_name',
    'subscriptionId': 'subscription_id',
    'resourceGroup': 'resource_group',
    'Size': 'size',
    'OSType': 'os_type',
    'OSVersion': 'os_version',
    'OSPublisher': 'os_publisher',
    'licenseType': 'license_type',
    'Offertype': 'offer_type',
}

COLUMNS_TO_DROP = [
    'vCPU',
    'AHBCores',
    'HybridBenefit',
]

SECTIONS = [
    {
        'name': 'Azure Windows Server VMs',
        'header': list(MAPPING.values()),
        'mapping': MAPPING,
        'ignored_columns': COLUMNS_TO_DROP,
        'processor': partial(
            processors.process_csv_data,
            model_mappings=MODEL_MAPPINGS,
        ),
    },
]
