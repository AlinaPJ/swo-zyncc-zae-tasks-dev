# %%
import regex as re

from transformations import base_validators, lookup_tables
from transformations.exceptions import IgnoranceError, ValidationError


def select_ip_address(value):
    if value is None:
        return None
    else:
        return value.partition(',')[0].partition(';')[0]


def is_ip_address(value, raw_data_model):
    if value and '0:0:0:0:0:0:0:0' not in value:
        return base_validators.is_ipaddress(
            select_ip_address(value),
            raw_data_model,
            allow_none=True,
            attempt_reconstruction=True,
        )


def deployment_check_missing_os(value, raw_data_model):
    if value:
        return None
    raise ValidationError(
        f'Operating system is missing for discovered machine "{raw_data_model.computer_name}".',
    )


def select_all_computers_operating_system(value, raw_data_model):
    """Prefer Snow's normalized OS, falling back only when that source value is empty."""
    return value or raw_data_model.operating_system


def all_computers_operating_system(value, raw_data_model):
    return base_validators.is_in_lookup_table_soft(
        select_all_computers_operating_system(value, raw_data_model),
        raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
        table_name='operating_system.OPERATING_SYSTEMS',
    )


def cores_per_processor(value, raw_data_model, allow_none=False):
    """Validate cores_per_processor, or its total_cores/processors fallback when missing."""
    if value not in (None, ''):
        return base_validators.is_integer(value, raw_data_model)

    if raw_data_model.total_cores not in (None, '') and raw_data_model.processors not in (None, ''):
        base_validators.is_positive_integer(raw_data_model.total_cores, raw_data_model)
        base_validators.is_positive_integer(raw_data_model.processors, raw_data_model)
        return None

    if allow_none:
        return None

    raise ValidationError(
        f'Cores per processor is missing for "{raw_data_model.computer_name}" and cannot be derived '
        'because total_cores and/or processors are also missing.',
    )


def is_sql_server_application_name(value, raw_data_model):
    """Validate that the SQL Server application name exists in database.SOFTWARE_COMPONENTS."""
    key = base_validators.make_lookup_key(value)
    key = key.removeprefix('microsoft ')

    return base_validators.is_in_lookup_table(
        key,
        raw_data_model,
        table=lookup_tables.database.SOFTWARE_COMPONENTS,
        table_name='database.SOFTWARE_COMPONENTS',
    )


def combined_lookup_computer_types_hypervisor(value, raw_data_model):
    base_validators.is_in_lookup_table_tuple(
        value,
        raw_data_model,
        table=lookup_tables.snow.snow_transformation_filters.COMBINED_COMPUTER_TYPES_HYPERVISOR,
        fields=('computer_types', 'hypervisor'),
        table_name='snow_transformation_filters.COMBINED_COMPUTER_TYPES_HYPERVISOR',
    )


def all_datacenters_host_computer_name(value, raw_data_model):
    """Validate host_computer_name exists on AllDatacenters rows."""
    if not value:
        raise ValidationError(
            f'host_computer_name is missing on AllDatacenters row "{raw_data_model._id}".',
        )
    base_validators.host_name(value, raw_data_model)


def all_datacenters_virtual_machine(value, raw_data_model):
    """Validate virtual_machine name exists on AllDatacenters rows."""
    if not value:
        raise ValidationError(
            f'virtual_machine is missing on AllDatacenters row "{raw_data_model._id}".',
        )
    base_validators.host_name(value, raw_data_model)


BRACKET_CONTENT_PATTERN = re.compile(r'\(([^)]+)\)')


def extract_bracket_or_raw(value):
    """Return bracket content when present, otherwise the raw value."""
    if not value:
        return None

    match = BRACKET_CONTENT_PATTERN.search(value)
    return match.group(1) if match else value


def virtual_machine_already_in_all_computers(value, raw_data_model):
    """Skip VirtualMachineHostHistory rows where the VM already exists in AllComputers.

    If the virtual_machine_name can be found as a computer_name in AllComputers
    within the same evidence set, the row is redundant and should be ignored.
    """
    from zae_data_models import snow

    from transformations.utils import get_from_same_evidence_set

    objects = get_from_same_evidence_set(
        raw_data_model,
        snow.AllComputers,
        computer_name=value,
    )

    if objects:
        raise IgnoranceError(
            f'Virtual machine "{value}" already exists in AllComputers within the same evidence set.',
        )


def all_datacenters_azure_vm_model(value, raw_data_model):
    """Soft-validate Azure vm_model bracket content against CLOUD_MODELS.

    Unmatched values become collected warnings so new variants can be onboarded
    without blocking the run.
    """
    if not value:
        return None

    return base_validators.is_in_lookup_table_soft(
        extract_bracket_or_raw(value),
        raw_data_model,
        table=lookup_tables.manual.machine.CLOUD_MODELS,
        table_name='manual.machine.CLOUD_MODELS',
    )
