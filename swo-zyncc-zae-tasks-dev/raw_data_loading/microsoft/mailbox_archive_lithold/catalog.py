# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Archive enabled': 'archive_enabled',
    'Archive Enabled': 'archive_enabled',
    'Litigation Hold Enabled': 'litigation_hold_enabled',
    'Litigation hold enabled': 'litigation_hold_enabled',
    'UPN/Email address': 'user_principal_name',
    'UPN': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'M365 Mailbox Archive Lithold',
        'header': [
            'archive_enabled',
            'litigation_hold_enabled',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.MailboxArchiveLithold,
        ),
    },
]
