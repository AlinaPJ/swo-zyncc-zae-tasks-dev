# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'ResourceID': 'resource_id',
    'ProductID': 'product_id',
    'CompanyName': 'company_name',
    'ProductName': 'product_name',
    'ProductVersion': 'product_version',
    'ProductLanguage': 'product_language',
}

SECTIONS = [
    {
        'name': 'v_GS_SoftwareProduct',
        'header': [
            'resource_id',
            'company_name',
            'product_name',
            'product_version',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.VGsSoftwareProduct,
        ),
    },
]
