# %%
import json

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db

from transformations import base_validators, lookup_tables
from transformations.azure_exports.transformers import _path_to_resource
from transformations.exceptions import ValidationError
from transformations.lookup_tables.azure_exports import resource_type


def is_valid_os_combined(value, raw_data_model):
    """Validate that the concat of os_type + os_version is in OPERATING_SYSTEMS lookup."""
    os_type = value
    os_version = raw_data_model.os_version

    # TODO: revise if we need to return None instead. Further scenario input is required to decide.
    # If changing how to handle None types, do revise corresponding transformer as well.
    if not os_type:
        raise ValidationError(
            f"OS Type is None for model: '{raw_data_model._id}'.",
        )

    combined = os_type if not os_version else f'{os_type} {os_version}'
    base_validators.is_in_lookup_table(
        value=combined,
        raw_data_model=raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        table_name='lookup_tables.operating_system.OPERATING_SYSTEMS',
    )


def validate_related_windows_server_vms_objects(value, raw_data_model):
    try:
        resource = db.get_one_related(raw_data_model, _path_to_resource)
        if resource:
            base_validators.host_name(
                value=resource.name,
                raw_data_model=raw_data_model,
            )
    except MultipleObjectsReturned:
        raise ValidationError(
            f"Multiple related Windows Server VMs found for model '{raw_data_model._id}'.",
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f"No related Windows Server VM found for model '{raw_data_model._id}'.",
        )


def validate_related_sql_vms_objects(value, raw_data_model):
    try:
        resource = db.get_one_related(raw_data_model, _path_to_resource)
        if resource:
            base_validators.host_name(
                value=resource.name,
                raw_data_model=raw_data_model,
            )
    except MultipleObjectsReturned:
        raise ValidationError(
            f"Multiple related SQL VMs found for model '{raw_data_model._id}'.",
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f"No related SQL VM found for model '{raw_data_model._id}'.",
        )


def validate_sql_image(value, raw_data_model):
    sql_info, _, os_info = value.partition('-')

    base_validators.is_in_lookup_table(
        value=sql_info,
        raw_data_model=raw_data_model,
        table=lookup_tables.database.SOFTWARE_COMPONENTS,
        table_name='lookup_tables.database.SOFTWARE_COMPONENTS',
    )

    base_validators.is_in_lookup_table(
        value=os_info,
        raw_data_model=raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        table_name='lookup_tables.operating_system.OPERATING_SYSTEMS',
    )


def is_valid_sku_json(value, raw_data_model):
    """Validate that the sku field is valid JSON and capacity is an integer."""
    if value is None:
        return None

    try:
        sku_data = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        raise ValidationError(f"SKU field is not valid JSON: '{value[:100]}'")

    capacity = sku_data.get('capacity')
    if capacity is not None:
        base_validators.is_integer(str(capacity), raw_data_model)


def validate_related_sql_paas_objects(value, raw_data_model):
    """Validate that the related Resource exists for a SQL PaaS ResourceProperties.

    Also raises ValidationError for managed instance types, as these are not yet
    supported and should be flagged for content development.
    """
    try:
        resource = db.get_one_related(raw_data_model, _path_to_resource)
        if not resource or not resource.name:
            raise ValidationError(
                f"Related Resource has no name for model '{raw_data_model._id}'.",
            )
        if resource.type and resource.type.lower() not in resource_type.RESOURCE_TYPE:
            raise ValidationError(
                f"Managed instance type '{resource.type}' is not yet supported for model '{raw_data_model._id}'. "
                f'Please involve content development.',
            )
    except MultipleObjectsReturned:
        raise ValidationError(
            f"Multiple related Resources found for model '{raw_data_model._id}'.",
        )
    except ObjectDoesNotExist:
        raise ValidationError(
            f"No related Resource found for model '{raw_data_model._id}'.",
        )


def azure_power_state(value, raw_data_model, allow_none=False):
    """Validate that the vm_status field is in the POWERSTATES lookup table."""
    powerstate_value = f'{value} azure' if value is not None else None
    base_validators.is_in_lookup_table(
        value=powerstate_value,
        raw_data_model=raw_data_model,
        table=lookup_tables.powerstates.POWERSTATES,
        table_name='lookup_tables.powerstates.POWERSTATES',
        allow_none=allow_none,
    )
