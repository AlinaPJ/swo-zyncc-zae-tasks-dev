# %%
from functools import partial

from zae_data_models import hyperion

from raw_data_loading.hyperion_hss import processors
from raw_data_loading.hyperion_hss.users import regexes

MAPPING = [
    (
        hyperion.Users,
        {
            'active': 'active',
            'description': 'description',
            'email': 'email',
            'first_name': 'first_name',
            'id': 'id',
            'internal_id': 'internal_id',
            'last_name': 'last_name',
            'login_name': 'login_name',
            'password': 'password',
            'provider': 'provider',
        },
    ),
]

SECTIONS = [
    {
        'name': 'Hyperion HSS - Users',
        'regex': regexes.USER_CONTENT,
        'processor': partial(
            processors.process_lines,
            mappings=MAPPING,
        ),
    },
]
