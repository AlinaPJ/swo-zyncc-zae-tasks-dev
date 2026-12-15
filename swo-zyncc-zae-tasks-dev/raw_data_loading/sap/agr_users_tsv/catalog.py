# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'AGR_NAME': 'role',
        'MANDT': 'client_id',
        'TO_DAT': 'end_date',
        'TO_DAT(DDMMYYYY)': 'end_date',
        'UNAME': 'user_name',
    },
    'German': {
        'Benutzername': 'user_name',
        'Enddatum': 'end_date',
        'Rolle': 'role',
    },
}


FIELDS_TO_IGNORE = [
    '',
    'CHANGE_DAT',
    'CHANGE_TIM',
    'CHANGE_TST',
    'COL_FLAG',
    'EXCLUDE',
    'FROM_DAT',
    'ORG_FLAG',
]


SECTIONS = [
    {
        'name': 'Agr_users',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'ignored_columns': FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.AgrUsers,
                ),
                'mapping': mapping,
                'header': list(mapping.values()),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
