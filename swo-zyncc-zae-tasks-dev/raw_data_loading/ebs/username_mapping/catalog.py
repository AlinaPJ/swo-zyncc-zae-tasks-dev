# %%
from functools import partial

from zae_data_models import ebs

from raw_data_loading.ebs import processors, regexes

fieldnames = [
    'USER_NAME',
    'USER_NAME_ENCRYPTED',
]


SECTIONS = [
    {
        'name': 'UsernameMapping content',
        'regex': regexes.CONTENT_LINES_PLAIN_HEADER,
        'processor': partial(
            processors.process_csv,
            fieldnames=fieldnames,
            mappings=[
                (
                    ebs.UsernameMapping,
                    {field: field.lower() for field in fieldnames},
                ),
            ],
        ),
    },
]
