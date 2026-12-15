# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Created Date': 'created_date',
    'Deleted Date': 'deleted_date',
    'Deleted Item Count': 'deleted_item_count',
    'Deleted Item Quota (Byte)': 'deleted_item_quota_byte',
    'Deleted Item Size (Byte)': 'deleted_item_size_byte',
    'Display Name': 'display_name',
    'Has Archive': 'has_archive',
    'Is Deleted': 'is_deleted',
    'Issue Warning Quota (Byte)': 'issue_warning_quota_byte',
    'Item Count': 'item_count',
    'Last Activity Date': 'last_activity_date',
    'Prohibit Send Quota (Byte)': 'prohibit_send_quota_byte',
    'Prohibit Send/Receive Quota (Byte)': 'prohibit_send_receive_quota_byte',
    'Recipient Type': 'recipient_type',
    'Report Period': 'report_period',
    'Report Refresh Date': 'report_refresh_date',
    'Storage Used (Byte)': 'storage_used_byte',
    'User Principal Name': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'M365 Mailbox Usage',
        'header': [
            'created_date',
            'deleted_date',
            'deleted_item_count',
            'deleted_item_quota_byte',
            'deleted_item_size_byte',
            'display_name',
            'has_archive',
            'is_deleted',
            'issue_warning_quota_byte',
            'item_count',
            'last_activity_date',
            'prohibit_send_quota_byte',
            'prohibit_send_receive_quota_byte',
            'recipient_type',
            'report_period',
            'report_refresh_date',
            'storage_used_byte',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.MailboxUsage,
        ),
    },
]
