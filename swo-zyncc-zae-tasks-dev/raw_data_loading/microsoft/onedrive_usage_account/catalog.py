# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Active File Count': 'active_file_count',
    'File Count': 'file_count',
    'Is Deleted': 'is_deleted',
    'Last Activity Date': 'last_activity_date',
    'Owner Display Name': 'owner_display_name',
    'Owner Principal Name': 'owner_principal_name',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'Site Id': 'site_id',
    'Site URL': 'site_url',
    'Storage Allocated (Byte)': 'storage_allocated_byte',
    'Storage Used (Byte)': 'storage_used_byte',
}


SECTIONS = [
    {
        'name': 'M365 OneDrive Usage Account',
        'header': [
            'active_file_count',
            'file_count',
            'is_deleted',
            'last_activity_date',
            'owner_display_name',
            'owner_principal_name',
            'report_period',
            'report_refresh_date',
            'site_id',
            'site_url',
            'storage_allocated_byte',
            'storage_used_byte',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.OnedriveUsageAccount,
        ),
    },
]
