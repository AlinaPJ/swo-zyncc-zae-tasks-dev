# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap import processors

MAPPINGS = {
    'English': {
        'cl.': 'client',
        'classification type text': 'classification_type_text',
        'classification type': 'classification_type_text',
        'client': 'client',
        'contractual user type id': 'contractual_user_type_id',
        'contractual user type': 'contractual_user_type_text',
        'last logon date': 'last_logon_date',
        'role': 'role',
        'technical user type': 'technical_user_type',
        'type of user classification': 'classification_type_id',
        'user group': 'user_group',
        'user master maintenance: user group': 'user_group',
        'user name': 'user_name',
        'valid from': 'valid_from_date',
        'valid through': 'valid_to_date',
        'valid to': 'valid_to_date',
    },
    'German': {
        'art der benutzerklassifizierung': 'classification_type_id',
        'benutzername': 'user_name',
        'benutzerstammpflege: benutzergruppe': 'user_group',
        'gültig bis': 'valid_to_date',
        'gültig von': 'valid_from_date',
        'id vertraglicher benutzertyp': 'contractual_user_type_id',
        'letzes login-datum': 'last_logon_date',
        'mandant': 'client',
        'mdt': 'client',
        'rolle': 'role',
        'text klassifizierungsart': 'classification_type_text',
        'vertraglicher benutzertyp': 'contractual_user_type_text',
        'techn. benutzertyp': 'technical_user_type',
        'technischer benutzertyp': 'technical_user_type',
        'klassifizierungsart': 'classification_type_id',
        'benutzergruppe': 'user_group',
    },
}


FIELDS_TO_IGNORE = [
    '',
    'country surcharge',
    'developer',
    'first name',
    'gesperrt',
    'id sonderversion',
    'landeszuschlag',
    'last name',
    'locked',
    'nachname',
    'reference user',
    'referenzbenutzer',
    'sonderversion',
    'special version id',
    'special version',
    'status',
    'text benutzertyp',
    'user type text',
    'vorname',
]


SECTIONS = [
    {
        'name': 'Usmm user classification',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': [0],
                'header': list(mapping.values()),
                'ignored_columns': FIELDS_TO_IGNORE,
                'lower_case_header': True,
                'mapping': mapping,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.UserClassification,
                ),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
