# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'ResourceID': 'resource_id',
    'FileID': 'file_id',
    'ProductId': 'product_id',
    'FileName': 'file_name',
    'FileDescription': 'file_description',
    'FileVersion': 'file_version',
    'FileSize': 'file_size',
    'FileCount': 'file_count',
    'ModifiedDate': 'modified_date',
    'CreationDate': 'creation_date',
    'FilePath': 'file_path',
    'FileModifiedDate': 'file_modified_date',
}

SECTIONS = [
    {
        'name': 'v_GS_SoftwareFile',
        'header': [
            'resource_id',
            'product_id',
            'file_name',
            'file_path',
            'file_version',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.VGsSoftwareFile,
        ),
    },
]
