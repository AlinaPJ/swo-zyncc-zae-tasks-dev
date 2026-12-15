# %%
from transformations import base_transformers, lookup_tables
from transformations.hp_ud import validators


def physical_device_model_and_manufacturer(value, raw_data_model):
    device = validators.model_and_manufacturer_extraction(value)

    return {
        **base_transformers.lookup_or_empty(
            device['model'],
            raw_data_model,
            table=lookup_tables.machine_models.PHYSICAL_MODELS,
        ),
        **base_transformers.lookup_or_empty(
            device['manufacturer'],
            raw_data_model,
            table=lookup_tables.machine_models.PHYSICAL_VENDORS,
        ),
    }
