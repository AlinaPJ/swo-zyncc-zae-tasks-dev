# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'tanium',
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__name',
            'RawSoftwareComponent__version',
            'RawSoftwareComponent__publisher',
        ],
        'mapping': {
            'Inventory device - Inventory device name': 'RawAbstractMachine__name',
            'Installation - Application name': 'RawSoftwareComponent__name',
            'Installation - Version': 'RawSoftwareComponent__version',
            'Installation - Publisher': 'RawSoftwareComponent__publisher',
        },
        'ignored_columns': [
            '',
            'Application - Edition',
            'Inventory device - Location',
            'Inventory device - Inventory date',
        ],
        'processor': processors.process_csv_rows,
    },
]
