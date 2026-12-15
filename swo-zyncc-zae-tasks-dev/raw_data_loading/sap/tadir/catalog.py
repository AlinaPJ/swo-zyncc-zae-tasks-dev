# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'AUTHOR': 'author',
        'COMPONENT': 'software_component',
        'CPROJECT': 'c_project',
        'DEVCLASS': 'package',
        'EDTFLAG': 'edit_flag',
        'GENFLAG': 'generation_flag',
        'KORRNUM': 'request_task',
        'MASTERLANG': 'master_language',
        'OBJ_NAME': 'object_name',
        'OBJECT': 'object_type',
        'OBJSTABLTY': 'object_stability',
        'PAKNOCHECK': 'package_exception_indicator',
        'PGMID': 'program_id',
        'SRCDEP': 'repair_flag',
        'SRCSYSTEM': 'source_system',
        'VERSID': 'version_id',
    },
    'German': {
        'Auftrag/Aufgabe (Release 3.0)': 'request_task',
        'Deployment-Ziel': 'object_stability',
        'Editierbar': 'edit_flag',
        'Generierungskennzeichen': 'generation_flag',
        'Interne Verwendung': 'c_project',
        'Objektname': 'object_name',
        'Objekttyp': 'object_type',
        'Originalsprache': 'master_language',
        'Originalsystem': 'source_system',
        'Paket': 'package',
        'Paketprüfungsausnahme': 'package_exception_indicator',
        'Programm-ID': 'program_id',
        'Reparaturkennzeichen': 'repair_flag',
        'Softwarekomponente': 'software_component',
        'Verantwortlicher für ein EU-Objekt': 'author',
        'Versionsnummer': 'version_id',
    },
}

FIELDS_TO_IGNORE = [
    '_5',
    'Anlegedatum',
    'CHECK_DATE',
    'CREATED_ON',
    'CRELEASE',
    'DELFLAG',
    'Objekt  bereits geloescht',
    'Prüfdatum',
    'Prüfkonfiguration',
    'R/3 Release',
    'Zu übersetzen in Entw.sprache',
]

SECTIONS = [
    {
        'name': 'Tadir',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': [0],
                'header': list(mapping.values()),
                'ignored_columns': FIELDS_TO_IGNORE,
                'mapping': mapping,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.Tadir,
                ),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
