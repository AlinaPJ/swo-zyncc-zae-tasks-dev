# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'Applications per User',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'name',
            'application',
        ],
        'mapping': {
            'Name': 'name',
            'Organization': 'organisation',
            'Organisation': 'organisation',
            'Status': 'status',
            'Application': 'application',
            'Last sign in Inventory Agent': 'last_sign_in_inventory_agent',
            'Last sign in Active Directory': 'last_sign_in_active_directory',
            'Organization Active Directory': 'organisation_active_directory',
            'Application family': 'application_family',
            'Application categories': 'application_categories',
            'OS': 'os',
            'Bundle': 'bundle',
            'First used': 'first_used',
            'Part of bundle': 'part_of_bundle',
        },
        'ignored_columns': [
            'Last sign in',
        ],
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.ApplicationsPerUser,
        ),
    },
]
