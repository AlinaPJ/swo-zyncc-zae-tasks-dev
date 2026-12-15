# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Activated On Shared Computer': 'activated_on_shared_computer',
    'Android': 'android',
    'Display Name': 'display_name',
    'iOS': 'ios',
    'Last Activated Date': 'last_activated_date',
    'Mac': 'mac',
    'Product Type': 'product_type',
    'Report Refresh Date': 'report_refresh_date',
    'User Principal Name': 'user_principal_name',
    'Windows': 'windows',
    'Windows 10 Mobile': 'windows_10_mobile',
}


SECTIONS = [
    {
        'name': 'O365 Activation User Detail',
        'header': [
            'activated_on_shared_computer',
            'android',
            'display_name',
            'ios',
            'last_activated_date',
            'mac',
            'product_type',
            'report_refresh_date',
            'user_principal_name',
            'windows',
            'windows_10_mobile',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.O365ActivationUserDetail,
        ),
    },
]
