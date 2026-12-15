# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Assigned Products': 'assigned_products',
    'Deleted Date': 'deleted_date',
    'Is Deleted': 'is_deleted',
    'Last Activity Date': 'last_activity_date',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'Shared Externally File Count': 'shared_externally_file_count',
    'Shared Internally File Count': 'shared_internally_file_count',
    'Synced File Count': 'synced_file_count',
    'User Principal Name': 'user_principal_name',
    'Viewed Or Edited File Count': 'viewed_or_edited_file_count',
    'Visited Page Count': 'visited_page_count',
}


SECTIONS = [
    {
        'name': 'M365 SharePoint Activity User',
        'header': [
            'assigned_products',
            'deleted_date',
            'is_deleted',
            'last_activity_date',
            'report_period',
            'report_refresh_date',
            'shared_externally_file_count',
            'shared_internally_file_count',
            'synced_file_count',
            'user_principal_name',
            'viewed_or_edited_file_count',
            'visited_page_count',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.SharepointActivityUser,
        ),
    },
]
