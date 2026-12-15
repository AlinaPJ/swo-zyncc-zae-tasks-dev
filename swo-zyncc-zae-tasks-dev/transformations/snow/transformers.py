# %%
from transformations import base_transformers, base_validators, lookup_tables
from transformations.snow import validators
from transformations.utils import get_from_same_evidence_set


def ip_address(value, raw_data_model, model_class, attempt_reconstruction: bool = True):
    if value and '0:0:0:0:0:0:0:0' in value:
        return {}

    objects = get_from_same_evidence_set(
        raw_data_model,
        model_class,
        _id__ne=raw_data_model._id,
        ip_address=value,
    )

    if objects:
        return {}
    else:
        value = validators.select_ip_address(value)
        if attempt_reconstruction:
            result = base_transformers.reconstruct_ip_address(value, raw_data_model, field_name='ip_address')
            if result:
                return result
        return base_transformers.process_host_name(value, raw_data_model, allow_none=True)


def host_cores(value, raw_data_model):
    return {'number_of_cores': calculate_number_of_cores(value, raw_data_model.processors)}


def number_of_cores(value, raw_data_model, allow_none=False):
    if allow_none and (raw_data_model.total_cores is None or raw_data_model.processors is None):
        return {}

    return {'number_of_cores': calculate_number_of_cores(raw_data_model.total_cores, raw_data_model.processors)}


def calculate_number_of_cores(total_core_count, processor_count):
    return int(int(total_core_count) / int(processor_count))


def all_computers_operating_system(value, raw_data_model):
    return base_transformers.lookup_or_empty(
        validators.select_all_computers_operating_system(value, raw_data_model),
        raw_data_model,
        table=lookup_tables.operating_system.OPERATING_SYSTEMS,
    )


def cores_per_processor(value, raw_data_model):
    """Transform cores_per_processor, falling back to total_cores / processors when missing."""
    if value not in (None, ''):
        return {'number_of_cores': int(value)}

    if raw_data_model.total_cores not in (None, '') and raw_data_model.processors not in (None, ''):
        return {
            'number_of_cores': calculate_number_of_cores(raw_data_model.total_cores, raw_data_model.processors),
        }

    return {}


def split_full_name(
    value,
    raw_data_model,
    first_name_field='first_name',
    last_name_field='last_name',
    extract_brackets=False,
):
    if not value:
        result = {first_name_field: None, last_name_field: None}
        if extract_brackets:
            result['username'] = None
        return result

    if extract_brackets:
        # ApplicationsPerUser name format: "John Smith (jsmith)" or "jsmith" (bare username).
        # When brackets are present, the person's name is before the brackets; split that into first/last.
        # When absent, only a username is available and no person name can be derived.
        bracket_match = validators.BRACKET_CONTENT_PATTERN.search(value)
        if bracket_match:
            person_name = value[: value.index('(')].strip()
            parts = person_name.split(None, 1)
            username = bracket_match.group(1).lower()
        else:
            parts = []
            username = value.lower()
    else:
        parts = value.strip().split(None, 1)
        username = None

    first_name = parts[0].lower() if parts else None
    last_name = parts[1].lower() if len(parts) > 1 else None

    result = {first_name_field: first_name, last_name_field: last_name}
    if extract_brackets:
        result['username'] = username
    return result


def all_datacenters_host_cores(value, raw_data_model):
    """Calculate number_of_cores and threads_per_core for AllDatacenters host.

    number_of_cores = host_total_core_count / host_processor_count
    threads_per_core = host_logical_processor_count / host_total_core_count (if available)
    """
    result = {
        'number_of_cores': calculate_number_of_cores(
            raw_data_model.host_total_core_count,
            raw_data_model.host_processor_count,
        ),
    }

    if raw_data_model.host_logical_processor_count is not None:
        result['threads_per_core'] = int(
            int(raw_data_model.host_logical_processor_count) / int(raw_data_model.host_total_core_count),
        )

    return result


def positive_logical_processors(value, raw_data_model):
    """Transform logical_processors into number_of_logical_processors only if value is a positive integer > 0."""
    if value is None:
        return {}

    try:
        int_value = int(value)
    except (ValueError, TypeError):
        return {}

    if int_value > 0:
        return {'number_of_logical_processors': int_value}

    return {}


def all_datacenters_vm_cores(value, raw_data_model):
    """Calculate number_of_cores for AllDatacenters VM using processor_cores / processors."""
    return {
        'number_of_cores': calculate_number_of_cores(
            raw_data_model.processor_cores,
            raw_data_model.processors,
        ),
    }


def all_datacenters_azure_vm_model(value, raw_data_model):
    """Look up Azure VM model in CLOUD_MODELS to find CloudConfiguration and processor details.

    The vm_model field may be formatted as "Standard B4ms (B B4ms)" - the content between
    brackets is extracted and used as the lookup key (lowercased). When no brackets are
    present the raw value itself is used as the key. Returns an empty dict when no match.
    """
    if not value:
        return {}

    return base_transformers.lookup_or_empty(
        validators.extract_bracket_or_raw(value),
        raw_data_model,
        table=lookup_tables.manual.machine.CLOUD_MODELS,
    )


def azure_logical_processors(value, raw_data_model):
    """Prefer CLOUD_MODELS logical processor count; fall back to the report field.

    Looks up vm_model in CLOUD_MODELS first. When that yields a
    number_of_logical_processors value it wins; otherwise falls back to the
    report's own logical_processors via positive_logical_processors.
    """
    cloud_result = all_datacenters_azure_vm_model(raw_data_model.vm_model, raw_data_model)
    if 'number_of_logical_processors' in cloud_result:
        return {'number_of_logical_processors': cloud_result['number_of_logical_processors']}

    return positive_logical_processors(value, raw_data_model)


def azure_cloud_model(value, raw_data_model):
    """Build CloudConfiguration data for AllComputers VMs identified as Azure by their model.

    The provider is always Microsoft, since these rows are routed purely on the model containing
    'Azure' (manufacturer is not checked). Instance details are added when the model is found in
    CLOUD_MODELS.
    """
    return {
        'provider': 'microsoft',
        **base_transformers.lookup_or_empty(value, raw_data_model, table=lookup_tables.machine_models.CLOUD_MODELS),
    }


def lookup_sql_server_application_name(value, raw_data_model):
    """Look up SQL Server application name in database.SOFTWARE_COMPONENTS.

    The Snow report prefixes names with 'Microsoft ' (e.g.
    'Microsoft SQL Server 2019 Standard Edition (64-bit)'),
    so this is stripped before lookup to match the table keys
    (e.g. 'sql server 2019 standard edition (64-bit)').
    """
    key = base_validators.make_lookup_key(value)
    key = key.removeprefix('microsoft ')

    return base_transformers.clean_lookup_value(
        lookup_tables.database.SOFTWARE_COMPONENTS[key],
    )
