# %%
from functools import partial

from zae_data_models import hyperion

from raw_data_loading.hyperion_hss import processors
from raw_data_loading.hyperion_hss.roles import regexes

MAPPING = [
    (
        hyperion.Roles,
        {
            'description': 'description',
            'id': 'id',
            'internal_id': 'internal_id',
            'name': 'name',
            'product_type': 'product_type',
        },
    ),
]

SECTIONS = [
    {
        'name': 'Hyperion HSS - Roles',
        'regex': regexes.ROLES_CONTENT,
        'processor': partial(
            processors.process_lines,
            mappings=MAPPING,
        ),
    },
]
