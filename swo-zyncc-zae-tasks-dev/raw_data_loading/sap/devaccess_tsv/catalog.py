# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'mandatory': {
            'UNAME': 'user_name',
        },
        'optional': {
            'ACCESSKEY': 'access_key',
        },
    },
    'English': {
        'mandatory': {
            'User Name': 'user_name',
        },
        'optional': {
            'Char20': 'access_key',
        },
    },
    'German': {
        'mandatory': {
            'Benutzername': 'user_name',
        },
    },
}


FIELDS_TO_IGNORE = [
    '',
]


SECTIONS = [
    {
        'name': 'Devaccess',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'ignored_columns': FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.Devaccess,
                ),
                'mapping': {**mapping['mandatory'], **mapping.get('optional', {})},
                'header': list(mapping['mandatory'].values()),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
