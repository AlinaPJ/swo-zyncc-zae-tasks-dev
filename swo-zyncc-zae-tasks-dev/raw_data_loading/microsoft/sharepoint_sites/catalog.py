# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Active File Count': 'active_file_count',
    'Days Since Activity': 'days_since_activity',
    'File Count': 'file_count',
    'Inactive': 'inactive',
    'Is Deleted': 'is_deleted',
    'Last Activity Date': 'last_activity_date',
    'Owner': 'site_owner',
    'Page View Count': 'page_view_count',
    'Site Id': 'site_id',
    'Site Name': 'site_name',
    'Site URL': 'site_url',
    'Storage Allocated (GB)': 'storage_allocated_gb',
    'Storage Used (GB)': 'storage_used_gb',
    'System Site': 'system_site',
    'Template': 'template',
}


SECTIONS = [
    {
        'name': 'M365 SharePoint Sites',
        'header': [
            'active_file_count',
            'days_since_activity',
            'file_count',
            'inactive',
            'is_deleted',
            'last_activity_date',
            'site_owner',
            'page_view_count',
            'site_id',
            'site_name',
            'site_url',
            'storage_allocated_gb',
            'storage_used_gb',
            'system_site',
            'template',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.SharepointSites,
        ),
    },
]
