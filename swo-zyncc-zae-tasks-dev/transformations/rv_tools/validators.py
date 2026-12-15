# %%
import ipaddress

from transformations import base_validators, lookup_tables
from transformations.exceptions import ValidationError


def dns_name(value, raw_data_model):
    host_name = value if value and 'None' not in value else raw_data_model.vm_name

    base_validators.host_name(host_name, raw_data_model, numeric_suffix_as_name=True)


def ipaddress_validator(value, raw_data_model, allow_none=False):
    if not allow_none:
        base_validators.is_not_none(value, raw_data_model)
    elif value is None:
        return None

    if value:
        try:
            ipaddress.ip_address(value)
        except ValueError:
            raise ValidationError(f"Value '{value}' is not a valid ip-address")


def operating_system(value, raw_data_model):
    if value:
        return base_validators.is_in_lookup_table_soft(
            value,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            table_name='operating_system.OPERATING_SYSTEMS',
        )
    elif raw_data_model.os_according_to_the_configuration_file:
        return base_validators.is_in_lookup_table_soft(
            raw_data_model.os_according_to_the_configuration_file,
            raw_data_model,
            table=lookup_tables.operating_system.OPERATING_SYSTEMS,
            table_name='operating_system.OPERATING_SYSTEMS',
        )


def vcenter_version_check_soft(value, raw_data_model):
    messages = set()
    validation_error = base_validators.is_in_lookup_table_soft(
        value,
        raw_data_model,
        table=lookup_tables.vmware.vmware.VCENTER_VERSIONS,
        table_name='vmware.vmware.VCENTER_VERSIONS',
    )
    if validation_error:
        messages.update(validation_error)

    return messages
