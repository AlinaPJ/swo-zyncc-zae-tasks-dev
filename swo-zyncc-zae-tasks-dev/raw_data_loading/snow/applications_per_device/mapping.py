# %%
# Single source of truth for Snow "Applications per Device" column mappings,
# shared by both the csv (applications_per_device) and xlsx
# (applications_per_device_xlsx) catalogs.
MAPPING = {
    'Application manufacturer': 'application_manufacturer',
    'Application': 'application',
    'Application family': 'application_family',
    'No license required': 'no_license_required',
    'Remote server name': 'remote_server_name',
    'Device/Computer': 'device_computer',
    'Inventoried': 'inventoried',
    'Run': 'run',
    'Per run (hh:mm)': 'per_run',
    'Last used': 'last_used',
    'Last user on device': 'last_user_on_device',
    'Organization': 'organisation',
    'Organisation': 'organisation',
}
