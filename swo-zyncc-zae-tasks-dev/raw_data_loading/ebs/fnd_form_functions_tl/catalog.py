# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'LANGUAGE',
    'FUNCTION_ID',
    'USER_FUNCTION_NAME',
    'CREATION_DATE',
    'CREATED_BY',
    'LAST_UPDATE_DATE',
    'LAST_UPDATED_BY',
    'LAST_UPDATE_LOGIN',
    'DESCRIPTION',
    'SOURCE_LANG',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.FndFormFunctionsTl,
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
        'name': 'FndFormFunctions content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - FndFormFunctions content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - FndFormFunctions content',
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
