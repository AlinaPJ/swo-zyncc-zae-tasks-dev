# %%
import regex as re

from zae_data_models import weblogic

from raw_data_loading import base_processors
from raw_data_loading.middleware.startup_properties import regexes


def process_startup_properties(match, evidence_file, mapping):
    content = match['content']
    properties = {}

    date = re.search(regexes.SERVER_STARTUP_PROPERTIES, content, flags=re.MULTILINE)
    if date:
        properties['date'] = date.group('date')

    for parameter, field in mapping.items():
        value = re.search(regexes.PARAMETER_VALUE.format(parameter=parameter), content, flags=re.MULTILINE)
        if value:
            properties[field] = value.group('value')

    raw_model = weblogic.StartupProperties(**properties)
    base_processors.save_raw_model(raw_model, evidence_file)
