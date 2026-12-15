# %%
from zae_data_models import infrastructure, sccm, tangible

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from VAddRemovePrograms',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_sccm_v_add_remove_programs,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from VGsSoftwareProduct',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_sccm_v_gs_software_product,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from VGsSoftwareFile',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_sccm_v_gs_software_file,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysiscalMachine from VGsProcessor',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': sccm.VGsProcessor,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': sccm.VGsComputerSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'VirtualConfiguration from VRSystem',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'origin_source': sccm.VRSystem,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': sccm.VGsComputerSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
