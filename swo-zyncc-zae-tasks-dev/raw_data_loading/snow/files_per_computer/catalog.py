# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.applications_per_computer import processors

SECTIONS = [
    {
        'name': 'Files per Computer',
        'header': [
            'application',
            'computer_name',
            'file_path',
            'version',
            'file_description',
        ],
        'mapping': {
            'Application bundle (DIS)': 'application_bundle',
            'Application group (DIS)': 'application_group',
            'Application manufacturer': 'application_manufacturer',
            'Application': 'application',
            'Computer manufacturer': 'manufacturer',
            'Computer name': 'computer_name',
            'Description (file)': 'file_description',
            'Executable path (file)': 'file_path',
            'First used': 'first_used',
            'Full version (file)': 'version',
            'Installed': 'installed',
            'IP-address': 'ip_address',
            'Is registry (file)': 'is_registry_file',
            'Language (file)': 'language_file',
            'Last scanned': 'last_scanned',
            'Last used': 'last_used',
            'Manufacturer (file)': 'manufacturer_file',
            'Model': 'model',
            'Operating system': 'operating_system',
            'Organisation': 'organisation',
            'Organization': 'organisation',
            'Per run (hh:mm)': 'per_run',
            'Portable': 'portable',
            'Product version (file)': 'product_version',
            'Run': 'run',
            'Server': 'server',
            'Status': 'status',
            'Virtual': 'vdi',
        },
        'ignored_columns': {
            'ID',
            'ID2',
        },
        'processor': partial(
            processors.process_csv_rows,
            model_class=snow.FilesPerComputer,
        ),
    },
]
