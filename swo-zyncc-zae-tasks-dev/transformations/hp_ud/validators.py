# %%
from transformations import base_validators, lookup_tables
from transformations.exceptions import ValidationError


def model_and_manufacturer_extraction(value):
    device_model = base_validators.make_lookup_key(value).rstrip('/').rpartition('/')[2]

    for vendor in sorted(lookup_tables.machine_models.PHYSICAL_VENDORS, key=len, reverse=True):
        if device_model.startswith(vendor):
            return {
                'model': device_model.removeprefix(vendor),
                'manufacturer': vendor,
            }
    raise ValidationError(f"Value '{device_model}' is not found in the 'machine_models.PHYSICAL_VENDORS' lookup table")


def physical_device_model_and_manufacturer(value, raw_data_model):
    try:
        device = model_and_manufacturer_extraction(value)
    except ValidationError:
        return {f"Value '{device}' is not found in the 'machine_models.PHYSICAL_VENDORS' lookup table"}
    else:
        return base_validators.is_in_lookup_table_soft(
            device['model'],
            raw_data_model,
            table=lookup_tables.machine_models.PHYSICAL_MODELS,
            table_name='machine_models.PHYSICAL_MODELS',
        )


def total_cores(value, raw_data_model, cpu_attribute, cores_per_socket_attribute):
    cores_per_socket = int(getattr(raw_data_model, cores_per_socket_attribute))
    if int(value) / int(getattr(raw_data_model, cpu_attribute)) != cores_per_socket:
        raise ValidationError(
            f'Value {value} divided by {getattr(raw_data_model, cpu_attribute)} is not equal to {getattr(raw_data_model, cores_per_socket_attribute)}',
        )
