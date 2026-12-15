# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors
from raw_data_loading.snow.microsoft_sql_server_hardware_comparison.mapping import MAPPING

SECTIONS = [
    {
        'name': 'Microsoft SQL-Server hardware comparison',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'computer_name',
            'application_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.MicrosoftSqlServerHardwareComparison,
        ),
    },
]
