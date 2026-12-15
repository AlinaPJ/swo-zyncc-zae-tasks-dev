# %%
from functools import partial

from zae_data_models import azure_exports

from transformations import base_transformers, base_validators, lookup_tables
from transformations.azure_exports import loaders, transformers, validators

TRANSFORMATIONS = [
    # ===== Windows Server VMs =====
    {
        'name': 'AbstractMachine, CloudConfiguration and SoftwareComponent from Windows Server VMs',
        'model_class': azure_exports.ResourceProperties,
        'filters': {
            'os_type__ne': None,
        },
        'validators': {
            'vm_status': validators.azure_power_state,
            'size': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.CLOUD_MODELS,
                table_name='lookup_tables.machine_models.CLOUD_MODELS',
            ),
            'os_type': validators.is_valid_os_combined,
            '_id': validators.validate_related_windows_server_vms_objects,
        },
        'transformers': {
            'vm_status': transformers.azure_power_state,
            'size': partial(
                base_transformers.lookup,
                table=lookup_tables.machine_models.CLOUD_MODELS,
            ),
            'os_type': transformers.transform_os_combined,
            '_id': transformers.transform_resource_name,
        },
        'loader': loaders.load_windows_srv_vm,
    },
    # ===== SQL VMs =====
    # TODO: properties has 'provisioningState' as attribute. Ideally in future build lookup table for it
    # and create associated changes in raw data loading/models and infrastructure data models
    {
        'name': 'AbstractMachine, CloudConfiguration and SoftwareComponent from SQL VMs',
        'model_class': azure_exports.ResourceProperties,
        'filters': {
            'sql_image_sku__ne': None,
        },
        'validators': {
            'vm_status': validators.azure_power_state,
            'size': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.machine_models.CLOUD_MODELS,
                table_name='lookup_tables.machine_models.CLOUD_MODELS',
            ),
            'sql_image_sku': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.DATABASE_EDITIONS,
                table_name='lookup_tables.database.DATABASE_EDITIONS',
            ),
            'image': validators.validate_sql_image,
            '_id': validators.validate_related_sql_vms_objects,
        },
        'transformers': {
            'vm_status': transformers.azure_power_state,
            'size': partial(
                base_transformers.lookup,
                table=lookup_tables.machine_models.CLOUD_MODELS,
            ),
            'sql_image_sku': partial(
                base_transformers.lookup,
                table=lookup_tables.database.DATABASE_EDITIONS,
            ),
            'image': transformers.transform_sql_image,
            '_id': transformers.transform_resource_name,
        },
        'loader': loaders.load_sql_vm,
    },
    # ===== SQL PaaS =====
    {
        'name': 'AbstractMachine, CloudConfiguration and SoftwareComponent from SQL PaaS',
        'model_class': azure_exports.ResourceProperties,
        'filters': {
            'sku__ne': None,
            'os_type': None,
            'sql_image_sku': None,
        },
        'validators': {
            'sku': validators.is_valid_sku_json,
            '_id': validators.validate_related_sql_paas_objects,
        },
        'transformers': {
            'sku': transformers.compute_sql_paas_additional_info,
            '_id': transformers.transform_sql_paas_resource_info,
        },
        'loader': loaders.load_sql_paas,
    },
]
