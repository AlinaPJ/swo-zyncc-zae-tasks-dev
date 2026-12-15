# %%
from functools import partial

from zae_data_models import hyperion

from transformations import base_transformers, base_validators, lookup_tables
from transformations.hyperion import loaders, transformers

TRANSFORMATIONS = [
    {
        'name': 'User Description from User Table',
        'model_class': hyperion.Provisioning,
        'filters': {
            'inheritance_information': None,
        },
        'validators': {
            'application_group': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.application_name.HYPERION,
                table_name='application_name.HYPERION',
            ),
        },
        'transformers': {
            'user_directory': transformers.process_user_directory,
            'role': partial(base_transformers.noop, field_name='role_name'),
            'application_group': partial(base_transformers.lookup, table=lookup_tables.application_name.HYPERION),
            'application_subgroup': partial(base_transformers.noop, field_name='client_application_name'),
        },
        'loader': loaders.load_provisioning_without_inheritance_info,
    },
    {
        'name': 'User Inheritance Information from Provisioning Table',
        'model_class': hyperion.Provisioning,
        'filters': {
            'inheritance_information__ne': None,
        },
        'validators': {
            'application_group': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.application_name.HYPERION,
                table_name='application_name.HYPERION',
            ),
        },
        'transformers': {
            'user_directory': transformers.process_user_directory,
            'role': partial(base_transformers.noop, field_name='role_name'),
            'application_group': partial(base_transformers.lookup, table=lookup_tables.application_name.HYPERION),
            'application_subgroup': partial(base_transformers.noop, field_name='client_application_name'),
            'inheritance_information': partial(base_transformers.noop, field_name='group_name'),
        },
        'loader': loaders.load_provisioning_with_inheritance_info,
    },
]
