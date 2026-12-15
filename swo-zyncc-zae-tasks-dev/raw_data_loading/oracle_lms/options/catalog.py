# %%
from functools import partial

from zae_data_models import generic, oracle_db, relations

from raw_data_loading.oracle_lms.options import processors

NON_EMPTY_COLUMNS = (
    'SQL_ERROR_CODE',
    'COL010',
    'COL020',
    'COL030',
    'COL040',
    'COL050',
    'COL060',
    'COL070',
    'COL080',
    'COL090',
    'COL100',
    'COL110',
    'COL120',
    'COL130',
    'COL140',
    'COL150',
    'COL160',
)

MAPPINGS = {
    'common_mappings': [
        (
            oracle_db.VInstance,
            {
                'MACHINE_ID': 'host_name',
                # This key takes the part from DB_NAME before the first ~
                'DB_NAME~': 'instance_name',
            },
        ),
        (
            oracle_db.SysContext,
            {
                # This key takes the part from DB_NAME after the first ~
                '~DB_NAME': 'con_name',
            },
        ),
        (
            oracle_db.Dual,
            {
                'TIMESTAMP': 'sysdate',
            },
        ),
        (
            generic.ProcessedMetadata,
            {
                'TIMESTAMP': 'date',
            },
        ),
        (
            oracle_db.VDatabase,
            {
                'INSTANCE_NAME': 'name',
            },
        ),
    ],
    'single_mappings': {
        ('ACTIVE_DATA_GUARD', 'V$DATABASE'): (
            oracle_db.VDatabase,
            {
                'COL010': 'dbid',
                'COL020': 'name',
                'COL030': 'db_unique_name',
                'COL040': 'open_mode',
                'COL050': 'database_role',
                'COL060': 'remote_archive',
                'COL070': 'dataguard_broker',
                'COL080': 'guard_status',
                'COL090': 'platform_name',
                'COL100': 'created',
                'COL110': 'controlfile_created',
            },
        ),
        ('ADVANCED_COMPRESSION', 'DBA_FLASHBACK_ARCHIVE_TABLES'): (
            oracle_db.DbaFlashbackArchiveTables,
            {
                'COL010': 'flashback_archive_name',
                'COL020': 'owner_name',
                'COL030': 'table_name',
                'COL040': 'archive_table_name',
            },
        ),
        ('ADVANCED_COMPRESSION', 'DBA_INDEXES.COMPRESSION'): (
            oracle_db.DbaIndexes,
            {
                'COL010': 'owner',
                'COL020': 'index_name',
                'COL030': 'table_owner',
                'COL040': 'table_name',
                'COL050': 'compression',
            },
        ),
        ('ADVANCED_SECURITY', 'COLUMN_ENCRYPTION'): (
            oracle_db.DbaEncryptedColumns,
            {
                'COL010': 'owner',
                'COL020': 'table_name',
                'COL030': 'column_name',
            },
        ),
        ('ADVANCED_SECURITY', 'TABLESPACE_ENCRYPTION'): (
            oracle_db.DbaTablespaces,
            {
                'COL010': 'tablespace_name',
                'COL020': 'encrypted',
            },
        ),
        ('AUDIT_VAULT*', 'AVSYS_SCHEMA'): (
            oracle_db.DbaUsers,
            {
                'COL010': 'username',
            },
        ),
        ('CONTENT_AND_RECORDS', 'CONTENT_SCHEMA'): (
            oracle_db.DbaUsers,
            {
                'COL010': 'username',
            },
        ),
        ('CPU_CORES_SOCKETS', '10g_r2.V$LICENSE'): (
            oracle_db.VLicense,
            {
                'COL010': 'sessions_highwater',
                'COL020': 'cpu_count_current',
                'COL030': 'cpu_core_count_current',
                'COL040': 'cpu_socket_count_current',
                'COL050': 'cpu_count_highwater',
                'COL060': 'cpu_core_count_highwater',
                'COL070': 'cpu_socket_count_highwater',
            },
        ),
        ('DATABASE_VAULT', 'DVF_SCHEMA'): (
            oracle_db.DbaUsers,
            {
                'COL010': 'username',
            },
        ),
        ('DATABASE_VAULT', 'DVSYS.DBA_DV_REALM'): (
            oracle_db.DbaDvRealm,
            {
                'COL010': 'name',
                'COL020': 'description',
                'COL030': 'enabled',
            },
        ),
        ('DATABASE_VAULT', 'DVSYS_SCHEMA'): (
            oracle_db.DbaUsers,
            {
                'COL010': 'username',
            },
        ),
        ('DATA_MINING', '11g+.DBA_MINING_MODELS'): (
            oracle_db.DbaMiningModels,
            {
                'COL010': 'owner',
                'COL020': 'model_name',
                'COL030': 'mining_function',
                'COL040': 'algorithm',
                'COL050': 'creation_date',
                'COL060': 'build_duration',
                'COL070': 'model_size',
            },
        ),
        ('DBA_CPU_USAGE_STATISTICS', 'DBA_CPU_USAGE_STATISTICS'): (
            oracle_db.DbaCpuUsageStatistics,
            {
                'COL010': 'version',
                'COL020': 'timestamp',
                'COL030': 'cpu_count',
                'COL040': 'cpu_core_count',
                'COL050': 'cpu_socket_count',
            },
        ),
        ('DBA_REGISTRY', '>=9i_r2'): (
            oracle_db.DbaRegistry,
            {
                'COL010': 'comp_name',
                'COL020': 'version',
                'COL030': 'status',
                'COL040': 'modified',
                'COL050': 'schema_',
            },
        ),
        ('DB_IN_MEMORY', 'GV$IM_SEGMENTS'): (
            oracle_db.GvImSegments,
            {
                'COL010': 'con_id',
                'COL020': 'inst_id',
                'COL030': 'segment_type',
                'COL040': 'owner',
                'COL050': 'segment_name',
                'COL060': 'partition_name',
                'COL070': 'populate_status',
                'COL080': 'inmemory_priority',
                'COL090': 'inmemory_compression',
            },
        ),
        ('EXTRA_INFO', 'V$LICENSE'): (
            oracle_db.VLicense,
            {
                'COL010': 'sessions_max',
                'COL020': 'sessions_warning',
                'COL030': 'sessions_current',
                'COL040': 'sessions_highwater',
                'COL050': 'users_max',
            },
        ),
        ('GV$PARAMETER', None): (
            oracle_db.GvParameter,
            {
                'COL010': 'inst_id',
                'COL020': 'name',
                'COL030': 'value',
                'COL040': 'isdefault',
                'COL050': 'description',
            },
        ),
        ('OEM', 'DBA_ADVISOR_TASKS'): (
            oracle_db.DbaAdvisorTasks,
            {
                'COL010': 'task_id',
                'COL020': 'owner',
                'COL030': 'task_name',
                'COL040': 'description',
                'COL050': 'advisor_name',
                'COL060': 'created',
                'COL070': 'last_modified',
                'COL080': 'parent_task_id',
                'COL090': 'execution_start',
                'COL100': 'execution_end',
                'COL110': 'status',
                'COL120': 'source',
                'COL130': 'how_created',
            },
        ),
        ('OEM', 'DBA_SQLSET'): (
            oracle_db.DbaSqlset,
            {
                'COL010': 'id',
                'COL020': 'name',
                'COL030': 'owner',
                'COL040': 'created',
                'COL050': 'last_modified',
                'COL060': 'statement_count',
                'COL070': 'description',
            },
        ),
        ('OEM', 'DBA_SQLSET_REFERENCES'): (
            oracle_db.DbaSqlsetReferences,
            {
                'COL010': 'sqlset_id',
                'COL020': 'sqlset_name',
                'COL030': 'sqlset_owner',
                'COL040': 'id',
                'COL050': 'owner',
                'COL060': 'created',
                'COL070': 'description',
            },
        ),
        ('OEM', 'MGMT$TARGET'): (
            oracle_db.MgmtTarget,
            {
                'COL010': 'target_name',
                'COL020': 'display_name',
                'COL030': 'host_name',
                'COL040': 'target_type',
                'COL050': 'last_metric_load_time',
            },
        ),
        ('OEM', 'MGMT_LICENSES'): (
            oracle_db.MgmtLicenses,
            {
                'COL010': 'username',
                'COL020': 'timestamp',
                'COL030': 'i_agree',
            },
        ),
        ('OEM', 'MGMT_TARGETS'): (
            oracle_db.MgmtTargets,
            {
                'COL010': 'target_name',
                'COL020': 'host_name',
                'COL030': 'load_timestamp',
                'COL040': 'last_load_time',
                'COL050': 'target_type',
            },
        ),
        ('OEM', 'MGMT_VERSIONS'): (
            oracle_db.MgmtVersions,
            {
                'COL010': 'component_name',
                'COL020': 'version',
                'COL030': 'compat_core_version',
                'COL040': 'component_mode',
                'COL050': 'status',
            },
        ),
        ('OEM', 'RUNNING_PROGRAMS'): (
            oracle_db.VSession,
            {
                'COL010': 'program',
            },
        ),
        ('OEM', 'SQL_PROFILES'): (
            oracle_db.DbaSqlProfiles,
            {
                'COL020': 'name',
                'COL030': 'created',
                'COL040': 'last_modified',
                'COL050': 'description',
                'COL060': 'type',
                'COL070': 'status',
            },
        ),
        ('OLAP', 'ANALYTIC_WORKSPACES'): (
            oracle_db.DbaAws,
            {
                'COL010': 'owner',
                'COL020': 'aw_number',
                'COL030': 'aw_name',
                'COL040': 'pagespaces',
                'COL050': 'generations',
            },
        ),
        ('OLAP', 'DBA_CUBES'): (
            oracle_db.DbaCubes,
            {
                'COL010': 'owner',
                'COL020': 'cube_name',
                'COL030': 'aw_name',
            },
        ),
        ('OLAP', 'OLAPSYS.DBA$OLAP_CUBES'): (
            oracle_db.DbaOlapCubes,
            {
                'COL010': 'owner',
                'COL020': 'cube_name',
                'COL030': 'display_name',
            },
        ),
        ('PARTITIONING', 'PARTITIONED_SEGMENTS'): (
            oracle_db.DbaObjects,
            {
                'COL010': 'owner',
                'COL020': 'object_type',
                'COL030': 'object_name',
                'COL040': 'created',
                'COL050': 'last_ddl_time',
            },
        ),
        ('PARTITIONING', 'PARTITION_OBJ_RECYCLEBIN'): (
            oracle_db.DbaRecyclebin,
            {
                'COL010': 'owner',
                'COL020': 'original_name',
                'COL030': 'object_name',
                'COL040': 'type',
                'COL050': 'createtime',
                'COL060': 'droptime',
                'COL070': 'partition_name',
                'COL080': 'space',
                'COL090': 'can_undrop',
            },
        ),
        ('PATCHES', 'SYS.REGISTRY$HISTORY'): (
            oracle_db.RegistryHistory,
            {
                'COL010': 'action_time',
                'COL020': 'action',
                'COL030': 'namespace',
                'COL040': 'version',
                'COL050': 'id',
                'COL060': 'comments',
            },
        ),
        ('RAC', 'GV$INSTANCE'): (
            oracle_db.GvInstance,
            {
                'COL010': 'instance_name',
                'COL020': 'host_name',
                'COL030': 'inst_id',
                'COL040': 'status',
            },
        ),
        ('SPATIAL', 'ALL_SDO_GEOM_METADATA'): (
            oracle_db.SdoGeomMetadataTable,
            {
                'COL010': 'sdo_owner',
                'COL020': 'sdo_table_name',
                'COL030': 'sdo_column_name',
            },
        ),
        ('SPATIAL', 'SDO_FEATURE_USAGE'): (
            oracle_db.SdoFeatureUsage,
            {
                'COL010': 'feature_name',
                'COL020': 'used',
            },
        ),
        ('STANDBY_CONFIG', 'V$ARCHIVE_DEST_STATUS'): (
            oracle_db.VArchiveDestStatus,
            {
                'COL010': 'dest_id',
                'COL020': 'dest_name',
                'COL030': 'status',
                'COL040': 'type',
                'COL050': 'database_mode',
                'COL060': 'recovery_mode',
                'COL070': 'protection_mode',
                'COL080': 'destination',
                'COL090': 'db_unique_name',
            },
        ),
        ('STANDBY_CONFIG', 'V$DATAGUARD_CONFIG'): (
            oracle_db.VDataguardConfig,
            {
                'COL010': 'db_unique_name',
            },
        ),
        ('USER_PRIVS', 'CURRENT_CONTAINER'): (
            oracle_db.SysContext,
            {
                'COL010': 'con_id',
                'COL020': 'con_name',
            },
        ),
        ('USER_PRIVS', 'DVSYS.DBA_DV_REALM_AUTH'): (
            oracle_db.DbaDvRealmAuth,
            {
                'COL010': 'realm_name',
                'COL020': 'auth_rule_set_name',
                'COL030': 'auth_options',
            },
        ),
        ('USER_PRIVS', 'ROLE_SYS_PRIVS'): (
            oracle_db.RoleSysPrivs,
            {
                'COL010': 'role',
                'COL020': 'privilege',
            },
        ),
        ('USER_PRIVS', 'USER_ROLE_PRIVS'): (
            oracle_db.UserRolePrivs,
            {
                'COL010': 'username',
                'COL020': 'granted_role',
            },
        ),
        ('USER_PRIVS', 'USER_SYS_PRIVS'): (
            oracle_db.UserSysPrivs,
            {
                'COL010': 'username',
                'COL020': 'privilege',
            },
        ),
        ('V$OPTION', None): (
            oracle_db.VOption,
            {
                'COL010': 'parameter',
                'COL020': 'value',
            },
        ),
        ('V$VERSION', None): (
            oracle_db.VVersion,
            {
                'COL010': 'banner',
            },
        ),
        ('V$VERSION', 'BANNER_FULL'): (
            oracle_db.VVersion,
            {
                'COL010': 'banner_full',
            },
        ),
    },
    'multiple_mappings': {
        ('ACTIVE_DATA_GUARD', '11gr1'): [
            (
                oracle_db.VArchiveDestStatus,
                {
                    'COL020': 'dest_id',
                    'COL030': 'dest_name',
                    'COL040': 'status',
                    'COL050': 'type',
                    'COL060': 'database_mode',
                    'COL070': 'recovery_mode',
                    'COL080': 'destination',
                    'COL090': 'db_unique_name',
                },
            ),
            (
                oracle_db.VParameter,
                {
                    'COL100': 'value',
                },
            ),
        ],
        ('ACTIVE_DATA_GUARD', 'V$BLOCK_CHANGE_TRACKING'): [
            (
                oracle_db.VDatabase,
                {
                    'COL010': 'database_role',
                },
            ),
            (
                oracle_db.VBlockChangeTracking,
                {
                    'COL020': 'status',
                    'COL030': 'filename',
                    'COL040': 'bytes',
                },
            ),
        ],
        ('ADVANCED_COMPRESSION', 'DBA_FLASHBACK_ARCHIVE'): [
            (
                oracle_db.DbaFlashbackArchive,
                {
                    'COL010': 'flashback_archive_name',
                    'COL040': 'retention_in_days',
                    'COL050': 'create_time',
                    'COL060': 'last_purge_time',
                    'COL070': 'status',
                },
            ),
            (
                oracle_db.DbaFlashbackArchiveTs,
                {
                    'COL020': 'tablespace_name',
                    'COL030': 'quota_in_mb',
                },
            ),
        ],
        ('MULTITENANT', 'V$CONTAINERS'): [
            (
                oracle_db.VDatabase,
                {
                    'COL010': 'cdb',
                },
            ),
            (
                oracle_db.VContainers,
                {
                    'COL020': 'con_id',
                    'COL030': 'name',
                    'COL040': 'open_mode',
                    'COL050': 'open_time',
                },
            ),
        ],
        ('OEM', 'MGMT_ADMIN_LICENSES'): [
            (
                oracle_db.MgmtAdminLicenses,
                {
                    'COL010': 'pack_name',
                },
            ),
            (
                oracle_db.MgmtLicenseDefinitions,
                {
                    'COL020': 'pack_label',
                    'COL030': 'target_type',
                    'COL040': 'pack_display_label',
                },
            ),
        ],
        ('OEM', 'MGMT_INV_COMPONENT'): [
            (
                oracle_db.MgmtInvContainer,
                {
                    'COL010': 'container_type',
                    'COL020': 'container_name',
                    'COL030': 'container_location',
                    'COL040': 'oui_platform',
                    'COL050': 'is_clonable',
                },
            ),
            (
                oracle_db.MgmtInvComponent,
                {
                    'COL060': 'name',
                    'COL070': 'version',
                    'COL080': 'description',
                    'COL090': 'external_name',
                    'COL100': 'installed_location',
                    'COL110': 'installer_version',
                    'COL120': 'min_deinstaller_version',
                    'COL130': 'is_top_level',
                    'COL140': 'timestamp',
                },
            ),
        ],
        ('OEM', 'MGMT_LICENSE_CONFIRMATION'): [
            (
                oracle_db.MgmtLicenseConfirmation,
                {
                    'COL010': 'confirmation',
                    'COL020': 'confirmed_by',
                    'COL030': 'confirmed_time',
                },
            ),
            (
                oracle_db.MgmtTargets,
                {
                    'COL040': 'target_name',
                    'COL050': 'target_type',
                    'COL060': 'type_display_name',
                },
            ),
        ],
        ('OEM', 'PACK_FEATURE_USAGE'): [
            (
                oracle_db.MgmtFuRegistrations,
                {
                    'COL010': 'feature_name',
                },
            ),
            (
                oracle_db.MgmtTargets,
                {
                    'COL020': 'target_name',
                    'COL030': 'display_name',
                    'COL040': 'type_display_name',
                    'COL050': 'host_name',
                },
            ),
            (
                oracle_db.MgmtFuStatistics,
                {
                    'COL080': 'detected_samples',
                    'COL090': 'total_samples',
                    'COL100': 'last_usage_date',
                    'COL110': 'first_sample_date',
                    'COL120': 'last_sample_date',
                },
            ),
            (
                oracle_db.MgmtFuLicenseMap,
                {
                    'COL130': 'pack_label',
                    'COL140': 'pack_id',
                    'COL150': 'feature_id',
                },
            ),
        ],
        ('OEM', 'PACK_USAGE'): [
            (
                oracle_db.MgmtFuRegistrations,
                {
                    'COL010': 'feature_name',
                    'COL120': 'feature_id',
                },
            ),
            (
                oracle_db.MgmtTargets,
                {
                    'COL020': 'target_name',
                    'COL030': 'display_name',
                    'COL040': 'type_display_name',
                    'COL050': 'host_name',
                },
            ),
            (
                oracle_db.MgmtFuStatistics,
                {
                    'COL070': 'detected_samples',
                    'COL080': 'total_samples',
                    'COL090': 'last_usage_date',
                    'COL100': 'first_sample_date',
                    'COL110': 'last_sample_date',
                },
            ),
        ],
        ('PARTITIONING', 'DBA_FLASHBACK_ARCHIVE_TABLES+INDEXES+LOBS'): [
            (
                oracle_db.DbaFlashbackArchiveTables,
                {
                    'COL010': 'owner_name',
                    'COL020': 'table_name',
                    'COL030': 'archive_table_name',
                },
            ),
            (
                oracle_db.DbaObjects,
                {
                    'COL040': 'object_type',
                    'COL050': 'owner',
                    'COL060': 'object_name',
                },
            ),
        ],
        ('PARTITIONING', 'OLAP_AWS_SEGMENTS'): [
            (
                oracle_db.DbaAws,
                {
                    'COL010': 'owner',
                    'COL020': 'aw_name',
                    'COL030': 'aw_version',
                },
            ),
            (
                oracle_db.DbaObjects,
                {
                    'COL040': 'object_type',
                    'COL050': 'owner',
                    'COL060': 'object_name',
                },
            ),
        ],
    },
    'related_mappings': {
        ('OEM', 'GRID_CONTROL+11g'): [
            (
                oracle_db.MgmtTargetTypes,
                {
                    'COL010': 'type_display_name',
                },
            ),
            (
                oracle_db.MgmtTargets,
                {
                    'COL020': 'host_name',
                    'COL030': 'target_name',
                    'COL090': 'target_type',
                },
            ),
            (
                oracle_db.MgmtLicenseDefinitions,
                {
                    'COL040': 'pack_display_label',
                    'COL090': 'target_type',
                    'COL100': 'pack_label',
                },
                [
                    (relations.JoinedWith, oracle_db.MgmtTargets),
                ],
            ),
            (
                oracle_db.MgmtLicensedTargets,
                {
                    'COL100': 'pack_name',
                },
                [
                    (relations.JoinedWith, oracle_db.MgmtTargets),
                ],
            ),
            (
                oracle_db.MgmtLicenseConfirmation,
                {
                    'COL070': 'confirmed_time',
                    'COL080': 'confirmed_by',
                },
                [
                    (relations.JoinedWith, oracle_db.MgmtTargets),
                ],
            ),
        ],
    },
    'sub_mappings': {
        ('ADVANCED_SECURITY', 'SECUREFILES_ENCRYPTION'): {
            'DBA_LOBS': (
                oracle_db.DbaLobs,
                {
                    'COL020': 'owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'encrypt',
                    'COL060': 'securefile',
                },
            ),
            'DBA_LOB_PARTITIONS': (
                oracle_db.DbaLobPartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'encrypt',
                    'COL060': 'securefile',
                },
            ),
            'DBA_LOB_SUBPARTITIONS': (
                oracle_db.DbaLobSubpartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'encrypt',
                    'COL060': 'securefile',
                },
            ),
        },
        ('ADVANCED_COMPRESSION', 'TABLE_COMPRESSION'): {
            'DBA_TABLES': (
                oracle_db.DbaTables,
                {
                    'COL020': 'owner',
                    'COL030': 'table_name',
                    'COL050': 'compression',
                    'COL060': 'compress_for',
                },
            ),
            'DBA_TAB_PARTITIONS': (
                oracle_db.DbaTabPartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'partition_name',
                    'COL050': 'compression',
                    'COL060': 'compress_for',
                },
            ),
            'DBA_TAB_SUBPARTITIONS': (
                oracle_db.DbaTabSubpartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'partition_name',
                    'COL050': 'compression',
                    'COL060': 'compress_for',
                },
            ),
        },
        ('ADVANCED_COMPRESSION', 'SECUREFILES_COMPRESSION_AND_DEDUPLICATION'): {
            'DBA_LOBS': (
                oracle_db.DbaLobs,
                {
                    'COL020': 'owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'compression',
                    'COL060': 'deduplication',
                },
            ),
            'DBA_LOB_PARTITIONS': (
                oracle_db.DbaLobPartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'compression',
                    'COL060': 'deduplication',
                },
            ),
            'DBA_LOB_SUBPARTITIONS': (
                oracle_db.DbaLobSubpartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'column_name',
                    'COL050': 'compression',
                    'COL060': 'deduplication',
                },
            ),
        },
        ('DB_IN_MEMORY', 'INMEMORY_ENABLED_TABLES'): {
            'DBA_TABLES': (
                oracle_db.DbaTables,
                {
                    'COL020': 'owner',
                    'COL030': 'table_name',
                    'COL050': 'inmemory',
                    'COL060': 'inmemory_priority',
                },
            ),
            'DBA_TAB_PARTITIONS': (
                oracle_db.DbaTabPartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'partition_name',
                    'COL050': 'inmemory',
                    'COL060': 'inmemory_priority',
                },
            ),
            'DBA_TAB_SUBPARTITIONS': (
                oracle_db.DbaTabSubpartitions,
                {
                    'COL020': 'table_owner',
                    'COL030': 'table_name',
                    'COL040': 'partition_name',
                    'COL050': 'inmemory',
                    'COL060': 'inmemory_priority',
                },
            ),
            'DBA_OBJECT_TABLES': (
                oracle_db.DbaObjectTables,
                {
                    'COL020': 'owner',
                    'COL030': 'table_name',
                    'COL040': 'object_id_type',
                    'COL050': 'inmemory',
                    'COL060': 'inmemory_priority',
                },
            ),
        },
    },
    'feature_usage_statistics_mappings': {
        'model_class': oracle_db.DbaFeatureUsageStatistics,
        'grouping_key': ('name', 'version', 'dbid'),
        'mappings': {
            ('DBA_FEATURE_USAGE_STATISTICS', '10g'): {
                'COL010': 'name',
                'COL020': 'version',
                'COL030': 'detected_usages',
                'COL040': 'total_samples',
                'COL050': 'currently_used',
                'COL060': 'first_usage_date',
                'COL070': 'last_usage_date',
                'COL080': 'last_sample_date',
                'COL090': 'sample_interval',
                'COL100': 'dbid',
            },
            ('DBA_FEATURE_USAGE_STATISTICS', '11g'): {
                'COL010': 'name',
                'COL020': 'version',
                'COL030': 'detected_usages',
                'COL040': 'total_samples',
                'COL050': 'currently_used',
                'COL060': 'first_usage_date',
                'COL070': 'last_usage_date',
                'COL080': 'last_sample_date',
                'COL090': 'sample_interval',
                'COL100': 'dbid',
            },
            ('DBA_FEATURE_USAGE_STATISTICS', '12c'): {
                'COL010': 'name',
                'COL020': 'version',
                'COL030': 'detected_usages',
                'COL040': 'total_samples',
                'COL050': 'currently_used',
                'COL060': 'first_usage_date',
                'COL070': 'last_usage_date',
                'COL080': 'last_sample_date',
                'COL090': 'sample_interval',
                'COL100': 'dbid',
            },
            ('DBA_FEATURE_USAGE_STATISTICS', 'FEATURE_INFO'): {
                'COL010': 'feature_info',
                'COL020': 'name',
                'COL030': 'version',
                'COL040': 'dbid',
            },
        },
    },
}


