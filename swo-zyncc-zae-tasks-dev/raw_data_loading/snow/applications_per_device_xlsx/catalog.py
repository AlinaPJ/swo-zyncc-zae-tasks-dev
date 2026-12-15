# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors
from raw_data_loading.snow.applications_per_device.mapping import MAPPING

SECTIONS = [
    {
        'name': 'Applications per Device',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'application',
            'device_computer',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.ApplicationsPerDevice,
        ),
    },
]
