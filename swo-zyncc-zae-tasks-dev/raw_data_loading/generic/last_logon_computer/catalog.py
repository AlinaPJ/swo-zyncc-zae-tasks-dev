# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'last_logon_computer',
        'sheet_name': 0,
        'header': ['RawAbstractMachine__name', 'RawSoftwareComponentOperatingSystem__name'],
        'header_rows': [0],
        'mapping': {'Name': 'RawAbstractMachine__name', 'OperatingSystem': 'RawSoftwareComponentOperatingSystem__name'},
        'ignored_columns': ['LastLogon'],
        'processor': processors.process_xlsx_data,
    },
]
