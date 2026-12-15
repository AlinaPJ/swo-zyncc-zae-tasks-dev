# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.v_option import processors, regexes

SECTIONS = [
    {
        'name': 'V Option',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'DATABASE OPTIONS',
                'regex': regexes.SECTION,
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.VOption,
                            {
                                'PARAMETER': 'parameter',
                                'VALUE': 'value',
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
