# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'UNAME': 'user_name',
        'ACCESSKEY': 'access_key',
    },
    'English': {
        'User Name': 'user_name',
        'Char20': 'access_key',
    },
    'German': {
        'Benutzername': 'user_name',
    },
}


HEADER_ROWS = [
    [0],
    [3],
]


SECTIONS = [
    {
        'name': 'Devaccess',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': header_row,
                'header': ['user_name'],
                'mapping': mapping,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.Devaccess,
                ),
            }
            for localization, mapping in MAPPINGS.items()
            for header_row in HEADER_ROWS
        ],
    },
]
