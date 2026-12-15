# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'mandatory': {
            'TRKORR': 'request_task_id',
            'TRFUNCTION': 'request_type',
            'TRSTATUS': 'request_status',
            'TARSYSTEM': 'transport_target',
            'KORRDEV': 'request_category',
            'AS4USER': 'request_owner',
            'AS4DATE': 'request_date',
            'AS4DATE(DDMMYYYY)': 'request_date',
            'AS4TIME': 'request_time',
            'AS4TEXT': 'short_description',
        },
        'optional': {
            'STRKORR': 'parent_request',
        },
    },
    'English': {
        'mandatory': {
            'Request/Task': 'request_task_id',
            'Type': 'request_type',
            'Status': 'request_status',
            'Status of request/task': 'request_status',
            'Transport Target': 'transport_target',
            'Category': 'request_category',
            'Owner': 'request_owner',
            'Date': 'request_date',
            'Time': 'request_time',
            'Short Description': 'short_description',
        },
        'optional': {
            'Parent Request': 'parent_request',
        },
    },
    'German': {
        'mandatory': {
            'Auftrag/Aufgabe': 'request_task_id',
            'Typ': 'request_type',
            'Status des Auftrags/der Aufgabe': 'request_status',
            'Transportziel': 'transport_target',
            'Kategorie': 'request_category',
            'Inhaber': 'request_owner',
            'Datum': 'request_date',
            'Uhrzeit': 'request_time',
            'Kurzbeschreibung': 'short_description',
        },
        'optional': {
            'Übergeordneter Auftrag': 'parent_request',
        },
    },
}


FIELDS_TO_IGNORE = [
    '',
    'Higher-Level Request',
]


SECTIONS = [
    {
        'name': 'E070',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'ignored_columns': FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.E070,
                ),
                'mapping': {**mapping['mandatory'], **mapping['optional']},
                'header': list(mapping['mandatory'].values()),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
