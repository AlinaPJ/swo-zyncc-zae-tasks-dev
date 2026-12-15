# %%
from functools import partial

from zae_data_models import hyperion

from raw_data_loading.hyperion_hss import processors
from raw_data_loading.hyperion_hss.hss_application import regexes

MAPPING = [
    (
        hyperion.SharedServices,
        {
            'application_name': 'application_name',
            'group_id': 'group_id',
            'group_provider': 'group_provider',
            'product_type': 'product_type',
            'project_name': 'project_name',
            'role_id': 'role_id',
            'user_id': 'user_id',
            'user_provider': 'user_provider',
        },
    ),
]

SECTIONS = [
    {
        'name': 'Hyperion HSS - Shared Services Applications',
        'regex': regexes.HSS_CONTENT,
        'processor': partial(
            processors.process_lines,
            mappings=MAPPING,
        ),
    },
]
