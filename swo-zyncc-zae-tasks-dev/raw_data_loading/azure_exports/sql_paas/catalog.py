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
            'license_type',
            'properties',
            'sku',
        ],
    ),
]

MAPPING = {
    'name': 'name',
    'Offertype': 'offer_type',
    'type': 'type',
    'subscriptionId': 'subscription_id',
    'SubscriptionName': 'subscription_name',
    'resourceGroup': 'resource_group',
    'licenseType': 'license_type',
    'sku': 'sku',
    'kind': 'kind',
    'properties': 'properties',
}

COLUMNS_TO_DROP = [
    'vCPU',
    'SKUName',
    'SKUTier',
    'vCore',
    'AdditionalInfo',
    'STDAHBcores',
    'ENTAHBcores',
    'ConverttoSTDcores',
    'ConverttoENTcores',
    'HybridBenefit',
]

SECTIONS = [
    {
        'name': 'Azure SQL PaaS',
        'header': list(MAPPING.values()),
        'mapping': MAPPING,
        'ignored_columns': COLUMNS_TO_DROP,
        'processor': partial(
            processors.process_csv_data,
            model_mappings=MODEL_MAPPINGS,
        ),
    },
]
