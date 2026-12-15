# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.oraproducts import processors, regexes

SECTIONS = [
    {
        'name': 'Oraproducts',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'GREPEBS',
                'regex': regexes.GREPEBS_SECTION,
                'processor': partial(
                    processors.process_grepebs_section,
                    model=oracle_db.DbaObjects,
                    mapping={
                        1: 'owner',
                        2: 'object_name',
                        3: 'object_type',
                        4: 'created',
                        5: 'last_ddl_time',
                    },
                ),
            },
        ],
    },
]
