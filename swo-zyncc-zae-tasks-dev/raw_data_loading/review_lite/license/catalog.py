# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.license import processors, regexes

SECTIONS = [
    {
        'name': 'License',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'License Information',
                'regex': regexes.SECTION.format(section='INFORMATION'),
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.VLicense,
                            {
                                'SESSIONS_MAX': 'sessions_max',
                                'SESSIONS_WARNING': 'sessions_warning',
                                'SESSIONS_CURRENT': 'sessions_current',
                                'SESSIONS_HIGHWATER': 'sessions_highwater',
                                'USERS_MAX': 'users_max',
                            },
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
