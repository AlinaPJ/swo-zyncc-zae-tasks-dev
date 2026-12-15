# %%
from functools import partial

from zae_data_models import azure_exports

from raw_data_loading.azure_exports import processors

MODEL_MAPPINGS = [
    (azure_exports.SubscriptionProperties, ['offer_type']),
    (azure_exports.Subscription, ['subscription_name', 'subscription_id']),
    (azure_exports.ResourceGroup, ['resource_group']),
    (azure_exports.Resource, ['type', 'name', 'kind']),
    (
        azure_exports.ResourceProperties,
        [
            'identity',
            'image',
            'license',
            'license_type',
            'properties',
            'size',
            'sql_image_sku',
            'sql_status',
            'vm_status',
        ],
    ),
]

MAPPING = {
    'VMname': 'name',
    'VMStatus': 'vm_status',
    'SQLStatus': 'sql_status',
    'lic': 'license_type',
    'image': 'image',
    'resourceGroup': 'resource_group',
    'subscriptionId': 'subscription_id',
    'sku': 'sql_image_sku',
    'properties': 'properties',
    'identity': 'identity',
    'kind': 'kind',
    'type': 'type',
    'VMSize': 'size',
    'Offertype': 'offer_type',
    'SubscriptionName': 'subscription_name',
}

COLUMNS_TO_DROP = [
    'OSlicenseType',  # TODO: Decide what to do with this column ; drop for now
    'vCPU',
    'STDAHBCores',
    'ENTAHBCores',
    'HybridBenefit',
]

SECTIONS = [
    {
        'name': 'Azure SQL VMs',
        'header': list(MAPPING.values()),
        'mapping': MAPPING,
        'ignored_columns': COLUMNS_TO_DROP,
        'processor': partial(
            processors.process_csv_data,
            model_mappings=MODEL_MAPPINGS,
        ),
    },
]
