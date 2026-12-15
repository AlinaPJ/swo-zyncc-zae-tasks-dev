# %%
from zae_data_models import infrastructure

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from ApplicationsPerComputer',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_snow_applications_per_computer,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
