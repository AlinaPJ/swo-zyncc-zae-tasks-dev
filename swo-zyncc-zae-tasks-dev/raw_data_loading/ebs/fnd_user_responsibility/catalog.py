# %%
from raw_data_loading import base_processors
from raw_data_loading.ebs import regexes

SECTIONS = [
    {
        'name': 'FndUserResponsibility expected error',
        'regex': regexes.ERROR,
        'processor': base_processors.dummy_processor,
    },
]
