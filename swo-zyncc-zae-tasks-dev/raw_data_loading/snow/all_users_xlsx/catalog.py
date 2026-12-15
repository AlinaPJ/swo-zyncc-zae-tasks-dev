# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors
from raw_data_loading.snow.all_users.mapping import MAPPING

SECTIONS = [
    {
        'name': 'All Users with type and classification',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'user',
        ],
        'mapping': MAPPING,
        'ignored_columns': [
            'Last sign in',
            'Name',
        ],
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.AllUsers,
        ),
    },
]
