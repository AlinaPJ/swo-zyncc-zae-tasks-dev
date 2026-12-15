# %%
from functools import partial

from zae_data_models import hyperion

from raw_data_loading.hyperion_hss import processors
from raw_data_loading.hyperion_hss.groups import regexes

GROUP_MAPPING = [
    (
        hyperion.Group,
        {
            'description': 'description',
            'id': 'id',
            'internal_id': 'internal_id',
            'name': 'name',
            'provider': 'provider',
        },
    ),
]

GROUP_CHILDREN_MAPPING = [
    (
        hyperion.GroupChildren,
        {
            'group_id': 'group_id',
            'group_provider': 'group_provider',
            'id': 'id',
            'user_id': 'user_id',
            'user_provider': 'user_provider',
        },
    ),
]

SECTIONS = [
    {
        'name': 'Hyperion HSS - Group',
        'regex': regexes.GROUP_CONTENT,
        'processor': partial(
            processors.process_lines,
            mappings=GROUP_MAPPING,
        ),
    },
    {
        'name': 'Hyperion HSS - Group Children',
        'regex': regexes.GROUP_CHILDREN_CONTENT,
        'processor': partial(
            processors.process_group_children,
            mappings=GROUP_CHILDREN_MAPPING,
        ),
    },
]
