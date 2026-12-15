# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors
from raw_data_loading.snow.all_devices.mapping import MAPPING

SECTIONS = [
    {
        'name': 'All Devices with type and classification',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'device_computer',
            'device_type',
        ],
        'mapping': MAPPING,
        'ignored_columns': [
            'Per run (hh:mm)',
            'Inventoried',
            'Run',
        ],
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.AllDevices,
        ),
    },
]
