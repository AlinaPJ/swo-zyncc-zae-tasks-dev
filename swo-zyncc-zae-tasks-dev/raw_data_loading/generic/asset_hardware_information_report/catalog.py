# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'asset_hardware_information_report',
        'header': [
            'RawAbstractMachine__name',
            'RawPhysicalMachine__manufacturer',
            'RawPhysicalMachine__model',
            'RawSoftwareComponentOperatingSystem__name',
            'RawCpu__model',
            'RawCpu__threads_per_core',
            'RawCpu__number_of_cores',
            'RawSoftwareComponent__name',
            'RawSoftwareComponent__version',
            'RawSoftwareComponent__publisher',
        ],
        'mapping': {
            'AssetName': 'RawAbstractMachine__name',
            'Caption': 'RawSoftwareComponentOperatingSystem__name',
            'Manufacturer': 'RawPhysicalMachine__manufacturer',
            'Model': 'RawPhysicalMachine__model',
            'Name': 'RawCpu__model',
            'NumberOfCores': 'RawCpu__number_of_cores',
            'NumberOfLogicalProcessors': 'RawCpu__threads_per_core',
            'SoftwarePublisher': 'RawSoftwareComponent__publisher',
            'softwareName': 'RawSoftwareComponent__name',
            'softwareVersion': 'RawSoftwareComponent__version',
        },
        'ignored_columns': [
            'AssetTypename',
            'Domain',
            'FQDN',
            'HostTypeId',
            'IPAddress',
            'Lastseen',
            'Lasttried',
            'Serialnumber',
            'State',
            'Statename',
            'Userdomain',
            'Username',
        ],
        'processor': processors.process_csv_rows,
    },
]
