# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import base_processors, validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'LOGIN_ID',
    'LOGIN_RESP_ID',
    'RESP_APPL_ID',
    'RESPONSIBILITY_ID',
    'START_TIME',
    'END_TIME',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.FndLoginResponsibilities,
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
        'name': 'FndLoginResponsibilities content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - FndLoginResponsibilities content',
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'Oracle LMS - FndLoginResponsibilities lines with entries',
                        'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                        'processor': partial(
                            processors.process_csv,
                            fieldnames=fieldnames,
                            mappings=MAPPINGS,
                        ),
                    },
                    {
                        'name': 'Row count for empty file',
                        'regex': regexes.ROW_COUNT_EMPTY_FILE,
                        'processor': base_processors.dummy_processor,
                    },
                ],
            },
            {
                'name': 'Oracle LMS - FndLoginResponsibilities content',
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'SWO - FndLoginResponsibilities lines with entries',
                        'regex': regexes.CONTENT_LINES_PLAIN_HEADER,
                        'processor': partial(
                            processors.process_csv,
                            fieldnames=fieldnames,
                            mappings=MAPPINGS,
                        ),
                    },
                    {
                        'name': 'Row count for empty file',
                        'regex': regexes.ROW_COUNT_EMPTY_FILE,
                        'processor': base_processors.dummy_processor,
                    },
                ],
            },
        ],
    },
]
