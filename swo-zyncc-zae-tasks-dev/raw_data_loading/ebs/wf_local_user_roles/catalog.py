# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'ROLE_NAME',
    'USER_NAME',
    'USER_ORIG_SYSTEM',
    'USER_ORIG_SYSTEM_ID',
    'ROLE_ORIG_SYSTEM',
    'ROLE_ORIG_SYSTEM_ID',
    'START_DATE',
    'EXPIRATION_DATE',
    'SECURITY_GROUP_ID',
    'PARTITION_ID',
    'ASSIGNMENT_TYPE',
    'CREATED_BY',
    'CREATION_DATE',
    'LAST_UPDATED_BY',
    'LAST_UPDATE_DATE',
    'LAST_UPDATE_LOGIN',
    'OWNER_TAG',
    'PARENT_ORIG_SYSTEM',
    'PARENT_ORIG_SYSTEM_ID',
    'ROLE_END_DATE',
    'ROLE_START_DATE',
    'USER_END_DATE',
    'USER_START_DATE',
    'EFFECTIVE_START_DATE',
    'EFFECTIVE_END_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.WfLocalUserRoles,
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
        'name': 'WfLocalUserRoles content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - WfLocalUserRoles content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - WfLocalUserRoles content',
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
