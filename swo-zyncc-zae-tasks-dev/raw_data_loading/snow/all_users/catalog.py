# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.all_users.mapping import MAPPING
from raw_data_loading.snow.applications_per_computer import processors

SECTIONS = [
    {
        'name': 'All Users',
        'header': [
            'user',
        ],
        'mapping': MAPPING,
        'ignored_columns': [
            'Name',
            'Last sign in',
        ],
        'processor': partial(
            processors.process_csv_rows,
            model_class=snow.AllUsers,
        ),
    },
]
