# %%
from contextlib import suppress
from datetime import UTC, datetime

from zae_data_models import oracle_db

from taskrunner.graphdb import db
from taskrunner.task_utils.utils import registered_lru_cache

from shared import raw_paths
from transformations import base_transformers, base_validators

path_to_evidence_type = raw_paths.RawDataModel.to_evidence_type


def make_uppercase(value, raw_data_model, field_name, allow_none=False):
    """Transform the value to upper case."""
    if allow_none and value is None:
        return base_transformers.noop(value, raw_data_model, field_name)

    return {field_name: value.upper()}


def transform_date(value, raw_data_model, field_name):
    try:
        date = base_validators.parse_datetime(value) if value else None
    except ValueError:
        date = None

    return {field_name: date}


@registered_lru_cache
def get_oldest_ebs_collection_date():
    """Retrieve the oldest EBS collection date according to available Dual objects from EBS evidence.

    Get the oldest EBS collection date across the entire runset.
    This should be used as reference date when comparing other dates in the data.

    """
    dual_objects = db.filter_iter(
        oracle_db.Dual,
        sysdate__ne=None,
        **{path_to_evidence_type: 'ebs'},
    )

    dates = []
    for dual_object in dual_objects:
        with suppress(ValueError):
            dates.append(base_validators.parse_datetime(dual_object.sysdate))

    return min(dates, default=datetime.now(UTC))
