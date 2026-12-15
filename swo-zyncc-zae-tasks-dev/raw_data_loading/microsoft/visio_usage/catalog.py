# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Desktop': 'desktop',
    'Display Name': 'display_name',
    'Is Visio Licensed': 'is_visio_licensed',
    'Last Activity Date': 'last_activity_date',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'User Principal Name': 'user_principal_name',
    'Web': 'web',
}


SECTIONS = [
    {
        'name': 'M365 Visio Usage',
        'header': [
            'desktop',
            'display_name',
            'is_visio_licensed',
            'last_activity_date',
            'report_period',
            'report_refresh_date',
            'user_principal_name',
            'web',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.VisioUsage,
        ),
    },
]
