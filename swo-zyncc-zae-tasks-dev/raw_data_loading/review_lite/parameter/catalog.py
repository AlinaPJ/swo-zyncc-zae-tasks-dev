# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.parameter import processors, regexes

SECTIONS = [
    {
        'name': 'Parameter',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Database Parameter',
                'regex': regexes.SECTION,
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.VParameter,
                            {
                                'NAME': 'name',
                                'VALUE': 'value',
                                'ISDEFAULT': 'isdefault',
                                'DESCRIPTION': 'description',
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
