# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'ROLE_NAME',
    'USER_NAME',
    'RELATIONSHIP_ID',
    'ASSIGNING_ROLE',
    'START_DATE',
    'END_DATE',
    'CREATED_BY',
    'CREATION_DATE',
    'LAST_UPDATED_BY',
    'LAST_UPDATE_DATE',
    'LAST_UPDATE_LOGIN',
    'USER_START_DATE',
    'ROLE_START_DATE',
    'ASSIGNING_ROLE_START_DATE',
    'USER_END_DATE',
    'ROLE_END_DATE',
    'ASSIGNING_ROLE_END_DATE',
    'PARTITION_ID',
    'EFFECTIVE_START_DATE',
    'EFFECTIVE_END_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.WfUserRoleAssignments,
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
        'name': 'WfUserRoleAssignments content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - WfUserRoleAssignments content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - WfUserRoleAssignments content',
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
