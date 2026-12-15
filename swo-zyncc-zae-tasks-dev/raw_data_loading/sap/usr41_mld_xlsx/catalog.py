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
    'English': {
        'Cl.': 'mandt',
        'User Name': 'user_name',
        'Calyr': 'cal_year',
        'Counter.1': 'peak',
        'Counter': 'counter',
        'Modification date': 'first_modification_date',
        'Modification time': 'first_modification_time',
        'Modification date.1': 'last_modification_date',
        'Modification time.1': 'last_modification_time',
        'Modification date.2': 'peak_modification_date',
        'Modification time.2': 'peak_modification_time',
    },
    'German': {
        'Benutzername': 'user_name',
        'Kalenderjahr': 'cal_year',
        'Zähler': 'peak',
        'Zähler.1': 'counter',
        'Modifikationsdatum': 'first_modification_date',
        'Modifikationszeit': 'first_modification_time',
        'Modifikationsdatum.1': 'last_modification_date',
        'Modifikationszeit.1': 'last_modification_time',
        'Modifikationsdatum.2': 'peak_modification_date',
        'Modifikationszeit.2': 'peak_modification_time',
    },
    'Spanish': {
        'Md.': 'mandt',
        'Usuario': 'user_name',
        'Año natural': 'cal_year',
        'Contador': 'peak',
        'Contador.1': 'counter',
        'Fecha modificación': 'first_modification_date',
        'Hora modificación': 'first_modification_time',
        'Fecha modificación.1': 'last_modification_date',
        'Hora modificación.1': 'last_modification_time',
        'Fecha modificación.2': 'peak_modification_date',
        'Hora modificación.2': 'peak_modification_time',
    },
}


HEADER_ROWS = [
    [0],
    [3],
]


SECTIONS = [
    {
        'name': 'Usr41_mld',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': header_rows,
                'header': list(mapping.values()),
                'mapping': mapping,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.Usr41Mld,
                ),
            }
            for localization, mapping in MAPPINGS.items()
            for header_rows in HEADER_ROWS
        ],
    },
]
