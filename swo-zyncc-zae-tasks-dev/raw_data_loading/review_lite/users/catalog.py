# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.users import processors, regexes

SECTIONS = [
    {
        'name': 'Users Created',
        'report_upto_here': True,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'Users Created - Valid',
                'regex': regexes.SUBSECTION,
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.DbaUsers,
                            {
                                'USERNAME': 'username',
                                'USER_ID': 'user_id',
                                'DEFAULT_TABLESPACE': 'default_tablespace',
                                'TEMPORARY_TABLESPACE': 'temporary_tablespace',
                                'CREATED': 'created',
                                'PROFILE': 'profile',
                                'EXPIRY_DATE': 'expiry_date',
                                'ACCOUNT_STATUS': 'account_status',
                                'COMMON': 'common',
                                'LAST_LOGIN': 'last_login',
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
            {
                'name': 'Users Created - Error 11',
                'regex': regexes.ERROR11,
            },
            {
                'name': 'Users Created - Error 12',
                'regex': regexes.ERROR12,
            },
        ],
    },
]
