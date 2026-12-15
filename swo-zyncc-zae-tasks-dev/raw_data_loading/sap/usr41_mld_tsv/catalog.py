# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'MANDT': 'mandt',
        'BNAME': 'user_name',
        'CAL_YEAR': 'cal_year',
        'PEAK': 'peak',
        'COUNTER': 'counter',
        'FIRST_DATE': 'first_modification_date',
        'FIRST_TIME': 'first_modification_time',
        'LAST_DATE': 'last_modification_date',
        'LAST_TIME': 'last_modification_time',
        'PEAK_DATE': 'peak_modification_date',
        'PEAK_TIME': 'peak_modification_time',
    },
}


SECTIONS = [
    {
        'name': 'Usr41_mld',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.Usr41Mld,
                ),
                'mapping': mapping,
                'header': list(mapping.values()),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
