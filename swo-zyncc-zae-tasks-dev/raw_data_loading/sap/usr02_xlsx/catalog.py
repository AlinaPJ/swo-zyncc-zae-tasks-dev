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
        'Cl.': 'client_name',
        'Client Name': 'client_name',
        'Creation Date of User Master': 'creation_date_of_user_master',
        'Last Logon Date': 'last_logon_date',
        'User Group': 'user_group',
        'User Lock Status': 'user_lock_status',
        'User Master Maintenance: User Group': 'user_group',
        'User Name': 'user_name',
        'User Type': 'user_type',
        'Valid from': 'valid_from',
        'Valid To': 'valid_to',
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


HEADER_ROWS = [
    [0],
    [3],
]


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
    'Password',
    'Account number',
    'Date: Password Reset by Administrator',
    'Password Hash Value (SHA1, 160 Bit)',
    'Password Hash Val',
    'External Password History(USRPWDHISTORY)',
    'Password.4',
    'Time Zone',
    'Date: Password Lock',
    'CUA Control Information',
    'Last Logon Time',
    'Password.5',
    'Password.1',
    'Password Change Status',
    'Password Code Version (New)',
    'Password.2',
    'Number of failed logon attempts',
    'Password.3',
    'CUA User Template',
    'Indicator: Password Is Initial',
    'Creator of User Master Record',
    'Date of Last Password Change.5',
    'Date of Last Password Logon',
    'Date of Last Password Change.4',
    'Date of Last Password Change.2',
    'Security Policy',
    'Date of Last Password Change.3',
    'Date of Last Password Change',
    'Password Code Vers..4',
    'Date of Last Password Change.1',
    'Password Code Vers..2',
    'Password Code Vers.',
    'Password Code Vers..3',
    'Password Code Vers..1',
]


SECTIONS = [
    {
        'name': 'Usr02',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': header_rows,
                'ignored_columns': FIELDS_TO_IGNORE,
                'mapping': mapping,
                'header': [
                    'user_name',
                    'valid_from',
                    'valid_to',
                    'user_type',
                    'creation_date_of_user_master',
                    'last_logon_date',
                ],
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.Usr02,
                ),
            }
            for localization, mapping in MAPPINGS.items()
            for header_rows in HEADER_ROWS
        ],
    },
]
