# %%
from functools import partial

from zae_data_models import ebs, oracle_db

from raw_data_loading import validators
from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'MENU_ID',
    'ENTRY_SEQUENCE',
    'PROMPT',
    'DESCRIPTION',
    'CREATION_DATE',
    'LAST_UPDATE_DATE',
    'SYSDATE',
]

MAPPINGS = [
    (
        ebs.FndMenuEntriesTl,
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
        'name': 'FndMenuEntriesTl content',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Oracle LMS - FndMenuEntriesTl content',
                'regex': regexes.CONTENT_LINES_SEPARATED_HEADER,
                'processor': partial(
                    processors.process_csv,
                    fieldnames=fieldnames,
                    mappings=MAPPINGS,
                ),
            },
            {
                'name': 'SWO - FndMenuEntriesTl content',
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
