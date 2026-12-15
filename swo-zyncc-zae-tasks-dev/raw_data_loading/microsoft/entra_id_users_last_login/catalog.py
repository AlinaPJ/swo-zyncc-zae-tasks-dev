# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Account Enabled': 'account_enabled',
    'Created DateTime (UTC)': 'created_datetime_utc',
    'Created Date': 'created_datetime_utc',
    'Display Name': 'display_name',
    'Last interactive Signin (UTC)': 'last_interactive_signin_utc',
    'Last Interactive Sign-in': 'last_interactive_signin_utc',
    'Last Non-Interactive Sign-in': 'last_success_non_interactive_signin_utc',
    'Last Success Non-interactive Signin (UTC)': 'last_success_non_interactive_signin_utc',
    'Last Success Non-interactive Signin': 'last_success_non_interactive_signin_utc',
    'Object ID': 'object_id',
    'onPremisesSyncEnabled': 'on_premises_sync_enabled',
    'User Principal Name': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'Entra ID Users Last Login',
        'header': [
            'account_enabled',
            'created_datetime_utc',
            'display_name',
            'last_interactive_signin_utc',
            'last_success_non_interactive_signin_utc',
            'object_id',
            'on_premises_sync_enabled',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.EntraIdUsersLastLogin,
        ),
    },
]
