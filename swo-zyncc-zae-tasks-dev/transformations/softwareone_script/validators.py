# %%

from transformations import base_validators, lookup_tables
from transformations.softwareone_script import transformers


def is_in_lookup_version_info(value, raw_data_model):
    value = transformers.clean_version_info(value)

    return base_validators.is_in_lookup_or_partial(
        value,
        raw_data_model,
        table=lookup_tables.generic.java_version_components.JAVA_VERSION_COMPONENTS,
        partial_table=lookup_tables.generic.java_version_components.IGNORED_VERSION_INFO,
        table_name='generic.java_version_components.JAVA_VERSION_COMPONENTS',
        partial_table_name='generic.java_version_components.IGNORED_VERSION_INFO',
    )
