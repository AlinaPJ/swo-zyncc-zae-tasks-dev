# %%
from raw_data_loading import base_processors, validators

SECTIONS = [
    {
        'name': 'E071 - optional',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'E071',
                'processor': base_processors.dummy_processor,
            },
        ],
    },
]
