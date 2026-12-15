# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'ThisSiteCode': 'this_site_code',
    'ThisSiteName': 'this_site_name',
    'ThisSiteGuid': 'this_site_guid',
    'SMSVersion': 'sms_version',
    'SMSBuildNumber': 'sms_build_number',
    'SMSMinBuildNumber': 'sms_min_build_number',
    'ServiceAccountName': 'service_account_name',
    'SMSProviderServer': 'sms_provider_server',
    'SMSSiteServer': 'sms_site_server',
    'LocaleID': 'locale_id',
    'InstallDate': 'install_date',
    'LastTimeSerial_MUS': 'last_time_serial_mus',
    'LastTimeSerial_FUS': 'last_time_serial_fus',
    'SiteNumber': 'site_number',
    'SiteSid': 'site_sid',
    'SMSAvailableConsoleVersion': 'sms_available_console_version',
    'BoundaryGroupCacheTimestamp': 'boundary_group_cache_timestamp',
    'MonthlyReleaseVersion': 'monthly_release_version',
}

SECTIONS = [
    {
        'name': 'SMSData',
        'header': ['sms_version', 'sms_build_number'],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.SmsData,
        ),
    },
]
