# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'map_toolkit',
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__name',
            'RawSoftwareComponent__publisher',
            'RawSoftwareComponent__version',
            'RawSoftwareComponentOperatingSystem__name',
        ],
        'mapping': {
            'Device Name': 'RawAbstractMachine__name',
            'Application': 'RawSoftwareComponent__name',
            'Publisher': 'RawSoftwareComponent__publisher',
            'Version': 'RawSoftwareComponent__version',
            'OS': 'RawSoftwareComponentOperatingSystem__name',
        },
        'ignored_columns': [
            'Edition',
            'User',
            'Type',
        ],
        'processor': processors.process_csv_rows,
    },
]
