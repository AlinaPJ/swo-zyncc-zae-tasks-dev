# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading.sap import processors
from raw_data_loading.sap.usmm_user_classification_tsv import regexes

MAPPINGS = {
    'English': {
        'Cl.': 'client',
        'Classification Type Text': 'classification_type_text',
        'Classification Type': 'classification_type_text',
        'Client': 'client',
        'Contractual User Type ID': 'contractual_user_type_id',
        'Contractual User Type': 'contractual_user_type_text',
        'Last Logon Date': 'last_logon_date',
        'Role': 'role',
        'Technical User Type': 'technical_user_type',
        'Type of User Classification': 'classification_type_id',
        'User Master Maintenance: User Group': 'user_group',
        'User Name': 'user_name',
        'User group': 'user_group',
        'Valid To': 'valid_to_date',
        'Valid from': 'valid_from_date',
        'Valid through': 'valid_to_date',
    },
    'English v2': {
        'Cl.': 'client',
        'Class.Type': 'classification_type_id',
        'Client': 'client',
        'Contr. User Type': 'contractual_user_type_text',
        'Group': 'user_group',
        'ID': 'contractual_user_type_id',
        'Logon': 'last_logon_date',
        'Role': 'role',
        'Type Text': 'classification_type_text',
        'Type': 'technical_user_type',
        'User Name': 'user_name',
        'User group': 'user_group',
        'Valid To': 'valid_to_date',
        'Valid from': 'valid_from_date',
        'Valid through': 'valid_to_date',
    },
    'German': {
        'Art der Benutzerklassifizierung': 'classification_type_id',
        'Benutzergruppe': 'user_group',
        'Benutzername': 'user_name',
        'Benutzerstammpflege: Benutzergruppe': 'user_group',
        'Gültig bis': 'valid_to_date',
        'Gültig von': 'valid_from_date',
        'ID Vertraglicher Benutzertyp': 'contractual_user_type_id',
        'Klassifizierungsart': 'classification_type_id',
        'Letzes Login-Datum': 'last_logon_date',
        'Mandant': 'client',
        'Mdt': 'client',
        'Rolle': 'role',
        'Techn. Benutzertyp': 'technical_user_type',
        'Technischer Benutzertyp': 'technical_user_type',
        'Text Klassifizierungsart': 'classification_type_text',
        'Vertraglicher Benutzertyp': 'contractual_user_type_text',
    },
}


FIELDS_TO_IGNORE = [
    '',
    'Country Surcharge',
    'Developer',
    'First name',
    'Gesperrt',
    'ID Sonderversion',
    'Landeszuschlag',
    'Last name',
    'Locked',
    'Nachname',
    'Reference user',
    'Referenzbenutzer',
    'Sonderversion',
    'Special Version ID',
    'Special version',
    'Status',
    'Text Benutzertyp',
    'Text',
    'User Type Text',
    'Vorname',
]


SECTIONS = [
    {
        'name': localization,
        'regex': regexes.PASSTHROUGH,
        'processor': partial(
            processors.process_tsv_data_from_txt,
            model=sap.UserClassification,
            mapping=mapping,
            ignored_columns=FIELDS_TO_IGNORE,
            decoder='utf16',
        ),
    }
    for localization, mapping in MAPPINGS.items()
]
