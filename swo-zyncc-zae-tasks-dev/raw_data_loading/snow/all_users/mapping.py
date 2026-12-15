# %%
# Single source of truth for Snow "All Users" column mappings, shared by
# both the csv (all_users) and xlsx (all_users_xlsx) catalogs.
MAPPING = {
    'User': 'user',
    'Last logon': 'last_logon',
    'Status': 'status',
    'Full name': 'full_name',
    'E-mail address': 'email_address',
    'Location': 'location',
    'Organization': 'organisation',
    'Organisation': 'organisation',
    'Domain name': 'domain_name',
    'DomainUser': 'domain_user',
    'UserType': 'user_type',
    'UserClassification': 'user_classification',
    'UserInScope': 'user_in_scope',
    'UserWeight': 'user_weight',
    'UsedComputers': 'used_computers',
    'UsedDevices': 'used_devices',
    'Last sign in Active Directory': 'last_sign_in_active_directory',
    'Last sign in Inventory Agent': 'last_sign_in_inventory_agent',
    'LastUsage': 'last_usage',
    'days': 'days',
    'AD Enabled': 'ad_enabled',
    'AD OrganizationalUnit': 'ad_organizational_unit',
}
