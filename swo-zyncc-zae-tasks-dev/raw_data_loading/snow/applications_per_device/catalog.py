# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.applications_per_computer import processors
from raw_data_loading.snow.applications_per_device.mapping import MAPPING

SECTIONS = [
    {
        'name': 'Applications per Device',
        'header': [
            'application',
            'device_computer',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=snow.ApplicationsPerDevice,
        ),
    },
]
