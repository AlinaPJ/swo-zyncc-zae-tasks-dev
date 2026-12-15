# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.all_devices.mapping import MAPPING
from raw_data_loading.snow.applications_per_computer import processors

SECTIONS = [
    {
        'name': 'All Devices',
        'header': [
            'device_computer',
            'device_type',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=snow.AllDevices,
        ),
    },
]
