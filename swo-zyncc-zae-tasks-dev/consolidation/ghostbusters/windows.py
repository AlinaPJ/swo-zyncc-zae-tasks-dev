# %%
from zae_data_models import infrastructure, tangible, windows

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from various windows sources to Win32OperatingSystem',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': [
            windows.RegistryValues,
            windows.Win32ComputerSystem,
            windows.Win32OperatingSystem,
            windows.Win32Process,
        ],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': windows.Win32OperatingSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'PhysicalMachine from Win32Processor to Win32ComputerSystem',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': windows.Win32Processor,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': windows.Win32ComputerSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
