# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'asset_software_information_report',
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__name',
            'RawSoftwareComponent__version',
            'RawSoftwareComponent__publisher',
            'RawPhysicalMachine__manufacturer',
            'RawPhysicalMachine__model',
            'RawSoftwareComponentOperatingSystem__name',
        ],
        'mapping': {
            'AssetName': 'RawAbstractMachine__name',
            'Caption': 'RawSoftwareComponentOperatingSystem__name',
            'Manufacturer': 'RawPhysicalMachine__manufacturer',
            'Model': 'RawPhysicalMachine__model',
            'Publisher': 'RawSoftwareComponent__publisher',
            'Version': 'RawSoftwareComponent__version',
            'softwareName': 'RawSoftwareComponent__name',
        },
        'ignored_columns': [
            'AssetType',
            'AssetTypename',
            'Domain',
            'IPAddress',
            'IPLocation',
            'Last scan attempt',
            'Last successful scan',
            'LastActiveScan',
            'Lastseen',
            'Lasttried',
            'OS',
            'OSVersion',
            'ScanningErrors',
            'Statename',
            'Userdomain',
            'Username',
            'description',
        ],
        'processor': processors.process_csv_rows,
    },
]
