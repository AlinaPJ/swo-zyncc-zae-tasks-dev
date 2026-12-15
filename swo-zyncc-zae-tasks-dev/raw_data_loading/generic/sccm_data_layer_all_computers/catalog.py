# %%
from raw_data_loading.generic import processors

SECTIONS = [
    {
        'name': 'sccm_data_layer_all_computers',
        'sheet_name': 0,
        'header': [
            'RawAbstractMachine__name',
            'RawSoftwareComponentOperatingSystem__name',
            'RawCpu__model',
            'RawPhysicalMachine__number_of_cpus',
            'RawCpu__number_of_cores',
            'RawAbstractMachine__ip_address',
            'RawPhysicalMachine__manufacturer',
            'RawPhysicalMachine__model',
            'RawAbstractMachine__domain_name',
        ],
        'header_rows': [0],
        'mapping': {
            'MachineName': 'RawAbstractMachine__name',
            'OSName': 'RawSoftwareComponentOperatingSystem__name',
            'ProcessorName': 'RawCpu__model',
            'NumberOfProcessors': 'RawPhysicalMachine__number_of_cpus',
            'NumberOfCores': 'RawCpu__number_of_cores',
            'IPAddress': 'RawAbstractMachine__ip_address',
            'Manufacturer': 'RawPhysicalMachine__manufacturer',
            'Model': 'RawPhysicalMachine__model',
            'DomainName': 'RawAbstractMachine__domain_name',
        },
        'ignored_columns': [
            'AssetTag',
            'BIOSDate',
            'BIOSDescription',
            'BIOSManufacturer',
            'BIOSSerialNumber',
            'BIOSVersion',
            'LastHWScanDate',
            'LastSWScanDate',
            'OrganizationalUnit',
            'ProcessorSpeed',
            'SerialNumber',
            'Type',
        ],
        'processor': processors.process_xlsx_data,
    },
]
