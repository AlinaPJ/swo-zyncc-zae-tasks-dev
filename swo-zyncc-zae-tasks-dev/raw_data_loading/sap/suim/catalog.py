# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'English': {
        'User name': 'user_name',
        'Full Name': 'full_name',
        'User group': 'user_group',
        'Account number': 'account_number',
        'Locked': 'locked',
        'Reason for User Lock': 'reason_for_lock',
        'Valid From': 'valid_from',
        'Valid To': 'valid_to',
        'User Type': 'user_type',
        'Reference user': 'reference_user',
        'Security Policy': 'security_policy',
    },
    'German': {
        'Benutzername': 'user_name',
        'Vollständiger Name': 'full_name',
        'Ben. Gruppe': 'user_group',
        'Abrechnungsnummer': 'account_number',
        'Gesperrt': 'locked',
        'Grund der Benutzersperre': 'reason_for_lock',
        'Gültig von': 'valid_from',
        'Gültig bis': 'valid_to',
        'Benutzertyp': 'user_type',
        'Referenzbenutzer': 'reference_user',
        'Sicherheitsrichtlinie': 'security_policy',
    },
}


SECTIONS = [
    {
        'name': 'Suim',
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
                    model_class=sap.Suim,
                ),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
