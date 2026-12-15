# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'ResourceID': 'resource_id',
    'System_OU_Name0': 'system_ou_name',
}

SECTIONS = [
    {
        'name': 'v_RA_System_SystemOUName',
        'header': ['resource_id', 'system_ou_name'],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.VRaSystemSystemOuName,
        ),
    },
]
