# %%
from zae_data_models import infrastructure, oracle_db
from zae_data_models.infrastructure import SoftwareComponentType

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'DbInstance from VDatabase or VOption to VInstance',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'origin_source': [oracle_db.VDatabase, oracle_db.VOption],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.VInstance,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'SoftwareComponent from DbaDvRealm or VInstance to VVersion',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_source': [oracle_db.DbaDvRealm, oracle_db.VInstance],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.VVersion,
        'destination_filters': {
            '_reliability__ne': 0,
            'type': SoftwareComponentType.DATABASE,
        },
    },
    {
        'name': 'AbstractMachine from VVersion to VInstance',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': oracle_db.VVersion,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.VInstance,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'Contained databases',
        'subsections': [
            {
                'name': 'Database from various oracle_db sources to cdb$root from VContainers',
                'model_class': infrastructure.ConsolidatedDatabase,
                'origin_source': [
                    oracle_db.DbaAws,
                    oracle_db.DbaCubes,
                    oracle_db.DbaDvRealm,
                    oracle_db.DbaEncryptedColumns,
                    oracle_db.DbaFeatureUsageStatistics,
                    oracle_db.DbaIndexes,
                    oracle_db.DbaLobPartitions,
                    oracle_db.DbaLobSubpartitions,
                    oracle_db.DbaLobs,
                    oracle_db.DbaObjects,
                    oracle_db.DbaOlapCubes,
                    oracle_db.DbaRecyclebin,
                    oracle_db.DbaSqlset,
                    oracle_db.DbaSqlsetReferences,
                    oracle_db.DbaTabPartitions,
                    oracle_db.DbaTabSubpartitions,
                    oracle_db.DbaTables,
                    oracle_db.DbaTablespaces,
                    oracle_db.DbaUsers,
                    oracle_db.GvInstance,
                    oracle_db.GvParameter,
                    oracle_db.SdoGeomMetadataTable,
                    oracle_db.VArchiveDestStatus,
                    oracle_db.VOption,
                ],
                'origin_filters': {
                    '_reliability': 0,
                    paths.CONTAINED_IN_CONSOLIDATED_DATABASE: False,
                },
                'destination_source': oracle_db.VContainers,
                'destination_filters': {
                    '_reliability__ne': 0,
                    'name': 'cdb$root',
                },
            },
            {
                'name': 'Database from various oracle_db sources to VContainers',
                'model_class': infrastructure.ConsolidatedDatabase,
                'origin_source': [
                    oracle_db.DbaAws,
                    oracle_db.DbaCubes,
                    oracle_db.DbaDvRealm,
                    oracle_db.DbaEncryptedColumns,
                    oracle_db.DbaFeatureUsageStatistics,
                    oracle_db.DbaIndexes,
                    oracle_db.DbaLobPartitions,
                    oracle_db.DbaLobSubpartitions,
                    oracle_db.DbaLobs,
                    oracle_db.DbaObjects,
                    oracle_db.DbaOlapCubes,
                    oracle_db.DbaRecyclebin,
                    oracle_db.DbaSqlset,
                    oracle_db.DbaSqlsetReferences,
                    oracle_db.DbaTabPartitions,
                    oracle_db.DbaTabSubpartitions,
                    oracle_db.DbaTables,
                    oracle_db.DbaTablespaces,
                    oracle_db.DbaUsers,
                    oracle_db.GvInstance,
                    oracle_db.GvParameter,
                    oracle_db.SdoGeomMetadataTable,
                    oracle_db.VArchiveDestStatus,
                    oracle_db.VOption,
                ],
                'origin_filters': {
                    '_reliability': 0,
                    paths.CONTAINED_IN_CONSOLIDATED_DATABASE: False,
                },
                'destination_source': oracle_db.VContainers,
                'destination_filters': {
                    '_reliability__ne': 0,
                },
            },
        ],
    },
    {
        'name': 'Database from various oracle_db sources to VDatabase',
        'model_class': infrastructure.ConsolidatedDatabase,
        'origin_source': [
            oracle_db.DbaAws,
            oracle_db.DbaCubes,
            oracle_db.DbaDvRealm,
            oracle_db.DbaEncryptedColumns,
            oracle_db.DbaFeatureUsageStatistics,
            oracle_db.DbaIndexes,
            oracle_db.DbaLobPartitions,
            oracle_db.DbaLobSubpartitions,
            oracle_db.DbaLobs,
            oracle_db.DbaObjects,
            oracle_db.DbaOlapCubes,
            oracle_db.DbaPdbs,
            oracle_db.DbaRecyclebin,
            oracle_db.DbaSqlset,
            oracle_db.DbaSqlsetReferences,
            oracle_db.DbaTabPartitions,
            oracle_db.DbaTabSubpartitions,
            oracle_db.DbaTables,
            oracle_db.DbaTablespaces,
            oracle_db.DbaUsers,
            oracle_db.GvInstance,
            oracle_db.GvParameter,
            oracle_db.SdoGeomMetadataTable,
            oracle_db.SysContext,
            oracle_db.VArchiveDestStatus,
            oracle_db.VContainers,
            oracle_db.VDatabase,
            oracle_db.VOption,
        ],
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.VDatabase,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtTargets to DbaUsers',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_source': oracle_db.MgmtTargets,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.DbaUsers,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtTargets to DbaTables',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_source': oracle_db.MgmtTargets,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.DbaTables,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtTarget to DbaUsers',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_source': oracle_db.MgmtTarget,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.DbaUsers,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtTarget to DbaTables',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_source': oracle_db.MgmtTarget,
        'origin_filters': {
            '_reliability': 0,
        },
        'destination_source': oracle_db.DbaTables,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtLicensedTargets to MgmtTargets',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToSoftwareComponent.from_oracle_db_mgmt_licensed_targets_via_mgmt_targets,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM managed DbInstance from MgmtLicensedTargets to MgmtTargets',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToDbInstance.from_oracle_db_mgmt_licensed_targets_via_mgmt_targets,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'OEM SoftwareComponent from MgmtLicenseDefinitions to MgmtTargets',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToSoftwareComponent.from_oracle_db_mgmt_license_definitions_via_mgmt_targets,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'enterprise manager',
            'type': SoftwareComponentType.OTHER,
            'publisher': 'oracle',
        },
    },
    {
        'name': 'OEM managed DbInstance from MgmtLicenseDefinitions to MgmtTargets',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToDbInstance.from_oracle_db_mgmt_license_definitions_via_mgmt_targets,
        'destination_filters': {
            '_reliability__ne': 0,
        },
    },
    {
        'name': 'DB SoftwareComponent from MgmtLicenseDefinitions to MgmtTargets',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'origin_filters': {
            '_reliability': 0,
        },
        'path_to_destination': paths.GhostToSoftwareComponent.from_oracle_db_mgmt_license_definitions_via_mgmt_targets,
        'destination_filters': {
            '_reliability__ne': 0,
            'name': 'database',
            'type': SoftwareComponentType.DATABASE,
            'publisher': 'oracle',
        },
    },
]
