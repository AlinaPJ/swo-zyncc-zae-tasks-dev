# %%
from zae_data_models import sap
from zae_data_models.base_models import RawDataRecord

from transformations import base_validators, lookup_tables, utils
from transformations.exceptions import IgnoranceError, ValidationError
from transformations.sap.transformers import transform_unit


def validate_system_configuration(value: str, raw_data_model: RawDataRecord) -> None:
    """Validate if system configuration in the same evidence set contains an id and a number.

    The id should always be at most 3 characters long and the number should always be an integer.

    """
    system_configurations = utils.get_from_same_evidence_set(raw_data_model, sap.SystemConfiguration)

    if not system_configurations:
        raise ValidationError(
            f"Related SystemConfiguration does not exist for evidence set: '{raw_data_model._evidence_set_id}'",
        )
    system_configuration = system_configurations[0]

    if not system_configuration.sap_system_id or not system_configuration.system_number:
        raise ValidationError('Related SystemConfiguration is missing its id or number')
    if system_configuration.sap_system_id and len(system_configuration.sap_system_id) > 3:
        raise ValidationError('Related SystemConfiguration contains an id that is too long')
    base_validators.is_integer(system_configuration.system_number, raw_data_model)


def validate_field_name(value: str, raw_data_model: RawDataRecord) -> None:
    """Validate if the field_name is TCD (this is the only allowed value for the S_TCODE object)."""
    base_validators.is_not_none(value, raw_data_model)
    if value.lower() != 'tcd':
        raise ValidationError(f"Value '{value}' is not allowed for S_TCODE object")


def validate_low_search_range(value: str, raw_data_model: RawDataRecord) -> None:
    """Validate if value is in the TSTC lookup table."""
    if value and '*' in value:
        value_prefix = value.partition('*')[0]
        if value_prefix and not any(key.startswith(value_prefix) for key in lookup_tables.sap.transactions.TSTC_ECC):
            raise ValidationError(f"Value '{value}' is not found in the sap.transactions.TSTC_ECC lookup table")
    else:
        base_validators.is_in_lookup_table(
            value,
            raw_data_model,
            table=lookup_tables.sap.transactions.TSTC_ECC,
            table_name='sap.transactions.TSTC_ECC',
            allow_none=True,
        )


def is_date_or_null(value: str, raw_data_model: RawDataRecord) -> None:
    """Validate if value is date or null and coalesce 0000-00-00 or 00000000 to None."""
    if value == '0000-00-00' or value == '00000000':
        return None
    base_validators.is_date_or_null(value, raw_data_model)


def is_date_or_null_soft(value: str, raw_data_model: RawDataRecord) -> set[str] | None:
    try:
        is_date_or_null(value, raw_data_model)
    except ValidationError as error:
        return {str(error)}


def is_client_id_or_null_soft(value: str, raw_data_model: RawDataRecord) -> None:
    if not value:
        return None
    base_validators.is_integer(value, raw_data_model)


def is_unit_soft(value: str, raw_data_model: RawDataRecord) -> set[str] | None:
    if not value:
        raise ValidationError(f"Value '{value}' not a valid unit.")

    value = transform_unit(value, raw_data_model, 'unit')['unit']

    error = base_validators.is_in_lookup_table_soft(
        value,
        raw_data_model,
        lookup_tables.sap.engines.SAP_ENGINES,
        'sap.engines.SAP_ENGINES',
    )
    if error:
        return {str(f"Validation failed for field 'unit' with: {error} for raw data '{raw_data_model._id}'")}


def is_one_of_soft(value: str, raw_data_model: RawDataRecord, values: set[str], field: str) -> set[str] | None:
    try:
        base_validators.is_one_of(value, raw_data_model, values)
    except ValidationError as error:
        return {str(f"Validation failed for field '{field}' with: {error} for raw data '{raw_data_model._id}'")}


def is_integer_soft(value, raw_data_model):
    try:
        base_validators.is_integer(value, raw_data_model)
    except ValidationError as error:
        return {str(error)}


def is_engine_generic_id_or_ignore(value: str | None, raw_data_model: RawDataRecord) -> None:
    """Ignore statistics which do not have an engine ('eng') generic id.

    Used for statistics without a unit, so only the engine status results are checked further.

    """
    if not (value or '').lower().startswith('eng'):
        raise IgnoranceError(f"GenericId '{value}' does not start with 'ENG'")


def is_stat_system_generic_id(value: str, raw_data_model: RawDataRecord) -> None:
    if value.startswith('eng') or value.isdecimal():
        return None
    raise ValidationError(f"EngineID '{value}' does not match the validation criteria.")
