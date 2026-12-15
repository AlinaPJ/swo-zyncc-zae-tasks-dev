# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'consolidated_java_installations',
        'header': ['RawAbstractMachine__name', 'RawSoftwareComponent__version_info'],
        'mapping': {'Server_Name': 'RawAbstractMachine__name', 'Java_Version': 'RawSoftwareComponent__version_info'},
        'ignored_columns': ['Collection_Date', 'Collection_Type', 'Java_Installation_Path', 'Source_file'],
        'processor': processors.process_csv_rows,
    },
]
