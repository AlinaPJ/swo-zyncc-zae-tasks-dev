# %%
from functools import partial

from zae_data_models import provided

from raw_data_loading.provided.oem_mapping import processors

SECTIONS = [
    {
        'name': 'OEM mapping',
        'sheet_name': 'OEM Mapping',
        'header_rows': [2],
        'skiprows': [3, 4],
        'ignored_columns': [
            'OEM Instance reliability',
            '',
        ],
        'mapping': {
            'OEM Machine name': 'oem_machine_name',
            'OEM Domain': 'oem_domain',
            'OEM Instance': 'oem_instance',
            'Keep OEM Instance': 'keep_oem_instance',
            'Machine name': 'machine_name',
            'Domain': 'domain',
            'Instance': 'instance',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=provided.OemMapping,
        ),
    },
]
