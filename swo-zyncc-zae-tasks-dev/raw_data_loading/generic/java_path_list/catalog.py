# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'java_path_list',
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponent__version_info',
        ],
        'mapping': {
            'Java_Version': 'RawSoftwareComponent__version_info',
            'Server_Name': 'RawAbstractMachine__name',
        },
        'ignored_columns': [
            'Collection_Date',
            'Collection_Type',
            'Java_Installation_Path',
        ],
        'processor': processors.process_csv_rows,
    },
]
