# %%
from zae_data_models import FROM, TO, generic, infrastructure, tangible, unix, windows

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachine from generic.File to unix.Uname',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': generic.File,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': unix.Uname,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'AbstractMachine from generic.File to windows.Win32OperatingSystem',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': generic.File,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': windows.Win32OperatingSystem,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    *[
        {
            'name': f'AbstractMachine from {source.__name__} to RawAbstractMachine',
            'model_class': infrastructure.ConsolidatedAbstractMachine,
            'origin_filters': {
                '_reliability': 0,
            },
            'path_to_destination': paths.ghost_joined_to_abstract_machine(
                source,
                direction,
                generic.RawAbstractMachine,
            ),
            'destination_filters': {
                '_reliability__ne': 0,
            },
        }
        for direction, source in [
            (FROM, generic.RawPhysicalMachine),
            (TO, generic.RawSoftwareComponent),
            (TO, generic.RawSoftwareComponentOperatingSystem),
        ]
    ],
    {
        'name': 'PhysicalMachine from RawCpu to RawPhysicalMachine',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToPhysicalMachine.from_generic_raw_cpu_via_raw_physical_machine,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
