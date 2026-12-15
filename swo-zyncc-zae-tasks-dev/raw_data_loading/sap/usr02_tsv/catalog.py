# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'Fieldnames': {
        'BNAME': 'user_name',
        'CLASS': 'user_group',
        'ERDAT': 'creation_date_of_user_master',
        'ERDAT(DDMMYYYY)': 'creation_date_of_user_master',
        'GLTGB': 'valid_to',
        'GLTGB(DDMMYYYY)': 'valid_to',
        'GLTGV': 'valid_from',
        'MANDT': 'client_name',
        'TRDAT': 'last_logon_date',
        'TRDAT(DDMMYYYY)': 'last_logon_date',
        'UFLAG': 'user_lock_status',
        'USTYP': 'user_type',
    },
    'English': {
        'Client Name': 'client_name',
        'Creation Date of User Master': 'creation_date_of_user_master',
        'Last Logon Date': 'last_logon_date',
        'User Group': 'user_group',
        'User Lock Status': 'user_lock_status',
        'User Name': 'user_name',
        'User Type': 'user_type',
        'Valid To': 'valid_to',
        'Valid from': 'valid_from',
    },
    'German': {
        'Anlegedatum des Benutzerstamms': 'creation_date_of_user_master',
        'Benutzername': 'user_name',
        'Benutzertyp': 'user_type',
        'Gültig bis': 'valid_to',
        'Gültig von': 'valid_from',
        'Letzes Login-Datum': 'last_logon_date',
        'Status der Benutzersperre': 'user_lock_status',
    },
}


FIELDS_TO_IGNORE = [
    '',
    'ACCNT',
    'ANAME',
    'BCDA1',
    'BCDA2',
    'BCDA3',
    'BCDA4',
    'BCDA5',
    'BCODE',
    'CODV1',
    'CODV2',
    'CODV3',
    'CODV4',
    'CODV5',
    'CODVN',
    'LOCNT',
    'LTIME',
    'OCOD1',
    'OCOD2',
    'OCOD3',
    'OCOD4',
    'OCOD5',
    'PASSCODE',
    'PWDCHGDATE',
    'PWDHISTORY',
    'PWDINITIAL',
    'PWDLGNDATE',
    'PWDLOCKDATE',
    'PWDSALTEDHASH',
    'PWDSETDATE',
    'PWDSTATE',
    'RESERVED',
    'SECURITY_POLICY',
    'TZONE',
    'VERSN',
    'ZBVMASTER',
]


SECTIONS = [
    {
        'name': 'Usr02',
        'rows_to_skip': 3,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'processor': partial(
                    processors.process_tsv_data,
                    model_class=sap.Usr02,
                ),
                'mapping': mapping,
                'header': list(mapping.values()),
                'ignored_columns': FIELDS_TO_IGNORE,
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
