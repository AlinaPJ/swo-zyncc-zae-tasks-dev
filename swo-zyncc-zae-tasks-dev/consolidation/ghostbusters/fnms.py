# %%
from zae_data_models import infrastructure, tangible

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from InventoryDevice',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_inventory_device,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from Application',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_application_via_inventory_device,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from EvidenceProperties',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_evidence_properties_via_inventory_device,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from Installation',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_installation_via_inventory_device,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysicalMachine from InventoryDevice',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToPhysicalMachine.from_fnms_inventory_device,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
