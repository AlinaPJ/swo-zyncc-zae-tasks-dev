# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.version import processors, regexes

SECTIONS = [
    {
        'name': 'Database Version',
        'regex': regexes.SUBSECTION.format(section='VERSION'),
        'processor': partial(
            processors.process_csv_with_header,
            mappings=[
                (
                    oracle_db.VVersion,
                    {
                        'BANNER': 'banner',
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
        'name': 'Patches',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Database Patches',
                'regex': regexes.SECTION.format(section='PATCHES'),
                'report_upto_here': True,
                'valid_if': validators.only_one,
                'matchers': [
                    {
                        'name': 'Database Patches - Valid with rows',
                        'regex': regexes.SUBSECTION.format(section='PATCHES'),
                        'processor': partial(
                            processors.save_number_of_rows,
                            owner='SYS',
                            table_name='REGISTRY$HISTORY',
                        ),
                        'valid_if': all,
                        'matchers': [
                            {
                                'name': 'Database Patches',
                                'regex': regexes.SUBSECTION.format(section='PATCHES'),
                                'processor': partial(
                                    processors.process_nested_csv_with_header,
                                    mappings=[
                                        (
                                            oracle_db.RegistryHistory,
                                            {
                                                'ACTION_TIME': 'action_time',
                                                'ACTION': 'action',
                                                'NAMESPACE': 'namespace',
                                                'VERSION': 'version',
                                                'ID': 'id',
                                                'COMMENTS': 'comments',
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
                    {
                        'name': 'Database Patches - Valid with NO ROWS',
                        'regex': regexes.NO_ROWS,
                        'processor': partial(
                            processors.save_number_of_rows,
                            owner='SYS',
                            table_name='REGISTRY$HISTORY',
                        ),
                    },
                    {
                        'name': 'DATABASE PATCHES - Error 11',
                        'regex': regexes.ERROR11,
                    },
                    {
                        'name': 'DATABASE PATCHES - Error 12',
                        'regex': regexes.ERROR12,
                    },
                ],
            },
        ],
    },
]
