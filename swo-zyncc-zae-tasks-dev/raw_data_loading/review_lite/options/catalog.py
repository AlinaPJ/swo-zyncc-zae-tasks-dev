# %%
from functools import partial

import regex as re

from zae_data_models import oracle_db, relations

from raw_data_loading import base_processors, validators
from raw_data_loading.review_lite.options import processors, regexes

SECTIONS = [
    {
        'name': 'Visible',
        'regex': regexes.VISIBLE_SECTION,
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Partitioning',
                'regex': regexes.SECTION.format(section='PARTITIONING'),
                'report_upto_here': True,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'Parameter: Partitioning',
                        'regex': regexes.PARAMETER.format(parameter='PARTITIONING'),
                        'processor': processors.process_visible_partitioning_parameter,
                    },
                    {
                        'name': 'Table: DBA Objects',
                        'regex': regexes.TABLE.format(
                            header='OWNER +SEGMENT_TYPE +SEGMENT_NAME +MIN_CREATED +MIN_LAST_DLL_TIME',
                        ),
                        'processor': partial(
                            processors.process_table,
                            model=oracle_db.DbaObjects,
                            mapping={
                                'OWNER': 'owner',
                                'SEGMENT_TYPE': 'object_type',
                                'SEGMENT_NAME': 'object_name',
                                'MIN_CREATED': 'created',
                                'MIN_LAST_DLL_TIME': 'last_ddl_time',
                            },
                        ),
                    },
                    {
                        'name': 'Recycle Bin',
                        'regex': r'^\* Partitioned objects on RECYCLEBIN\n*(?P<content>[\w\W]*?rows? selected)',
                        'valid_if': validators.only_one,
                        'matchers': [
                            {
                                'name': 'Table: Recycle Bin',
                                'regex': regexes.WRAPPED_TABLE.format(
                                    header=r'OWNER[ \n-]+ORIGINAL_NAME[ \n-]+OBJECT_NAME[ \n-]+TYPE[ \n-]+CREATETIME[ \n-]+DROPTIME[ \n-]+PARTITION_NAME[ \n-]+SPACE[ \n-]+CAN[ \n-]+',
                                ),
                                'processor': base_processors.dummy_processor,
                            },
                            {
                                'name': 'Table: Recycle Bin Version 12.2.0.1.0',
                                'regex': regexes.WRAPPED_TABLE.format(
                                    header=r'OWNER[ \n-]+ORIGINAL_NAME[ \n-]+OBJECT_NAME[ \n-]+TYPE[ \n-]+CREATETIME[ \n-]+DROPTIME[ \n-]+PARTITION_NAME[ \n-]+SPACE[ \n-]+CAN_UNDRO[ \n-]+',
                                ),
                                'processor': partial(
                                    processors.process_wrapped_table,
                                    model=oracle_db.DbaRecyclebin,
                                    mapping={
                                        'OWNER': 'owner',
                                        'ORIGINAL_NAME': 'original_name',
                                        'OBJECT_NAME': 'object_name',
                                        'TYPE': 'type',
                                        'CREATETIME': 'createtime',
                                        'DROPTIME': 'droptime',
                                        'PARTITION_NAME': 'partition_name',
                                        'SPACE': 'space',
                                        'CAN_UNDRO': 'can_undrop',
                                    },
                                ),
                            },
                            {
                                'name': 'Table: Recycle Bin empty',
                                'regex': r'no rows selected',
                            },
                        ],
                    },
                ],
            },
            {
                'name': 'RAC',
                'regex': regexes.SECTION.format(section=re.escape('RAC (REAL APPLICATION CLUSTERS)')),
                'report_upto_here': True,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'Parameter: RAC',
                        'regex': regexes.PARAMETER.format(parameter='RAC'),
                        'processor': processors.process_visible_rac_parameter,
                    },
                    {
                        'name': 'Table: Clustered Databases',
                        'regex': regexes.TABLE_NO_COUNT.format(header='INST_ID +NAME +VALUE'),
                        'processor': partial(
                            processors.process_table,
                            model=oracle_db.GvParameter,
                            mapping={
                                'INST_ID': 'inst_id',
                                'NAME': 'name',
                                'VALUE': 'value',
                            },
                        ),
                    },
                    {
                        'name': 'Table: Database Instances',
                        'regex': regexes.DB_INSTANCES,
                        'valid_if': validators.only_one,
                        'matchers': [
                            {
                                'name': 'Table: non-wrapped Database Instances',
                                'regex': regexes.TABLE_NO_COUNT.format(
                                    header='INSTANCE_NAME +HOST_NAME +INST_ID +STATUS',
                                ),
                                'processor': partial(
                                    processors.process_table,
                                    model=oracle_db.GvInstance,
                                    mapping={
                                        'INSTANCE_NAME': 'instance_name',
                                        'HOST_NAME': 'host_name',
                                        'INST_ID': 'inst_id',
                                        'STATUS': 'status',
                                    },
                                ),
                            },
                            {
                                'name': 'Table: wrapped Database Instances',
                                'regex': regexes.WRAPPED_TABLE_NO_COUNT.format(
                                    header=r'[ \n-]+'.join(
                                        [
                                            'INSTANCE_NAME',
                                            'HOST_NAME',
                                            'INST_ID',
                                            'STATUS',
                                            '',
                                        ],
                                    ),
                                ),
                                'processor': partial(
                                    processors.process_wrapped_table,
                                    model=oracle_db.GvInstance,
                                    mapping={
                                        'INSTANCE_NAME': 'instance_name',
                                        'HOST_NAME': 'host_name',
                                        'INST_ID': 'inst_id',
                                        'STATUS': 'status',
                                    },
                                ),
                            },
                        ],
                    },
                ],
            },
            {
                'name': 'DATABASE VAULT',
                'regex': regexes.SECTION.format(section='DATABASE VAULT'),
                'report_upto_here': True,
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'DVSYS user',
                        'regex': regexes.USERNAME.format(username='DVSYS'),
                        'processor': processors.process_user_exists_or_not,
                    },
                    {
                        'name': 'DVF user',
                        'regex': regexes.USERNAME.format(username='DVF'),
                        'processor': processors.process_user_exists_or_not,
                    },
                    {
                        'name': 'Realms created',
                        'regex': r'(?P<count>\d+|No) [Rr]ealms were created',
                        'processor': processors.process_num_realms_created,
                    },
                ],
            },
            {
                'name': 'OEM',
                'regex': regexes.SECTION.format(section=re.escape('OEM (ORACLE ENTERPRISE MANAGER)')),
                'report_upto_here': True,
                'valid_if': validators.only_one,
                'matchers': [
                    {
                        'name': 'OEM Versions Prior to 10.1',
                        'regex': regexes.SUBSECTION.format(
                            subsection=re.escape('CHECKING FOR OEM VERSIONS PRIOR TO 10.1'),
                        ),
                        'matchers': [
                            {
                                'name': 'Instance',
                                'regex': r'^Instance: (?P<instance_name>\w+) on host: (?P<instance_host>\w+)$',
                                'processor': partial(
                                    processors.process_single_instance,
                                    model=oracle_db.VInstance,
                                    mapping={
                                        'instance_name': 'instance_name',
                                        'instance_host': 'host_name',
                                    },
                                ),
                            },
                            {
                                'name': 'There are NO OEM repositories with version prior to 10g on this instance.',
                                'regex': r'There are NO OEM repositories with version prior to 10g on this instance\.',
                            },
                            {
                                'name': 'Schema name',
                                'regex': r'Schema (?P<schema_name>[\w\s]*?)\s+has a repository[\s]+version (?P<version>[\w\.]+),?',
                                'processor': processors.process_schema_version,
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        'name': 'GREPME',
        'regex': regexes.GREPME_SECTION,
        'matchers': [
            {
                'name': section,
                'regex': regexes.GREPME_SUBSECTION.format(section=re.escape(section)),
                'report_upto_here': True,
                'processor': partial(
                    processors.process_grepme_subsection_generic,
                    model=model,
                    mapping=mapping,
                ),
            }
            for section, model, mapping in [
                (
                    'V$VERSION,NULL',
                    oracle_db.VVersion,
                    {
                        10: 'banner',
                    },
                ),
                (
                    'V$OPTION,NULL',
                    oracle_db.VOption,
                    {
                        10: 'parameter',
                        11: 'value',
                    },
                ),
                (
                    'DBA_REGISTRY,>=9i_r2',
                    oracle_db.DbaRegistry,
                    {
                        10: 'comp_name',
                        11: 'version',
                        12: 'status',
                        13: 'modified',
                        14: 'schema_',
                    },
                ),
                (
                    'GV$PARAMETER,NULL',
                    oracle_db.GvParameter,
                    {
                        10: 'inst_id',
                        11: 'name',
                        12: 'value',
                        13: 'isdefault',
                        14: 'description',
                    },
                ),
                (
                    'STANDBY_CONFIG,V$DATAGUARD_CONFIG',
                    oracle_db.VDataguardConfig,
                    {
                        10: 'db_unique_name',
                    },
                ),
                (
                    'STANDBY_CONFIG,V$ARCHIVE_DEST_STATUS',
                    oracle_db.VArchiveDestStatus,
                    {
                        10: 'dest_id',
                        11: 'dest_name',
                        12: 'status',
                        13: 'type',
                        14: 'database_mode',
                        15: 'recovery_mode',
                        16: 'protection_mode',
                        17: 'destination',
                        18: 'db_unique_name',
                    },
                ),
                (
                    'PARTITIONING,PARTITIONED_SEGMENTS',
                    oracle_db.DbaObjects,
                    {
                        10: 'owner',
                        11: 'object_type',
                        12: 'object_name',
                        13: 'created',
                        14: 'last_ddl_time',
                    },
                ),
                (
                    'PARTITIONING,PARTITION_OBJ_RECYCLEBIN',
                    oracle_db.DbaRecyclebin,
                    {
                        10: 'owner',
                        11: 'original_name',
                        12: 'object_name',
                        13: 'type',
                        14: 'createtime',
                        15: 'droptime',
                        16: 'partition_name',
                        17: 'space',
                        18: 'can_undrop',
                    },
                ),
                (
                    'RAC,GV$INSTANCE',
                    oracle_db.GvInstance,
                    {
                        10: 'instance_name',
                        11: 'host_name',
                        12: 'inst_id',
                        13: 'status',
                    },
                ),
                (
                    'ACTIVE_DATA_GUARD,V$DATABASE',
                    oracle_db.VDatabase,
                    {
                        10: 'dbid',
                        11: 'name',
                        12: 'db_unique_name',
                        13: 'open_mode',
                        14: 'database_role',
                        15: 'remote_archive',
                        16: 'dataguard_broker',
                        17: 'guard_status',
                        18: 'platform_name',
                        19: 'created',
                        20: 'controlfile_created',
                    },
                ),
                (
                    'OLAP,OLAPSYS.DBA$OLAP_CUBES',
                    oracle_db.DbaOlapCubes,
                    {
                        10: 'owner',
                        11: 'cube_name',
                        12: 'display_name',
                    },
                ),
                (
                    'OLAP,DBA_CUBES',
                    oracle_db.DbaCubes,
                    {
                        10: 'owner',
                        11: 'cube_name',
                        12: 'aw_name',
                    },
                ),
                (
                    'OLAP,ANALYTIC_WORKSPACES',
                    oracle_db.DbaAws,
                    {
                        10: 'owner',
                        11: 'aw_number',
                        12: 'aw_name',
                        13: 'pagespaces',
                        14: 'generations',
                    },
                ),
                (
                    'DATA_MINING,11g+.DBA_MINING_MODELS',
                    oracle_db.DbaMiningModels,
                    {
                        10: 'owner',
                        11: 'model_name',
                        12: 'mining_function',
                        13: 'algorithm',
                        14: 'creation_date',
                        15: 'build_duration',
                        16: 'model_size',
                    },
                ),
                (
                    'SPATIAL,ALL_SDO_GEOM_METADATA',
                    oracle_db.SdoGeomMetadataTable,
                    {
                        10: 'sdo_owner',
                        11: 'sdo_table_name',
                        12: 'sdo_column_name',
                    },
                ),
                (
                    'SPATIAL,SDO_FEATURE_USAGE',
                    oracle_db.SdoFeatureUsage,
                    {
                        10: 'feature_name',
                        11: 'used',
                    },
                ),
                (
                    'ADVANCED_SECURITY,COLUMN_ENCRYPTION',
                    oracle_db.DbaEncryptedColumns,
                    {
                        10: 'owner',
                        11: 'table_name',
                        12: 'column_name',
                    },
                ),
                (
                    'ADVANCED_SECURITY,TABLESPACE_ENCRYPTION',
                    oracle_db.DbaTablespaces,
                    {
                        10: 'tablespace_name',
                        11: 'encrypted',
                    },
                ),
                (
                    'ADVANCED_COMPRESSION,DBA_FLASHBACK_ARCHIVE_TABLES',
                    oracle_db.DbaFlashbackArchiveTables,
                    {
                        10: 'flashback_archive_name',
                        11: 'owner_name',
                        12: 'table_name',
                        13: 'archive_table_name',
                    },
                ),
                (
                    'ADVANCED_COMPRESSION,DBA_INDEXES.COMPRESSION',
                    oracle_db.DbaIndexes,
                    {
                        10: 'owner',
                        11: 'index_name',
                        12: 'table_owner',
                        13: 'table_name',
                        14: 'compression',
                    },
                ),
                (
                    'DATABASE_VAULT,DVSYS_SCHEMA',
                    oracle_db.DbaUsers,
                    {
                        10: 'username',
                    },
                ),
                (
                    'DATABASE_VAULT,DVF_SCHEMA',
                    oracle_db.DbaUsers,
                    {
                        10: 'username',
                    },
                ),
                (
                    'DATABASE_VAULT,DVSYS.DBA_DV_REALM',
                    oracle_db.DbaDvRealm,
                    {
                        10: 'name',
                        11: 'description',
                        12: 'enabled',
                    },
                ),
                (
                    'DB_IN_MEMORY,GV$IM_SEGMENTS',
                    oracle_db.GvImSegments,
                    {
                        10: 'con_id',
                        11: 'inst_id',
                        12: 'segment_type',
                        13: 'owner',
                        14: 'segment_name',
                        15: 'partition_name',
                        16: 'populate_status',
                        17: 'inmemory_priority',
                        18: 'inmemory_compression',
                    },
                ),
                (
                    'OEM,RUNNING_PROGRAMS',
                    oracle_db.VSession,
                    {
                        10: 'program',
                    },
                ),
                (
                    'OEM,MGMT_VERSIONS',
                    oracle_db.MgmtVersions,
                    {
                        10: 'component_name',
                        11: 'version',
                        12: 'compat_core_version',
                        13: 'component_mode',
                        14: 'status',
                    },
                ),
                (
                    'OEM,MGMT_LICENSES',
                    oracle_db.MgmtLicenses,
                    {
                        10: 'username',
                        11: 'timestamp',
                        12: 'i_agree',
                    },
                ),
                (
                    'OEM,MGMT_TARGETS',
                    oracle_db.MgmtTargets,
                    {
                        10: 'target_name',
                        11: 'host_name',
                        12: 'load_timestamp',
                        13: 'last_load_time',
                        14: 'target_type',
                    },
                ),
                (
                    'OEM,MGMT$TARGET',
                    oracle_db.MgmtTarget,
                    {
                        10: 'target_name',
                        11: 'display_name',
                        12: 'host_name',
                        13: 'target_type',
                        14: 'last_metric_load_time',
                    },
                ),
                (
                    'OEM,SQL_PROFILES',
                    oracle_db.DbaSqlProfiles,
                    {
                        11: 'name',
                        12: 'created',
                        13: 'last_modified',
                        14: 'description',
                        15: 'type',
                        16: 'status',
                    },
                ),
                (
                    'OEM,DBA_ADVISOR_TASKS',
                    oracle_db.DbaAdvisorTasks,
                    {
                        10: 'task_id',
                        11: 'owner',
                        12: 'task_name',
                        13: 'description',
                        14: 'advisor_name',
                        15: 'created',
                        16: 'last_modified',
                        17: 'parent_task_id',
                        18: 'execution_start',
                        19: 'execution_end',
                        20: 'status',
                        21: 'source',
                        22: 'how_created',
                    },
                ),
                (
                    'OEM,DBA_SQLSET',
                    oracle_db.DbaSqlset,
                    {
                        10: 'id',
                        11: 'name',
                        12: 'owner',
                        13: 'created',
                        14: 'last_modified',
                        15: 'statement_count',
                        16: 'description',
                    },
                ),
                (
                    'OEM,DBA_SQLSET_REFERENCES',
                    oracle_db.DbaSqlsetReferences,
                    {
                        10: 'sqlset_id',
                        11: 'sqlset_name',
                        12: 'sqlset_owner',
                        13: 'id',
                        14: 'owner',
                        15: 'created',
                        16: 'description',
                    },
                ),
                (
                    'AUDIT_VAULT*,AVSYS_SCHEMA',
                    oracle_db.DbaUsers,
                    {
                        10: 'username',
                    },
                ),
                (
                    'CONTENT_AND_RECORDS,CONTENT_SCHEMA',
                    oracle_db.DbaUsers,
                    {
                        10: 'username',
                    },
                ),
                (
                    'PATCHES,SYS.REGISTRY$HISTORY',
                    oracle_db.RegistryHistory,
                    {
                        10: 'action_time',
                        11: 'action',
                        12: 'namespace',
                        13: 'version',
                        14: 'id',
                        15: 'comments',
                    },
                ),
                (
                    'CPU_CORES_SOCKETS,10g_r2.V$LICENSE',
                    oracle_db.VLicense,
                    {
                        10: 'sessions_highwater',
                        11: 'cpu_count_current',
                        12: 'cpu_core_count_current',
                        13: 'cpu_socket_count_current',
                        14: 'cpu_count_highwater',
                        15: 'cpu_core_count_highwater',
                        16: 'cpu_socket_count_highwater',
                    },
                ),
                (
                    'DBA_CPU_USAGE_STATISTICS,DBA_CPU_USAGE_STATISTICS',
                    oracle_db.DbaCpuUsageStatistics,
                    {
                        10: 'version',
                        11: 'timestamp',
                        12: 'cpu_count',
                        13: 'cpu_core_count',
                        14: 'cpu_socket_count',
                    },
                ),
                (
                    'EXTRA_INFO,V$LICENSE',
                    oracle_db.VLicense,
                    {
                        10: 'sessions_max',
                        11: 'sessions_warning',
                        12: 'sessions_current',
                        13: 'sessions_highwater',
                        14: 'users_max',
                    },
                ),
                (
                    'EXTRA_INFO,V$SESSION',
                    oracle_db.VSession,
                    {
                        10: 'sid',
                        11: 'serial',
                        12: 'username',
                        13: 'command',
                        14: 'status',
                        15: 'server',
                        16: 'schemaname',
                        17: 'osuser',
                        18: 'process',
                        19: 'machine',
                        20: 'terminal',
                        21: 'program',
                        22: 'type',
                        23: 'module',
                        24: 'action',
                        25: 'client_info',
                        26: 'last_call_et',
                        27: 'logon_time',
                    },
                ),
                (
                    'USER_PRIVS,USER_SYS_PRIVS',
                    oracle_db.UserSysPrivs,
                    {
                        10: 'username',
                        11: 'privilege',
                    },
                ),
                (
                    'USER_PRIVS,USER_ROLE_PRIVS',
                    oracle_db.UserRolePrivs,
                    {
                        10: 'username',
                        11: 'granted_role',
                    },
                ),
                (
                    'USER_PRIVS,ROLE_SYS_PRIVS',
                    oracle_db.RoleSysPrivs,
                    {
                        10: 'role',
                        11: 'privilege',
                    },
                ),
                (
                    'USER_PRIVS,DVSYS.DBA_DV_REALM_AUTH',
                    oracle_db.DbaDvRealmAuth,
                    {
                        10: 'realm_name',
                        11: 'auth_rule_set_name',
                        12: 'auth_options',
                    },
                ),
                (
                    'USER_PRIVS,CURRENT_CONTAINER',
                    oracle_db.SysContext,
                    {
                        10: 'con_id',
                        11: 'con_name',
                    },
                ),
            ]
        ]
        + [
            {
                'name': 'REVIEW_LITE, VERSION',
                'regex': regexes.GREPME_SUBSECTION.format(section='REVIEW_LITE,VERSION'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.VInstance,
                            {
                                1: 'host_name',
                                # 2: 'instance_name',
                                # decided not to save the instance name as it sometimes contains a "~"
                                # followed by the container name in this location; the correct instance
                                # name is being read from the summary.csv file
                                # TODO: process this correctly here as well in the future
                            },
                        ),
                        (
                            oracle_db.Dual,
                            {
                                3: 'sysdate',
                            },
                        ),
                        (
                            oracle_db.VDatabase,
                            {
                                5: 'name',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'DBA_FEATURE_USAGE_STATISTICS',
                'regex': regexes.DBA_FUS,
                'report_upto_here': True,
                'processor': partial(
                    processors.process_dba_fus,
                    model=oracle_db.DbaFeatureUsageStatistics,
                    mapping={
                        'name': 'name',
                        'version': 'version',
                        'detected_usages': 'detected_usages',
                        'total_samples': 'total_samples',
                        'currently_used': 'currently_used',
                        'first_usage_date': 'first_usage_date',
                        'last_usage_date': 'last_usage_date',
                        'last_sample_date': 'last_sample_date',
                        'sample_interval': 'sample_interval',
                        'dbid': 'dbid',
                        'feature_info': 'feature_info',
                    },
                ),
            },
            {
                'name': 'PARTITIONING, OLAP_AWS_SEGMENTS',
                'regex': regexes.GREPME_SUBSECTION.format(section='PARTITIONING,OLAP_AWS_SEGMENTS'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.DbaAws,
                            {
                                10: 'owner',
                                11: 'aw_name',
                                12: 'aw_version',
                            },
                        ),
                        (
                            oracle_db.DbaObjects,
                            {
                                13: 'object_type',
                                14: 'owner',
                                15: 'object_name',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'PARTITIONING, DBA_FLASHBACK_ARCHIVE_TABLES+INDEXES+LOBS',
                'regex': regexes.GREPME_SUBSECTION.format(
                    section='PARTITIONING,DBA_FLASHBACK_ARCHIVE_TABLES+INDEXES+LOBS',
                ),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.DbaFlashbackArchiveTables,
                            {
                                10: 'owner_name',
                                11: 'table_name',
                                12: 'archive_table_name',
                            },
                        ),
                        (
                            oracle_db.DbaObjects,
                            {
                                13: 'object_type',
                                14: 'owner',
                                15: 'object_name',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'MULTITENANT, V$CONTAINERS',
                'regex': regexes.GREPME_SUBSECTION.format(section=re.escape('MULTITENANT,V$CONTAINERS')),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.VDatabase,
                            {
                                10: 'cdb',
                            },
                        ),
                        (
                            oracle_db.VContainers,
                            {
                                11: 'con_id',
                                12: 'name',
                                13: 'open_mode',
                                14: 'open_time',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'ACTIVE_DATA_GUARD, 11gr1',
                'regex': regexes.GREPME_SUBSECTION.format(section='ACTIVE_DATA_GUARD,11gr1'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.VArchiveDestStatus,
                            {
                                11: 'dest_id',
                                12: 'dest_name',
                                13: 'status',
                                14: 'type',
                                15: 'database_mode',
                                16: 'recovery_mode',
                                17: 'destination',
                                18: 'db_unique_name',
                            },
                        ),
                        (
                            oracle_db.VParameter,
                            {
                                19: 'value',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'ACTIVE_DATA_GUARD, V$BLOCK_CHANGE_TRACKING',
                'regex': regexes.GREPME_SUBSECTION.format(
                    section=re.escape('ACTIVE_DATA_GUARD,V$BLOCK_CHANGE_TRACKING'),
                ),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.VDatabase,
                            {
                                10: 'database_role',
                            },
                        ),
                        (
                            oracle_db.VBlockChangeTracking,
                            {
                                11: 'status',
                                12: 'filename',
                                13: 'bytes',
                            },
                        ),
                    ],
                ),
            },
            *[
                {
                    'name': f'Count rows for {section.replace(",", ", ")}',
                    'regex': regexes.COUNT.format(section=re.escape(section)),
                    'report_upto_here': True,
                    'processor': partial(
                        processors.save_number_of_rows,
                        owner=owner,
                        table_name=table_name,
                    ),
                }
                for section, owner, table_name in [
                    ('DATA_MINING,09i.ODM_MINING_MODEL', 'ODM', 'ODM_MINING_MODEL'),
                    ('DATA_MINING,10gv1.DM$OBJECT', 'DMSYS', 'DM$OBJECT'),
                    ('DATA_MINING,10gv1.DM$MODEL', 'DMSYS', 'DM$MODEL'),
                    ('DATA_MINING,10gv2.DM$P_MODEL', 'DMSYS', 'DM$P_MODEL'),
                    ('DATA_MINING,11g.DM$P_MODEL', 'SYS', 'MODEL$'),
                    ('LABEL_SECURITY,LBAC$POLT_COUNT', 'LBACSYS', 'LBAC$POLT'),
                    ('OEM,MGMT_TARGETS', 'SYSMAN', 'MGMT_TARGETS'),
                    ('OEM,MGMT$TARGET', '', 'MGMT$TARGET'),
                    ('CONTENT_DATABASE,ODM_DOCUMENT', '', 'ODM_DOCUMENT'),
                    ('RECORDS_DATABASE,ODM_RECORD', '', 'ODM_RECORD'),
                    ('OEM,SQL_PROFILES', '', 'DBA_SQL_PROFILES'),
                    ('OEM,DBA_SQLSET_REFERENCES', '', 'DBA_SQLSET_REFERENCES'),
                    ('OEM,DBA_SQLSET', '', 'DBA_SQLSET'),
                ]
            ],
            {
                'name': 'ADVANCED_SECURITY, SECUREFILES_ENCRYPTION',
                'regex': regexes.GREPME_SUBSECTION.format(section='ADVANCED_SECURITY,SECUREFILES_ENCRYPTION'),
                'report_upto_here': True,
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'DBA_LOBS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOBS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobs,
                            mapping={
                                11: 'owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'encrypt',
                                15: 'securefile',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_LOB_PARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOB_PARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobPartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'encrypt',
                                15: 'securefile',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_LOB_SUBPARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOB_SUBPARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobSubpartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'encrypt',
                                15: 'securefile',
                            },
                        ),
                    },
                    {
                        'name': 'ADVANCED_SECURITY, SECUREFILES_ENCRYPTION - Valid with NO ROWS',
                        'regex': regexes.NO_ROWS.format(section='ADVANCED_SECURITY,SECUREFILES_ENCRYPTION'),
                    },
                ],
            },
            {
                'name': 'ADVANCED_COMPRESSION, TABLE_COMPRESSION',
                'regex': regexes.GREPME_SUBSECTION.format(section='ADVANCED_COMPRESSION,TABLE_COMPRESSION'),
                'report_upto_here': True,
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'DBA_TABLES',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TABLES'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTables,
                            mapping={
                                11: 'owner',
                                12: 'table_name',
                                14: 'compression',
                                15: 'compress_for',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_TAB_PARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TAB_PARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTabPartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'partition_name',
                                14: 'compression',
                                15: 'compress_for',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_TAB_SUBPARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TAB_SUBPARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTabSubpartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'partition_name',
                                14: 'compression',
                                15: 'compress_for',
                            },
                        ),
                    },
                    {
                        'name': 'ADVANCED_COMPRESSION, TABLE_COMPRESSION - Valid with NO ROWS',
                        'regex': regexes.NO_ROWS.format(section='ADVANCED_COMPRESSION,TABLE_COMPRESSION'),
                    },
                ],
            },
            {
                'name': 'ADVANCED_COMPRESSION, SECUREFILES_COMPRESSION_AND_DEDUPLICATION',
                'regex': regexes.GREPME_SUBSECTION.format(
                    section='ADVANCED_COMPRESSION,SECUREFILES_COMPRESSION_AND_DEDUPLICATION',
                ),
                'report_upto_here': True,
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'DBA_LOBS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOBS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobs,
                            mapping={
                                11: 'owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'compression',
                                15: 'deduplication',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_LOB_PARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOB_PARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobPartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'compression',
                                15: 'deduplication',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_LOB_SUBPARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_LOB_SUBPARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaLobSubpartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'column_name',
                                14: 'compression',
                                15: 'deduplication',
                            },
                        ),
                    },
                    {
                        'name': 'ADVANCED_COMPRESSION, SECUREFILES_COMPRESSION_AND_DEDUPLICATION - Valid with NO ROWS',
                        'regex': regexes.NO_ROWS.format(
                            section='ADVANCED_COMPRESSION,SECUREFILES_COMPRESSION_AND_DEDUPLICATION',
                        ),
                    },
                ],
            },
            {
                'name': 'ADVANCED_COMPRESSION, DBA_FLASHBACK_ARCHIVE',
                'regex': regexes.GREPME_SUBSECTION.format(section='ADVANCED_COMPRESSION,DBA_FLASHBACK_ARCHIVE'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.DbaFlashbackArchive,
                            {
                                10: 'flashback_archive_name',
                                13: 'retention_in_days',
                                14: 'create_time',
                                15: 'last_purge_time',
                                16: 'status',
                            },
                        ),
                        (
                            oracle_db.DbaFlashbackArchiveTs,
                            {
                                11: 'tablespace_name',
                                12: 'quota_in_mb',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'DB_IN_MEMORY, INMEMORY_ENABLED_TABLES',
                'regex': regexes.GREPME_SUBSECTION.format(section='DB_IN_MEMORY,INMEMORY_ENABLED_TABLES'),
                'report_upto_here': True,
                'valid_if': any,
                'matchers': [
                    {
                        'name': 'DBA_TABLES',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TABLES'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTables,
                            mapping={
                                11: 'owner',
                                12: 'table_name',
                                14: 'inmemory',
                                15: 'inmemory_priority',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_TAB_PARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TAB_PARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTabPartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'partition_name',
                                14: 'inmemory',
                                15: 'inmemory_priority',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_TAB_SUBPARTITIONS',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_TAB_SUBPARTITIONS'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaTabSubpartitions,
                            mapping={
                                11: 'table_owner',
                                12: 'table_name',
                                13: 'partition_name',
                                14: 'inmemory',
                                15: 'inmemory_priority',
                            },
                        ),
                    },
                    {
                        'name': 'DBA_OBJECT_TABLES',
                        'regex': regexes.GREPME_SUB_SUBSECTION.format(section='DBA_OBJECT_TABLES'),
                        'processor': partial(
                            processors.process_grepme_subsection_generic,
                            model=oracle_db.DbaObjectTables,
                            mapping={
                                11: 'owner',
                                12: 'table_name',
                                13: 'object_id_type',
                                14: 'inmemory',
                                15: 'inmemory_priority',
                            },
                        ),
                    },
                    {
                        'name': 'DB_IN_MEMORY,INMEMORY_ENABLED_TABLES - Valid with NO ROWS',
                        'regex': regexes.NO_ROWS.format(section='DB_IN_MEMORY,INMEMORY_ENABLED_TABLES'),
                    },
                ],
            },
            {
                'name': 'OEM, REPOSITORY',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,(NO_)?REPOSITORY'),
                'report_upto_here': True,
                'valid_if': validators.only_one,
                'matchers': [
                    {
                        'name': 'OEM Repositories',
                        'regex': r'Schema (?P<schema_name>[\w\s]*?)\s+has a repository[\s]+version (?P<version>[\w\.]+),?',
                        'processor': processors.process_schema_version,
                    },
                    {
                        'name': 'NO OEM Repositories',
                        'regex': r'There are NO OEM repositories with version prior to 10g on this instance - (?P<instance>.*) on host (?P<host>.*),',
                        'processor': processors.process_instance_host,
                    },
                ],
            },
            {
                'name': 'OEM, MGMT_INV_COMPONENT',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,MGMT_INV_COMPONENT'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.MgmtInvContainer,
                            {
                                10: 'container_type',
                                11: 'container_name',
                                12: 'container_location',
                                13: 'oui_platform',
                                14: 'is_clonable',
                            },
                        ),
                        (
                            oracle_db.MgmtInvComponent,
                            {
                                15: 'name',
                                16: 'version',
                                17: 'description',
                                18: 'external_name',
                                19: 'installed_location',
                                20: 'installer_version',
                                21: 'min_deinstaller_version',
                                22: 'is_top_level',
                                23: 'timestamp',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'OEM, MGMT_ADMIN_LICENSES',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,MGMT_ADMIN_LICENSES'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.MgmtAdminLicenses,
                            {
                                10: 'pack_name',
                            },
                        ),
                        (
                            oracle_db.MgmtLicenseDefinitions,
                            {
                                11: 'pack_label',
                                12: 'target_type',
                                13: 'pack_display_label',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'OEM, GRID_CONTROL+11g',
                'regex': regexes.GREPME_SUBSECTION.format(section=re.escape('OEM,GRID_CONTROL+11g')),
                'processor': partial(
                    processors.process_grepme_oem_gridcontrol_11g,
                    mappings=[
                        (
                            oracle_db.MgmtTargetTypes,
                            {
                                10: 'type_display_name',
                            },
                        ),
                        (
                            oracle_db.MgmtTargets,
                            {
                                11: 'host_name',
                                12: 'target_name',
                                18: 'target_type',
                            },
                        ),
                        (
                            oracle_db.MgmtLicenseDefinitions,
                            {
                                13: 'pack_display_label',
                                18: 'target_type',
                                19: 'pack_label',
                            },
                            [
                                (relations.JoinedWith, oracle_db.MgmtTargets),
                            ],
                        ),
                        (
                            oracle_db.MgmtLicensedTargets,
                            {
                                19: 'pack_name',
                            },
                            [
                                (relations.JoinedWith, oracle_db.MgmtTargets),
                            ],
                        ),
                        (
                            oracle_db.MgmtLicenseConfirmation,
                            {
                                16: 'confirmed_time',
                                17: 'confirmed_by',
                            },
                            [
                                (relations.JoinedWith, oracle_db.MgmtTargets),
                            ],
                        ),
                    ],
                ),
            },
            {
                'name': 'OEM, MGMT_LICENSE_CONFIRMATION',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,MGMT_LICENSE_CONFIRMATION'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.MgmtLicenseConfirmation,
                            {
                                10: 'confirmation',
                                11: 'confirmed_by',
                                12: 'confirmed_time',
                            },
                        ),
                        (
                            oracle_db.MgmtTargets,
                            {
                                13: 'target_name',
                                14: 'target_type',
                                15: 'type_display_name',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'OEM, PACK_USAGE',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,PACK_USAGE'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.MgmtFuRegistrations,
                            {
                                10: 'feature_name',
                                21: 'feature_id',
                            },
                        ),
                        (
                            oracle_db.MgmtTargets,
                            {
                                11: 'target_name',
                                12: 'display_name',
                                13: 'type_display_name',
                                14: 'host_name',
                            },
                        ),
                        (
                            oracle_db.MgmtFuStatistics,
                            {
                                16: 'detected_samples',
                                17: 'total_samples',
                                18: 'last_usage_date',
                                19: 'first_sample_date',
                                20: 'last_sample_date',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'OEM, PACK_FEATURE_USAGE',
                'regex': regexes.GREPME_SUBSECTION.format(section='OEM,PACK_FEATURE_USAGE'),
                'processor': partial(
                    processors.process_grepme_subsection_generic_mappings,
                    mappings=[
                        (
                            oracle_db.MgmtFuRegistrations,
                            {
                                10: 'feature_name',
                            },
                        ),
                        (
                            oracle_db.MgmtTargets,
                            {
                                11: 'target_name',
                                12: 'display_name',
                                13: 'type_display_name',
                                14: 'host_name',
                            },
                        ),
                        (
                            oracle_db.MgmtFuStatistics,
                            {
                                17: 'detected_samples',
                                18: 'total_samples',
                                19: 'last_usage_date',
                                20: 'first_sample_date',
                                21: 'last_sample_date',
                            },
                        ),
                        (
                            oracle_db.MgmtFuLicenseMap,
                            {
                                22: 'pack_label',
                                23: 'pack_id',
                                24: 'feature_id',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'OWB REPOSITORY',
                'regex': regexes.GREPME_SUBSECTION.format(section='OWB,REPOSITORY'),
                'report_upto_here': True,
                'valid_if': validators.only_one,
                'matchers': [
                    {
                        'name': 'OWB Schema exists',
                        'regex': regexes.OWB_REPOSITORY,
                        'processor': processors.save_owb_repository,
                    },
                ],
            },
            {
                'name': 'USER_PRIVS, USER',
                'regex': r',USER_PRIVS,USER,,,(?P<user>.*),',
                'report_upto_here': True,
                'processor': processors.process_script_user,
            },
        ],
    },
]
