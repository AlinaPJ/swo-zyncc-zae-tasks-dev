# %%
from contextlib import suppress
from datetime import UTC, datetime

from zae_data_models import Record, sap

from taskrunner.graphdb import db
from taskrunner.task_utils.utils import registered_lru_cache

from transformations import base_transformers, base_validators, lookup_tables, utils


def transform_system_configuration(value, raw_data_model):
    system_configuration = utils.get_from_same_evidence_set(raw_data_model, sap.SystemConfiguration)[0]
    return {
        'id': system_configuration.sap_system_id,
        'number': system_configuration.system_number,
    }


def transform_date(value, raw_data_model, field_name):
    try:
        date = base_validators.parse_datetime(value) if value else None
    except ValueError:
        date = None

    return {field_name: date}


def transform_low_search_range(value, raw_data_model, field_name):
    if value and '*' in value:
        value_prefix = value.partition('*')[0]
        if value_prefix:
            transactions = [
                result
                for key, result in lookup_tables.sap.transactions.TSTC_ECC.items()
                if key.startswith(value_prefix)
            ]
        else:
            transactions = list(lookup_tables.sap.transactions.TSTC_ECC.values())
        return {field_name: transactions}
    else:
        value = base_transformers.lookup(
            value,
            raw_data_model,
            table=lookup_tables.sap.transactions.TSTC_ECC,
            allow_none=True,
        )
        return {field_name: [value]}


def get_client_based_on_part(value, raw_data_model, field_name='name'):
    client_data = utils.get_from_same_evidence_set(raw_data_model, sap.ClientData)
    client_id = next((client.client_id for client in client_data if client.part_id == value and client.client_id), None)
    return base_transformers.noop(client_id, raw_data_model, field_name=field_name)


@registered_lru_cache
def get_oldest_sap_measurement_date():
    """Retrieve the oldest SAP measurement date according to available MeasurementInformation.

    Get the oldest SAP measurement date across the entire runset.
    This should be used as reference date when comparing other dates in the data.

    """
    measurements = db.filter_iter(sap.MeasurementInformation, measurement_date__ne=None)

    dates = []
    for measurement in measurements:
        with suppress(ValueError):
            dates.append(base_validators.parse_datetime(measurement.measurement_date))

    return min(dates, default=datetime.now(UTC))


def make_integer_soft(value, raw_data_model, field_name):
    try:
        return base_transformers.make_integer(value, raw_data_model, field_name=field_name, allow_none=True)
    except ValueError:
        return {field_name: None}


def transform_unit(value: str, raw_data_model: Record, field_name: str) -> dict[str, str]:
    if value.isdecimal():
        return {field_name: value.lstrip('0')}
    return {field_name: value[4:].lstrip('0')}


def transform_stat_system_generic_id(value: str, raw_data_model: Record, field_name: str) -> dict[str, str]:
    # 'eng' is an identifier for engines in SAP measurements input data
    # If the engs format of data is present we want to normalize the field and end up with a
    # max 4 digits integer that is going to be present at the end of the string.
    return {field_name: value[-4:].lstrip('0')}
