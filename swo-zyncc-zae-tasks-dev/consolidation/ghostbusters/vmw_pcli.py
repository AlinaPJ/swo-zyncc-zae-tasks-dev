# %%
from zae_data_models import infrastructure

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'VirtualConfiguration from Virtualmachine to Vmhost',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToVirtualConfiguration.from_vmw_pcli_virtualmachine_via_vmhost,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
