# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'USER_ID',
    'RESPONSIBILITY_ID',
    'RESPONSIBILITY_APPLICATION_ID',
    'SECURITY_GROUP_ID',
    'START_DATE',
    'END_DATE',
    'CREATED_BY',
    'CREATION_DATE',
    'LAST_UPDATED_BY',
    'LAST_UPDATE_DATE',
    'LAST_UPDATE_LOGIN',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.FndUserRespGroupsAll,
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
        'name': 'FndUserRespGroupsAll content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - FndUserRespGroupsAll content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - FndUserRespGroupsAll content',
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
