# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.applications_per_computer import processors
from raw_data_loading.snow.microsoft_sql_server_hardware_comparison.mapping import MAPPING

SECTIONS = [
    {
        'name': 'Microsoft SQL-Server hardware comparison',
        'header': [
            'computer_name',
            'application_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=snow.MicrosoftSqlServerHardwareComparison,
        ),
    },
]
