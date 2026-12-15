# %%
from transformations import base_validators


def is_date(value, raw_data_model, allow_none):
    if value == '':
        return None
    else:
        base_validators.is_date(value, raw_data_model, allow_none=allow_none)
