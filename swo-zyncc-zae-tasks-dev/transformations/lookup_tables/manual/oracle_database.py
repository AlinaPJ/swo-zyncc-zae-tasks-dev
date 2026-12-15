# %%
from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from inventory.features import DbFeatureName, OemFeatureName
from transformations.lookup_tables import database

_VERSIONS = {
    '10.2.0.2': {'version': '10.2.0.2'},
    '10.2.0.3': {'version': '10.2.0.3'},
    '10g': {'version': '10g'},
    '10gr2': {'version': '10g r2'},
    '11': {'version': '11'},
    '11.2.0': {'version': '11.2.0'},
    '11.2.0.1': {'version': '11.2.0.1'},
    '11.2.0.3': {'version': '11.2.0.3'},
    '11.2.0.4': {'version': '11.2.0.4'},
    '11.2.3': {'version': '11.2.3'},
    '11g': {'version': '11g'},
    '11gr2': {'version': '11g r2'},
    '12': {'version': '12'},
    '12.1.0.2': {'version': '12.1.0.2'},
    '12.2.0': {'version': '12.2.0'},
    '12.2.0.1': {'version': '12.2.0.1'},
    '12.2.0.3.0': {'version': '12.2.0.3.0'},
    '12.3': {'version': '12.3'},
    '12c': {'version': '12c'},
    '12cr1': {'version': '12c r1'},
    '12cr2': {'version': '12c r2'},
    '12cr3': {'version': '12c r3'},
    '12gr1': {'version': '12g r1'},
    '12gr2': {'version': '12g r2'},
    '18': {'version': '18'},
    '18c': {'version': '18c'},
    '19.0.0': {'version': '19.0.0'},
    '19.0.0.0': {'version': '19.0.0.0'},
    '19.14.0.0': {'version': '19.14.0.0'},
    '19.15': {'version': '19.15'},
    '19.16.0.0': {'version': '19.16.0.0'},
    '19.18.0.0': {'version': '19.18.0.0'},
    '19.19.0.0': {'version': '19.19.0.0'},
    '19.20.0.0': {'version': '19.20.0.0'},
    '19.21.0.0': {'version': '19.21.0.0'},
    '19.22.0.0': {'version': '19.22.0.0'},
    '19.23.0.0': {'version': '19.23.0.0'},
    '19.24.0.0': {'version': '19.24.0.0'},
    '19.26.0.0': {'version': '19.26.0.0'},
    '19.3': {'version': '19.3'},
    '19.3.0.0': {'version': '19.3.0.0'},
    '19.7.0.0': {'version': '19.7.0.0'},
    '19.9.0.0': {'version': '19.9.0.0'},
    '19c': {'version': '19'},
    '19gr3': {'version': '19g r3'},
    '21': {'version': '21'},
    '21.14': {'version': '21.14'},
    '21.3': {'version': '21.3'},
    '8.1': {'version': '8.1'},
    '9.0.0.0.0': {'version': '9.0.0.0.0'},
    '9i': {'version': '9i'},
    'oracle database 12c enterprise edition release 12.1.0.2.0 - 64bit production': {'version': '12.1.0.2.0'},
    'oracle database 12c enterprise edition release 12.2.0.1.0 - 64bit production': {'version': '12.2.0.1.0'},
    'oracle database 19c enterprise edition release 19.0.0.0.0 - production': {'version': '19.0.0.0'},
    'oracle database 21c enterprise edition release 21.0.0.0.0 - production': {'version': '21.0.0.0.0'},
}

VERSIONS = {
    **_VERSIONS,
    **database.ORACLE_DATABASE_VERSIONS,
}

# The following lookup tables provide convenient shorthands for well-known values
EDITIONS = {
    'ee': {'edition': 'enterprise'},
    'pe': {'edition': 'personal'},
    'se': {'edition': 'standard'},
    'se1': {'edition': 'standard 1'},
    'se2': {'edition': 'standard 2'},
    'xe': {'edition': 'express'},
}

FEATURE_OPTIONS = {
    'aa': {'name': DbFeatureName.ADVANCED_ANALYTICS.value},
    'ac': {'name': DbFeatureName.ADVANCED_COMPRESSION.value},
    'adg': {'name': DbFeatureName.ACTIVE_DATA_GUARD.value},
    'as': {'name': DbFeatureName.ADVANCED_SECURITY.value},
    'dg': {'name': DbFeatureName.DATA_GUARD.value},
    'dim': {'name': 'OPTION_database_in_memory'},
    'dm': {'name': DbFeatureName.ADVANCED_ANALYTICS.value},
    'do': {'name': 'OPTION_distributed'},
    'dv': {'name': DbFeatureName.DATABASE_VAULT.value},
    'ls': {'name': DbFeatureName.LABEL_SECURITY.value},
    'mt': {'name': DbFeatureName.MULTITENANT.value},
    'olap': {'name': DbFeatureName.ON_LINE_ANALYTICAL_PROCESSING.value},
    'par': {'name': DbFeatureName.PARTITIONING.value},
    'po': {'name': 'OPTION_procedural'},
    'pq': {'name': 'OPTION_parallel_query'},
    'ps': {'name': 'OPTION_parallel_server'},
    'rac': {'name': DbFeatureName.REAL_APPLICATION_CLUSTERS.value},
    'racon': {'name': DbFeatureName.REAL_APPLICATION_CLUSTERS_ONE_NODE.value},
    'rat': {'name': DbFeatureName.REAL_APPLICATION_TESTING.value},
    'sdc': {'name': 'OPTION_spatial_data_cartridge'},
    'sdo': {'name': 'OPTION_spatial_data'},
    'sg': {'name': 'OPTION_spatial_and_graph'},
    'so': {'name': 'OPTION_spatial'},
    'tp': {'name': 'OPTION_transaction_processing'},
    'tr': {'name': 'OPTION_total_recall'},
    'tt': {'name': 'OPTION_timesten_application_tier_database_cache'},
}

DISASTER_RECOVERY = {
    'adg': {'model_class': infrastructure.DbFeature, 'name': DbFeatureName.ACTIVE_DATA_GUARD.value},
    'dg': {'model_class': infrastructure.DbFeature, 'name': DbFeatureName.DATA_GUARD.value},
    'gg': {'model_class': infrastructure.SoftwareComponent, 'publisher': 'oracle', 'name': 'goldengate', 'type': SoftwareComponentType.MIDDLEWARE},
}

PACK_LABELS = {
    'chm': {'name': OemFeatureName.CHANGE_MANAGEMENT_PACK.value},
    'clm': {'name': OemFeatureName.CLOUD_MANAGEMENT_PACK_FOR_ORACLE_DATABASE_FROM_OEM.value},
    'com': {'name': OemFeatureName.CONFIGURATION_MANAGEMENT_PACK_FROM_OEM.value},
    'dba': {'name': 'PACK_dba_management'},
    'diag': {'name': OemFeatureName.DIAGNOSTICS_PACK.value},
    'dlm': {'name': OemFeatureName.DATABASE_LIFECYCLE_MANAGEMENT_PACK_FROM_OEM.value},
    'dms': {'name': OemFeatureName.DATA_MASKING_AND_SUBSETTING_PACK_FROM_OEM.value},
    'ppa': {'name': OemFeatureName.PROVISIONING_AND_PATCH_AUTOMATION_PACK.value},
    'sm': {'name': 'PACK_standard_management'},
    'tun': {'name': OemFeatureName.TUNING_PACK.value},
}
