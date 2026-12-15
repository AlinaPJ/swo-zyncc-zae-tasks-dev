# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Action 1 %': 'action_1_percentage',
    'Action 1': 'action_1',
    'Action 2 %': 'action_2_percentage',
    'Action 2': 'action_2',
    'Action 3 %': 'action_3_percentage',
    'Action 3': 'action_3',
    'Batch': 'batch',
    'Distinct Actions': 'distinct_actions',
    'LastActivityDate': 'last_activity_date',
    'RecordType': 'record_type',
    'Records Sampled': 'records_sampled',
    'Remark': 'remark',
    'Sampled Over': 'sampled_over',
    'UserIds': 'user_ids',
}


SECTIONS = [
    {
        'name': 'M365 PowerBI Last Activity',
        'header': [
            'last_activity_date',
            'record_type',
            'records_sampled',
            'user_ids',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.PowerBiLastActivity,
        ),
    },
]
