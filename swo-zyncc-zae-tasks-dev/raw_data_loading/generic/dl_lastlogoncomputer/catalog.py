# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'dl_lastlogoncomputer',
        'header': ['RawAbstractMachine__name', 'RawSoftwareComponentOperatingSystem__name'],
        'mapping': {'Name': 'RawAbstractMachine__name', 'OperatingSystem': 'RawSoftwareComponentOperatingSystem__name'},
        'ignored_columns': ['LastLogon'],
        'processor': processors.process_csv_rows,
    },
]
