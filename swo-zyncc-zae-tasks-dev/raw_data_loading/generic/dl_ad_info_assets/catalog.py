# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'dl_ad_info_assets',
        'header': [
            'RawAbstractMachine__name',
            'RawAbstractMachine__hostname',
            'RawSoftwareComponentOperatingSystem__name',
        ],
        'mapping': {
            'Name': 'RawAbstractMachine__name',
            'DNS Host Name': 'RawAbstractMachine__hostname',
            'Operating System': 'RawSoftwareComponentOperatingSystem__name',
        },
        'ignored_columns': ['Creation Date', 'Disabled', 'Parent Container', 'Last Logon Date', 'Description'],
        'processor': processors.process_csv_rows,
    },
]
