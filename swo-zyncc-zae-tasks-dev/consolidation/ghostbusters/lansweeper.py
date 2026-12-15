# %%
from zae_data_models import infrastructure

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from AllSoftware',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_lansweeper_all_software,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
