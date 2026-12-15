from functools import partial

from zae_data_models import lansweeper

from raw_data_loading import validators
from raw_data_loading.lansweeper import processors

MODEL_CLASS = lansweeper.AdUsers
MAPPING = {
    'Source': 'source',
    'User Name': 'user_name',
    'Count in Review': 'count_in_review',
    'Type User': 'type_user',
    'OU': 'ou',
    'AD Container': 'ad_container',
    'Domain': 'domain',
    'DisplayName': 'display_name',
    'Firstname': 'first_name',
    'Lastname': 'last_name',
    'Fullname': 'full_name',
    'Days Since Last Activity': 'days_since_last_activity',
    'LastLogon': 'last_logon',
    'WhenCreated': 'when_created',
    'PasswordLastSet': 'password_last_set',
    'AD Age of Record (Days)': 'ad_age_of_records_days',
    'AccountStatus': 'account_status',
}

CUSTOM_FIELDS_TO_IGNORE = []

SECTIONS = [
    {
        'name': 'AD Users',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': sheet_name,
                'sheet_name': sheet_name,
                'header_rows': [0],
                'header': [],
                'report_upto_here': True,
                'mapping': MAPPING,
                'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_csv_data,
                    model_class=MODEL_CLASS,
                ),
            }
            for sheet_name in ['AD Users', 'AD_Users']
        ],
    },
]
