# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Assigned Products': 'assigned_products',
    'Deleted Date': 'deleted_date',
    'Display Name': 'display_name',
    'Exchange Last Activity Date': 'exchange_last_activity_date',
    'Exchange License Assign Date': 'exchange_license_assign_date',
    'Has Exchange License': 'has_exchange_license',
    'Has OneDrive License': 'has_onedrive_license',
    'Has SharePoint License': 'has_sharepoint_license',
    'Has Skype For Business License': 'has_skype_for_business_license',
    'Has Teams License': 'has_teams_license',
    'Has Yammer License': 'has_yammer_license',
    'Is Deleted': 'is_deleted',
    'OneDrive Last Activity Date': 'onedrive_last_activity_date',
    'OneDrive License Assign Date': 'onedrive_license_assign_date',
    'Report Refresh Date': 'report_refresh_date',
    'SharePoint Last Activity Date': 'sharepoint_last_activity_date',
    'SharePoint License Assign Date': 'sharepoint_license_assign_date',
    'Skype For Business Last Activity Date': 'skype_for_business_last_activity_date',
    'Skype For Business License Assign Date': 'skype_for_business_license_assign_date',
    'Teams Last Activity Date': 'teams_last_activity_date',
    'Teams License Assign Date': 'teams_license_assign_date',
    'User Principal Name': 'user_principal_name',
    'Yammer Last Activity Date': 'yammer_last_activity_date',
    'Yammer License Assign Date': 'yammer_license_assign_date',
}


SECTIONS = [
    {
        'name': 'O365 Active User',
        'header': [
            'assigned_products',
            'deleted_date',
            'display_name',
            'exchange_last_activity_date',
            'exchange_license_assign_date',
            'has_exchange_license',
            'has_onedrive_license',
            'has_sharepoint_license',
            'has_skype_for_business_license',
            'has_teams_license',
            'has_yammer_license',
            'is_deleted',
            'onedrive_last_activity_date',
            'onedrive_license_assign_date',
            'report_refresh_date',
            'sharepoint_last_activity_date',
            'sharepoint_license_assign_date',
            'skype_for_business_last_activity_date',
            'skype_for_business_license_assign_date',
            'teams_last_activity_date',
            'teams_license_assign_date',
            'user_principal_name',
            'yammer_last_activity_date',
            'yammer_license_assign_date',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.O365ActiveUser,
        ),
    },
]
