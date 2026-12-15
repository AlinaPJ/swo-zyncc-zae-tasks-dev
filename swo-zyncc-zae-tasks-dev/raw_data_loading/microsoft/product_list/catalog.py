# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Account type': 'account_type',
    'Assigned licenses': 'assigned_licenses',
    'Assigned Licenses': 'assigned_licenses',
    'Available licenses': 'available_licenses',
    'Expired Licenses': 'expired_licenses',
    'Product Title': 'product_title',
    'Producttitel': 'product_title',
    'Product name': 'product_title',
    'Status Message': 'status_message',
    'Statusbericht': 'status_message',
    'Toegewezen licenties': 'assigned_licenses',
    'Totaal aantal licenties': 'total_licenses',
    'Total Licenses': 'total_licenses',
    'Verlopen licenties': 'expired_licenses',
}


CUSTOM_FIELDS_TO_IGNORE = [
    'Available',
    'Organization',
]

SECTIONS = [
    {
        'name': 'Product List',
        'header': [
            'product_title',
        ],
        'mapping': MAPPING,
        'ignored_columns': CUSTOM_FIELDS_TO_IGNORE,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.ProductList,
        ),
    },
]
