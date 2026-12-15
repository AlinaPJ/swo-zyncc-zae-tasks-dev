# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'TRKORR': 'request_task_id',
        'TRFUNCTION': 'request_type',
        'TRSTATUS': 'request_status',
        'TARSYSTEM': 'transport_target',
        'KORRDEV': 'request_category',
        'AS4USER': 'request_owner',
        'AS4DATE': 'request_date',
        'AS4DATE(DDMMYYYY)': 'request_date',
        'AS4TIME': 'request_time',
        'STRKORR': 'parent_request',
        'AS4TEXT': 'short_description',
    },
    'English': {
        'Request/Task': 'request_task_id',
        'Type': 'request_type',
        'Status': 'request_status',
        'Status of request/task': 'request_status',
        'Transport Target': 'transport_target',
        'Category': 'request_category',
        'Owner': 'request_owner',
        'Date': 'request_date',
        'Time': 'request_time',
        'Parent Request': 'parent_request',
        'Short Description': 'short_description',
    },
    'German': {
        'Auftrag/Aufgabe': 'request_task_id',
        'Typ': 'request_type',
        'Status des Auftrags/der Aufgabe': 'request_status',
        'Transportziel': 'transport_target',
        'Kategorie': 'request_category',
        'Inhaber': 'request_owner',
        'Datum': 'request_date',
        'Uhrzeit': 'request_time',
        'Übergeordneter Auftrag': 'parent_request',
        'Kurzbeschreibung': 'short_description',
    },
}


HEADER_ROWS = [
    [0],
    [3],
]


SECTIONS = [
    {
        'name': 'E070',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': header_rows,
                'mapping': mapping,
                'header': list(mapping.values()),
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.E070,
                ),
            }
            for localization, mapping in MAPPINGS.items()
            for header_rows in HEADER_ROWS
        ],
    },
]
