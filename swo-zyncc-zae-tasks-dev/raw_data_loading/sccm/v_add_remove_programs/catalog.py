# %%
from functools import partial

from zae_data_models import sccm

from raw_data_loading.sccm import processors

MAPPING = {
    'AgentID': 'agent_id',
    'DisplayName0': 'display_name',
    'GroupID': 'group_id',
    'InstallDate0': 'install_date',
    'ProdID0': 'product_id',
    'Publisher0': 'publisher',
    'ResourceID': 'resource_id',
    'RevisionID': 'revision_id',
    'TimeStamp': 'time_stamp',
    'Version0': 'version',
}

SECTIONS = [
    {
        'name': 'v_ADD_REMOVE_PROGRAMS',
        'header': [
            'display_name',
            'publisher',
            'resource_id',
            'version',
        ],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=sccm.VAddRemovePrograms,
        ),
    },
]
