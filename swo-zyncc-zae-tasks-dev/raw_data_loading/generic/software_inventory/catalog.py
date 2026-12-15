# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'software_inventory',
        'header': ['RawAbstractMachine__name', 'RawSoftwareComponent__name', 'RawSoftwareComponent__version'],
        'mapping': {
            'Installed on': 'RawAbstractMachine__name',
            'Name': 'RawSoftwareComponent__name',
            'Version': 'RawSoftwareComponent__version',
        },
        'ignored_columns': ['Category', 'Created', 'Created by', 'Install date', 'Installed', 'Package name'],
        'processor': processors.process_csv_rows,
    },
]
