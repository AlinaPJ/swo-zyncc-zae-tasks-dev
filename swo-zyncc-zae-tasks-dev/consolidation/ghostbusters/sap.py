# %%
from zae_data_models import infrastructure, sap

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'System from Userdata with SystemConfiguration',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'origin_source': sap.UserData,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': sap.SystemConfiguration,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'System from AGR_1251',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'origin_source': [
            sap.Agr1251,
            sap.AgrUsers,
        ],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': sap.SystemConfiguration,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'System from same USMM Measurement file',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToSapSystem.from_sap_measurement_statistics_via_evidence_file,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
]
