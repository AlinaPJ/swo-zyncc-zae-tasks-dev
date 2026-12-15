# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'SESSION_ID',
    'USER_ID',
    'RESPONSIBILITY_ID',
    'FIRST_CONNECT',
    'LAST_CONNECT',
    'DISABLED_FLAG',
    'RESPONSIBILITY_APPLICATION_ID',
    'LOGIN_ID',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.IcxSessions,
        {field: field.lower() for field in fieldnames if field != 'SYSDATE'},
    ),
    (
        oracle_db.Dual,
        {
            'SYSDATE': 'sysdate',
        },
    ),
]

SECTIONS = [
    {
        'name': 'IcxSessions content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - IcxSessions content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - IcxSessions content',
                'regex': regexes.CONTENT_LINES_PLAIN_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
        ],
    },
]
