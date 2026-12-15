# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames_oracle_lms = [
    'USER_ID',
    'USER_NAME',
    '',  # no column header in collection script
    'EMAIL_ADDRESS',
    'START_DATE',
    'END_DATE',
    'LAST_LOGON_DATE',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'EMPLOYEE_ID',
    'CUSTOMER_ID',
    'SUPPLIER_ID',
    'SYSDATE',
]


fieldnames_swo = [
    'USER_ID',
    'USER_NAME',
    'EMAIL_ADDRESS',
    'START_DATE',
    'END_DATE',
    'LAST_LOGON_DATE',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'EMPLOYEE_ID',
    'CUSTOMER_ID',
    'SUPPLIER_ID',
    'SYSDATE',
]


SECTIONS = [
    {
        'name': 'FndUser content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - FndUser content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames_oracle_lms,
                    mappings=[
                        (
                            ebs.FndUser,
                            {field: field.lower() for field in fieldnames_oracle_lms if field not in ['', 'SYSDATE']},
                        ),
                        (
                            oracle_db.Dual,
                            {
                                'SYSDATE': 'sysdate',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'SWO - FndUser content',
                'regex': regexes.CONTENT_LINES_PLAIN_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames_swo,
                    mappings=[
                        (
                            ebs.FndUser,
                            {field: field.lower() for field in fieldnames_swo if field != 'SYSDATE'},
                        ),
                        (
                            oracle_db.Dual,
                            {
                                'SYSDATE': 'sysdate',
                            },
                        ),
                    ],
                ),
            },
        ],
    },
]
