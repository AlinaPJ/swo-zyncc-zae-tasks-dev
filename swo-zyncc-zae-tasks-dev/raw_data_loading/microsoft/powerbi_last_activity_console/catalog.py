# %%
from raw_data_loading import base_processors

SECTIONS = [
    {
        'name': 'M365 PowerBI Last Activity Console dummy',
        'regex': r'(?P<content>[\w\W]+)',
        'processor': base_processors.dummy_processor,
    },
]
