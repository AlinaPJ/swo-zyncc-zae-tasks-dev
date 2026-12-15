# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'MANDT': 'client',
        'AGR_NAME': 'role',
        'COUNTER': 'number_of_records',
        'OBJECT': 'gtin_value',
        'AUTH': 'sql_authority_flag',
        'VARIANT': 'process_variant',
        'FIELD': 'field_name',
        'LOW': 'low_search_range',
        'HIGH': 'high_search_range',
        'MODIFIED': 'date_of_last_modification',
        'DELETED': 'reporting_checkbox',
        'COPIED': 'copied_flag',
        'NEU': 'new_description',
        'NODE': 'node',
        '  NODE': 'node',
    },
    'German': {
        'Rolle': 'role',
        'ID': 'number_of_records',
        'Berecht.objekt': 'gtin_value',
        'Benutzerstammpflege: Berechtigungsname': 'sql_authority_flag',
        'Variante': 'process_variant',
        'Feldname': 'field_name',
        'Berechtigungswert': 'low_search_range',
        'Berechtigungswert.1': 'high_search_range',
        'Status des Objektes': 'date_of_last_modification',
        'Kennzeichen, ob Objekt gelöscht': 'reporting_checkbox',
        'Kennzeichen, ob Objekt kopiert': 'copied_flag',
        'Kennzeichen, ob Objekt neu ist': 'new_description',
        'Id': 'node',
    },
}


FIELDS_TO_IGNORE = [
    '',
]


SECTIONS = [
    {
        'name': 'Agr1251',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'ignored_columns': FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.Agr1251,
                ),
                'mapping': mapping,
                'header': list(mapping.values()),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