SECTIONS = [
    {
        'name': 'OPTIONS',
        'header': [
            'COL010',
            'COL020',
            'COL030',
            'COL040',
            'COL050',
            'COL060',
            'COL070',
            'COL080',
            'COL090',
            'COL100',
            'COL110',
            'COL120',
            'COL130',
            'COL140',
            'COL150',
            'COL160',
            'DB_NAME',
            'HOST_NAME',
            'INSTANCE_NAME',
            'MACHINE_ID',
            'OPTION_NAME',
            'OPTION_QUERY',
            'SQL_ERROR_CODE',
            'SQL_ERROR_MESSAGE',
            'TIMESTAMP',
        ],
        'mapping': {
            'COL010': 'COL010',
            'COL020': 'COL020',
            'COL030': 'COL030',
            'COL040': 'COL040',
            'COL050': 'COL050',
            'COL060': 'COL060',
            'COL070': 'COL070',
            'COL080': 'COL080',
            'COL090': 'COL090',
            'COL10': 'COL010',
            'COL100': 'COL100',
            'COL110': 'COL110',
            'COL120': 'COL120',
            'COL130': 'COL130',
            'COL140': 'COL140',
            'COL150': 'COL150',
            'COL160': 'COL160',
            'COL20': 'COL020',
            'COL30': 'COL030',
            'COL40': 'COL040',
            'COL50': 'COL050',
            'COL60': 'COL060',
            'COL70': 'COL070',
            'COL80': 'COL080',
            'COL90': 'COL090',
            'DB_NAME': 'DB_NAME',
            'HOST_NAME': 'HOST_NAME',
            'INSTANCE_NAME': 'INSTANCE_NAME',
            'MACHINE_ID': 'MACHINE_ID',
            'OPTION_NAME': 'OPTION_NAME',
            'OPTION_QUERY': 'OPTION_QUERY',
            'SQL_ERROR_CODE': 'SQL_ERROR_CODE',
            'SQL_ERROR_MESSAGE': 'SQL_ERROR_MESSAGE',
            'SQL_ERR_CODE': 'SQL_ERROR_CODE',
            'SQL_ERR_MESSAGE': 'SQL_ERROR_MESSAGE',
            'TIMESTAMP': 'TIMESTAMP',
        },
        'processor': partial(
            processors.process_options,
            reference_key=('MACHINE_ID', 'DB_NAME', 'TIMESTAMP', 'INSTANCE_NAME'),
            non_empty_columns=NON_EMPTY_COLUMNS,
            **MAPPINGS,
        ),
    },
]
