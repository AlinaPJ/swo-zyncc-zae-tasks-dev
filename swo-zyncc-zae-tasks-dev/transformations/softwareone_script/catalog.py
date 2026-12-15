# %%

from zae_data_models import softwareone_script

from transformations import base_transformers
from transformations.softwareone_script import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'SoftwareComponent from RawSoftwareComponent Version Info',
        'model_class': softwareone_script.JavaInstallations,
        'filters': {
            'java_version_info__ne': None,
        },
        'validators': {
            'java_version_info': validators.is_in_lookup_version_info,
        },
        'transformers': {
            'machine_name': base_transformers.process_host_name,
            'java_version_info': transformers.lookup_version_info,
        },
        'loader': loaders.software_one_java_installations,
    },
]
