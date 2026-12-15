# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'java_installations',
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__path',
            'RawSoftwareComponent__version',
        ],
        'mapping': {
            'Java_Installation_Path': 'RawSoftwareComponent__path',
            'Java_Version': 'RawSoftwareComponent__version',
            'Server_Name': 'RawAbstractMachine__name',
        },
        'ignored_columns': [
            'Collection_Date',
            'Collection_Type',
            'Source_file',
        ],
        'processor': processors.process_csv_rows,
    },
]
