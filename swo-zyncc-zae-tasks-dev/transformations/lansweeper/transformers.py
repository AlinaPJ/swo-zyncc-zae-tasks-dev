# %%
from transformations import base_transformers, lookup_tables
from transformations.exceptions import TransformerError
from transformations.utils import get_shared_values_in_same_evidence_set


def threads_per_core(value, raw_data_model, cores_field):
    if value is not None and getattr(raw_data_model, cores_field, None) is not None:
        threads_per_core = int(value) / int(getattr(raw_data_model, cores_field))
        if threads_per_core.is_integer():
            return {'threads_per_core': int(threads_per_core)}
    return {}


def combined_version_edition_lookup(value, raw_data_model):
    if not value:
        combined_value = ' '.join(['sql server', raw_data_model.sql_edition])
    else:
        combined_value = ' '.join([value, raw_data_model.sql_edition])
    return base_transformers.lookup(combined_value, raw_data_model, table=lookup_tables.database.SOFTWARE_COMPONENTS)


def set_lansweeper_reliability(value, raw_data_model, table, field_name):
    if not raw_data_model.count_in_review:
        return base_transformers.lookup_datetime_range_table(value, raw_data_model, table, field_name)
    elif raw_data_model.count_in_review.startswith('Yes, 00-30 days'):
        return {field_name: 85}
    elif raw_data_model.count_in_review.startswith('Yes, 31-60 days'):
        return {field_name: 84}
    elif raw_data_model.count_in_review.startswith('Yes, 61-90 days'):
        return {field_name: 83}
    elif raw_data_model.count_in_review.startswith('Yes'):
        return {field_name: 80}
    elif raw_data_model.count_in_review.startswith('No'):
        return {field_name: 5}
    else:
        raise TransformerError(f"Value '{raw_data_model.count_in_review}' is not expected for count_in_review.")


def parse_ip_address(value, raw_data_model, attempt_reconstruction: bool = False):
    if value is None:
        return {}

    if value in get_shared_values_in_same_evidence_set(raw_data_model, 'ip_address'):
        return {}
    else:
        if attempt_reconstruction:
            result = base_transformers.reconstruct_ip_address(value, raw_data_model, field_name='ip_address')
            if result:
                return result
        return base_transformers.noop(value, raw_data_model, field_name='ip_address')
