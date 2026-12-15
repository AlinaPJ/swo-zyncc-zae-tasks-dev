# %%
from functools import partial

from zae_data_models import sap

from raw_data_loading import validators
from raw_data_loading.sap_system_data.system_data import processors

MAPPINGS = {
    'English': {
        'Customer Name': 'customer_name',
        'Customer Number': 'customer_number',
        'Installation Name': 'installation_name',
        'Installation Number': 'installation_number',
        'Leading Product Ver.': 'software_product',
        'System ID': 'system_id',
        'System Name': 'system_name',
        'System Number': 'system_number',
        'System Role': 'system_role',
    },
    'English v2': {
        'Customer Number': 'customer_number',
        'Customer': 'customer_name',
        'Installation': 'installation_number',
        'Product': 'software_product',
        'Relevancy State': 'relevancy_state',
        'System ID': 'system_id',
        'System Name': 'system_name',
        'System Number': 'system_number',
        'System Role': 'system_role',
    },
    'SAP ME': {
        'Deployment Mode': 'deployment_mode',
        'Deployment Model': 'deployment_mode',
        'Customer Name': 'customer_name',
        'Customer Number': 'customer_number',
        'Installation Name': 'installation_name',
        'Installation Number': 'installation_number',
        'Software Product': 'software_product',
        'System ID': 'system_id',
        'System Name': 'system_name',
        'System Number': 'system_number',
        'System Role': 'system_role',
    },
}


FIELDS_TO_IGNORE = [
    'Auto Update',
    'Changed At',
    'Changed By',
    'City',
    'Comment',
    'Country/Region',
    'Inactive Inst',
    'Managed by SAP Cloud',
    'Partner Number',
    'Postal Code',
    'Reason',
    'Recent Activity',
    'Supported By',
    'System Changed By',
    'System Changed On',
]


SECTIONS = [
    {
        'name': 'SystemData',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': localization,
                'sheet_name': 0,
                'header_rows': [0],
                'header': list(mapping.values()),
                'mapping': mapping,
                'ignored_columns': FIELDS_TO_IGNORE,
                'processor': partial(
                    processors.process_xlsx_data,
                    model_class=sap.SystemData,
                ),
            }
            for localization, mapping in MAPPINGS.items()
        ],
    },
]
