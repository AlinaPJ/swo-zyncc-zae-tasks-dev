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
        'Rolle': 'role',
        'Benutzername': 'user_name',
        'Enddatum': 'end_date',
    },
}


SECTIONS = [
    {
        'name': 'Agr_users',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': [0],
                'header': list(mapping.values()),
                'mapping': mapping,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.AgrUsers,
                ),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
