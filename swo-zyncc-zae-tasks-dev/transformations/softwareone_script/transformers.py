# %%
from transformations import base_transformers, lookup_tables


def clean_version_info(value):
    """This function excludes from the version_info field undesired text."""
    value = value.strip()

    if 'cvmspsetglobalmemoryboundaries' in value:
        value = ' '.join(line for line in value.splitlines() if not line.startswith('cvmspsetglobalmemoryboundaries'))
    else:
        value = value.replace('\n', ' ')

    return value


def lookup_version_info(value, raw_data_model):
    value = clean_version_info(value)

    return base_transformers.lookup_or_partial(
        value,
        raw_data_model,
        lookup_tables.generic.java_version_components.JAVA_VERSION_COMPONENTS,
        lookup_tables.generic.java_version_components.IGNORED_VERSION_INFO,
    )
