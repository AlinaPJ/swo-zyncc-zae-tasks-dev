# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors
from raw_data_loading.snow.all_computers.mapping import MAPPING

SECTIONS = [
    {
        'name': 'All Computers with type and classification',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'computer_name',
            'processors',
            'operating_system',
        ],
        'mapping': MAPPING,
        'ignored_columns': [
            'Client site name',
        ],
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.AllComputers,
        ),
    },
]
