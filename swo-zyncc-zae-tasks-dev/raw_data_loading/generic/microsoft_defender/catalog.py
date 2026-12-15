# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'microsoft_defender',
        'sheet_name': 0,
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__publisher',
            'RawSoftwareComponent__name',
            'RawSoftwareComponent__version',
        ],
        'header_rows': [0],
        'mapping': {
            'Name': 'RawAbstractMachine__name',
            'Publisher': 'RawSoftwareComponent__publisher',
            'Java component': 'RawSoftwareComponent__name',
            'Installed Versions': 'RawSoftwareComponent__version',
        },
        'ignored_columns': ['Operating System', 'Software last seen', 'Source Tab'],
        'processor': processors.process_xlsx_data,
    },
]
