# %%
from functools import partial

from zae_data_models import microsoft

from raw_data_loading.microsoft import processors

MAPPING = {
    'Earliest Plan Date': 'earliest_plan_date',
    'Latest Plan Date': 'latest_plan_date',
    'Plans Disabled': 'plans_disabled',
    'Plans in License': 'plans_in_license',
    'Product Title': 'product_title',
    'SkuPartNumber': 'sku_part_number',
    'User Principal Name': 'user_principal_name',
}


SECTIONS = [
    {
        'name': 'M365 License Assignment Dates',
        'header': [
            'earliest_plan_date',
            'latest_plan_date',
            'plans_disabled',
            'plans_in_license',
            'product_title',
            'sku_part_number',
            'user_principal_name',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=microsoft.LicenseAssignmentDates,
        ),
    },
]
