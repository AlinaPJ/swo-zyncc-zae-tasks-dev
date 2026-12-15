# %%
from functools import partial

from zae_data_models import infrastructure, oracle_db, relations

from inventory.features import DbFeatureName
from shared import raw_paths
from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.oracle_db import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'AbstractMachine from VInstance',
        'model_class': oracle_db.VInstance,
        'validators': {'host_name': base_validators.host_name},
        'transformers': {'host_name': base_transformers.process_host_name},
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.AbstractMachine,
        ),
    },
    # Software Inventory Infrastructure
    {
        'name': 'OS (SoftwareComponent) from VVersion',
        'model_class': oracle_db.VVersion,
        'filters': {
            'banner__like': 'TNS for%',
        },
        'validators': {
            'banner': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.operating_system.VERSIONS,
                table_name='operating_system.VERSIONS',
            ),
        },
        'transformers': {
            'banner': partial(base_transformers.lookup, table=lookup_tables.operating_system.VERSIONS),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    {
        'name': 'Database (SoftwareComponent) from VVersion.BANNER',
        'model_class': oracle_db.VVersion,
        'filters': {
            'banner__ne': None,
            'banner_full': None,
        },
        'validators': {
            'banner': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='database.SOFTWARE_COMPONENTS',
            ),
            '_id': validators.oracle_glas_no_banner_full_entry_same_reference_key,
        },
        'transformers': {
            'banner': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    {
        'name': 'Database (SoftwareComponent) from VVersion.BANNER_FULL',
        'model_class': oracle_db.VVersion,
        'filters': {
            'banner_full__ne': None,
        },
        'validators': {
            'banner_full': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.SOFTWARE_COMPONENTS,
                table_name='database.SOFTWARE_COMPONENTS',
            ),
        },
        'transformers': {
            'banner_full': partial(base_transformers.lookup, table=lookup_tables.database.SOFTWARE_COMPONENTS),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.SoftwareComponent,
            tos=[(relations.IsOn, infrastructure.AbstractMachine)],
        ),
    },
    # Databases
    {
        'name': 'Database from VDatabase',
        'model_class': oracle_db.VDatabase,
        'filters': {
            'dbid__ne': None,
        },
        'validators': {
            '_id': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('dbid',),
                dbid__ne=None,
            ),
            'dbid': base_validators.is_integer,
            'name': base_validators.is_not_none,
            'database_role': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.ROLES,
                table_name='database.ROLES',
            ),
        },
        'transformers': {
            'dbid': partial(base_transformers.make_integer, field_name='db_id'),
            'name': partial(base_transformers.make_lowercase, field_name='name'),
            'db_unique_name': partial(base_transformers.make_lowercase, field_name='db_unique_name', allow_none=True),
            'database_role': partial(base_transformers.lookup, table=lookup_tables.database.ROLES),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
            tos=[(relations.IsConnected, infrastructure.DbInstance)],
        ),
    },
    # Database Instances
    {
        'name': 'DbInstance from VInstance',
        'model_class': oracle_db.VInstance,
        'filters': {
            'instance_name__ne': None,
        },
        'validators': {
            'instance_name': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('instance_name',),
                instance_name__ne=None,
            ),
        },
        'transformers': {
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.DbInstance,
            froms=[(infrastructure.SoftwareComponent, relations.Has)],
        ),
    },
    # Pluggable Databases
    {
        'name': 'Contained Database from SysContext',
        'model_class': oracle_db.SysContext,
        'filters': {
            'cdb_name': None,
            'con_id': None,
            'con_name__ne': None,
        },
        'transformers': {
            'con_name': transformers.get_database_name,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
            froms=[(infrastructure.Database, relations.Contains)],
        ),
    },
    {
        'name': 'Contained Database from SysContext',
        'model_class': oracle_db.SysContext,
        'filters': {
            'cdb_name__ne': None,
        },
        'validators': {
            'cdb_name': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('cdb_name', 'con_name'),
                cdb_name__ne=None,
            ),
        },
        'transformers': {
            'con_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
            froms=[(infrastructure.Database, relations.Contains)],
        ),
    },
    {
        'name': 'non-CDB Database from VContainers',
        'model_class': oracle_db.VContainers,
        'filters': {
            'dbid': None,
            'con_id': '0',
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
        ),
    },
    {
        'name': 'Contained Database from VContainers',
        'model_class': oracle_db.VContainers,
        'filters': {
            'dbid': None,
            'con_id__ne': '0',
            'name__ne': None,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
            froms=[(infrastructure.Database, relations.Contains)],
        ),
    },
    {
        'name': 'Database from VContainers',
        'model_class': oracle_db.VContainers,
        'filters': {
            'dbid__ne': None,
        },
        'validators': {
            '_id': validators.at_least_one_container_with_dbid_of_database,
            '_evidence_set_id': validators.check_for_non_cdb_mode,
            'dbid': base_validators.is_integer,
        },
        'transformers': {
            'name': partial(base_transformers.make_lowercase, field_name='name'),
            'dbid': partial(base_transformers.noop, field_name='db_id'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.Database,
            froms=[(infrastructure.Database, relations.Contains)],
        ),
    },
    {
        'name': 'Database from DbaPdbs',
        'model_class': oracle_db.DbaPdbs,
        'filters': {
            'foreign_cdb_dbid__ne': None,
        },
        'validators': {
            'dbid': base_validators.is_integer,
            'foreign_cdb_dbid': base_validators.is_integer,
        },
        'transformers': {
            'pdb_name': partial(base_transformers.make_lowercase, field_name='name'),
            'dbid': partial(base_transformers.noop, field_name='db_id'),
            'foreign_cdb_dbid': partial(base_transformers.noop, field_name='db_id'),
        },
        'loader': loaders.store_database_from_dba_pdbs,
    },
    # Building Oracle Enterprise Manager (OEM) information
    {
        'name': 'SoftwareComponent, AbstractMachine, and DbInstance from MgmtTargets',
        'model_class': oracle_db.MgmtTargets,
        'filters': {
            'host_name__ne': None,
            'target_type__ne': None,
        },
        'validators': {
            'target_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.target_types.TARGET_TYPES,
                table_name='target_types.TARGET_TYPES',
            ),
            'host_name': base_validators.host_name,
            'load_timestamp': base_validators.is_date_or_null,
            'last_load_time': base_validators.is_date_or_null,
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'target_name': partial(base_transformers.make_lowercase, field_name='name'),
            'target_type': partial(base_transformers.lookup, table=lookup_tables.target_types.TARGET_TYPES),
            'load_timestamp': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.load_time.RELIABILITIES,
                field_name='reliability',
            ),
            'last_load_time': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.load_time.RELIABILITIES,
                field_name='reliability',
            ),
        },
        'loader': loaders.store_records_from_mgmt_targets,
    },
    {
        'name': 'SoftwareComponent, AbstractMachine, and DbInstance from MgmtTarget',
        'model_class': oracle_db.MgmtTarget,
        'validators': {
            'target_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.target_types.TARGET_TYPES,
                table_name='target_types.TARGET_TYPES',
            ),
            'host_name': base_validators.host_name,
            'last_metric_load_time': base_validators.is_date_or_null,
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'target_name': partial(base_transformers.make_lowercase, field_name='name'),
            'target_type': partial(base_transformers.lookup, table=lookup_tables.target_types.TARGET_TYPES),
            'last_metric_load_time': partial(
                base_transformers.lookup_datetime_range_table,
                table=lookup_tables.load_time.RELIABILITIES,
                field_name='reliability',
            ),
        },
        'loader': loaders.store_records_from_mgmt_targets,
    },
    # This is for pack access granted - keeping this in case we want to report that in the future
    # {
    #     'name': 'OemFeature from MgmtTargets and MgmtLicensedTargets',
    #     'model_class': oracle_db.MgmtLicensedTargets,
    #     'filters': {
    #         path_creator(relations.JoinedWith, TO, oracle_db.MgmtTargets, 'target_type'): 'oracle_database',
    #     },
    #     'validators': {
    #         'pack_name': partial(
    #             base_validators.is_in_lookup_table,
    #             table=lookup_tables.oracle_software_configurations.PACK_LABELS,
    #             table_name='oracle_software_configurations.PACK_LABELS',
    #         ),
    #     },
    #     'transformers': {
    #         'pack_name': partial(base_transformers.lookup, table=lookup_tables.oracle_software_configurations.PACK_LABELS),
    #     },
    #     'loader': loaders.store_records_from_mgmt_licensed_targets,
    # },
    {
        'name': 'OemFeature from MgmtLicenseDefinitions and MgmtLicenseConfirmation',
        'model_class': oracle_db.MgmtLicenseDefinitions,
        'filters': {
            raw_paths.OracleDbSiblingLookup.to_mgmt_targets_to_mgmt_license_confirmation_confirmed_time_notin: (
                '',
                None,
            ),
        },
        'validators': {
            'pack_label': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.oracle_software_configurations.PACK_LABELS,
                table_name='oracle_software_configurations.PACK_LABELS',
            ),
        },
        'transformers': {
            'pack_label': partial(
                base_transformers.lookup,
                table=lookup_tables.oracle_software_configurations.PACK_LABELS,
            ),
        },
        'loader': loaders.store_records_from_mgmt_licensed_targets,
    },
    # RAC Instances
    {
        'name': 'DbInstance from GvInstance.VERSION_FULL',
        'model_class': oracle_db.GvInstance,
        'filters': {
            'version_full__ne': None,
        },
        'validators': {
            'host_name': validators.check_host_name,
            'version_full': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.ORACLE_DATABASE_VERSIONS,
                table_name='database.ORACLE_DATABASE_VERSIONS',
            ),
            'status': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.STATUS,
                table_name='database.STATUS',
            ),
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'status': partial(base_transformers.lookup, table=lookup_tables.database.STATUS),
            '_id': partial(
                base_transformers.count_records_in_same_evidence_set,
                field_name='number_of_records',
                parallel='YES',
            ),
        },
        'loader': loaders.rac_instances,
    },
    {
        'name': 'DbInstance from GvInstance.VERSION',
        'model_class': oracle_db.GvInstance,
        'filters': {
            'version_full': None,
            'version__ne': None,
        },
        'validators': {
            'host_name': validators.check_host_name,
            'version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.ORACLE_DATABASE_VERSIONS,
                table_name='database.ORACLE_DATABASE_VERSIONS',
            ),
            'status': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.STATUS,
                table_name='database.STATUS',
            ),
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'status': partial(base_transformers.lookup, table=lookup_tables.database.STATUS),
            '_id': partial(
                base_transformers.count_records_in_same_evidence_set,
                field_name='number_of_records',
                parallel='YES',
            ),
        },
        'loader': loaders.rac_instances,
    },
    # Instances through GvInstance without a version field
    {
        'name': 'DbInstance from GvInstance',
        'model_class': oracle_db.GvInstance,
        'filters': {
            'version_full': None,
            'version': None,
        },
        'validators': {
            'host_name': validators.check_host_name,
            'status': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database.STATUS,
                table_name='database.STATUS',
            ),
        },
        'transformers': {
            'host_name': base_transformers.process_host_name,
            'instance_name': partial(base_transformers.make_lowercase, field_name='name'),
            'status': partial(base_transformers.lookup, table=lookup_tables.database.STATUS),
        },
        'loader': loaders.gv_instance_information,
    },
    # Active Data Guard
    {
        'name': 'Active data guard DbFeature from VArchiveDestStatus',
        'model_class': oracle_db.VArchiveDestStatus,
        'filters': {
            'recovery_mode__like': 'MANAGED%',
            'status': 'VALID',
            'database_mode': 'OPEN_READ-ONLY',
        },
        'loader': loaders.store_active_data_guard_for_archive,
    },
    {
        'name': 'Active data guard DbFeature from VDatabase',
        'model_class': oracle_db.VDatabase,
        'filters': {
            'open_mode': 'READ ONLY WITH APPLY',
            'database_role': 'PHYSICAL STANDBY',
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name=DbFeatureName.ACTIVE_DATA_GUARD_REAL_TIME_QUERY_ON_PHYSICAL_STANDBY.value,
        ),
    },
]

FEATURES_TRANSFORMATIONS = [
    # Database Features
    {
        'name': 'DbFeature from VOption',
        'model_class': oracle_db.VOption,
        'validators': {
            'parameter': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database_features.DATABASE_FEATURE_OPTIONS,
                table_name='database_features.DATABASE_FEATURE_OPTIONS',
            ),
            'value': base_validators.is_boolean,
        },
        'transformers': {
            'parameter': partial(
                base_transformers.lookup,
                table=lookup_tables.database_features.DATABASE_FEATURE_OPTIONS,
            ),
            'value': partial(transformers.decode_v_option_value, field_name='used'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.DbFeature,
            tos=[(relations.BelongsTo, infrastructure.Database)],
        ),
    },
    {
        'name': 'DbFeature from DbaFeatureUsageStatistics',
        'model_class': oracle_db.DbaFeatureUsageStatistics,
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database_features.DBA_FEATURE_USAGE_STATISTICS,
                table_name='database_features.DBA_FEATURE_USAGE_STATISTICS',
            ),
            'version': validators.is_standard_database_version,
            'detected_usages': base_validators.is_integer,
            'total_samples': base_validators.is_integer,
            'currently_used': base_validators.is_boolean,
            'first_usage_date': partial(
                base_validators.value_in_past_and_before_field,
                comparison_field='last_usage_date',
            ),
            'last_usage_date': partial(
                base_validators.value_in_past_and_before_field,
                comparison_field='last_sample_date',
            ),
            'last_sample_date': base_validators.is_date_in_the_past,
            'dbid': base_validators.is_integer,
        },
        'transformers': {
            'name': partial(
                base_transformers.lookup,
                table=lookup_tables.database_features.DBA_FEATURE_USAGE_STATISTICS,
            ),
            'last_usage_date': transformers.usage_conclusion,
        },
        # Actual know the dbid, could be used when creating the related Database
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.DbFeature,
            tos=[(relations.BelongsTo, infrastructure.Database)],
        ),
    },
    # Pluggable Databases
    {
        'name': 'Multitenant DbFeature from DbaTables',
        'model_class': oracle_db.DbaTables,
        'filters': {
            'table_name': 'DBA_PDBS',
        },
        'loader': loaders.store_database_feature_usage,
    },
    {
        'name': 'Used DbFeature based on DbaTables',
        'model_class': oracle_db.DbaTables,
        'filters': {
            'num_rows__ne': None,
        },
        'validators': {
            'num_rows': partial(base_validators.is_integer, allow_negative=True),
            'table_name': partial(
                base_validators.is_in_lookup_table_tuple_soft,
                table=lookup_tables.database.DBA_TABLES_TABLE_NAME,
                fields=('table_name', 'owner'),
                table_name='lookup_tables.database.DBA_TABLES_TABLE_NAME',
            ),
        },
        'transformers': {
            'num_rows': partial(base_transformers.make_integer, field_name='num_rows'),
        },
        'loader': loaders.store_features_based_on_dba_tables,
    },
    {
        'name': 'Used SQL Tuning Sets DbFeature based on DbaSqlset',
        'model_class': oracle_db.DbaSqlset,
        'validators': {
            'name': base_validators.is_not_none,
            'last_modified': base_validators.is_date_in_the_past,
        },
        'transformers': {
            'name': transformers.lookup_sqlset_name,
            'last_modified': transformers.get_last_usage_date,
        },
        'loader': loaders.store_tuning_features_from_dba_sqlset_and_sqlsetreferences,
    },
    {
        'name': 'Used Tuning DbFeature based on DbaSqlsetReferences',
        'model_class': oracle_db.DbaSqlsetReferences,
        'validators': {
            'sqlset_name': base_validators.is_not_none,
            'created': base_validators.is_date_in_the_past,
        },
        'transformers': {
            'sqlset_name': transformers.lookup_sqlset_name,
            'created': transformers.get_last_usage_date,
        },
        'loader': partial(
            loaders.store_tuning_features_from_dba_sqlset_and_sqlsetreferences,
            software_component_name_field='sqlset_name',
            last_modified_date_field='created',
        ),
    },
    {
        'name': 'DbFeature or SoftwareComponent from DbaUsers',
        'model_class': oracle_db.DbaUsers,
        'filters': {
            'username__notin': ['DVSYS', 'DVF', None],
        },
        'validators': {
            'username': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.users.USERS,
                table_name='lookup_tables.users.USERS',
            ),
        },
        'loader': loaders.store_features_or_components_from_dba_users,
    },
    *[
        {
            'name': 'Database Vault Feature from DbaUsers',
            'model_class': oracle_db.DbaUsers,
            'filters': {
                'username': user,
                raw_paths.OracleDbSiblingLookup.to_sibling_dba_users_username: related_user,
            },
            'validators': {
                'username': base_validators.is_not_none,
            },
            'transformers': {
                'username': partial(base_transformers.lookup, table=lookup_tables.users.USERS),
            },
            'loader': loaders.store_database_vault_from_dba_users,
        }
        for user, related_user in (
            ('DVSYS', 'DVF'),
            ('DVF', 'DVSYS'),
        )
    ],
    {
        'name': 'DbFeature from GvParameter',
        'model_class': oracle_db.GvParameter,
        'filters': {
            'value': 'TRUE',
        },
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.database_features.V_PARAMETER_FEATURES,
                table_name='database_features.V_PARAMETER_FEATURES',
            ),
            'value': base_validators.is_boolean,
        },
        'transformers': {
            'name': partial(base_transformers.lookup, table=lookup_tables.database_features.V_PARAMETER_FEATURES),
            'value': partial(base_transformers.make_boolean, field_name='used'),
        },
        'loader': loaders.store_db_feature_from_gv_parameter,
    },
    {
        'name': 'In-Memory from GvParameter',
        'model_class': oracle_db.GvParameter,
        'filters': {
            'name': 'inmemory_size',
        },
        'validators': {
            'value': base_validators.is_integer,
        },
        'transformers': {
            'name': partial(base_transformers.lookup, table=lookup_tables.database_features.V_PARAMETER_FEATURES),
            'value': partial(transformers.covert_size_to_boolean, field_name='used'),
        },
        'loader': loaders.store_db_feature_from_gv_parameter,
    },
    # RAC Instances
    {
        'name': 'DbFeature from GvParameter',
        'model_class': oracle_db.GvParameter,
        'filters': {
            'name': 'cluster_database',
        },
        'validators': {
            '_id': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('value',),
                name='cluster_database',
            ),
            'inst_id': base_validators.is_integer,
            'value': base_validators.is_boolean,
            'name': partial(
                validators.check_for_cluster_database_instances,
                name='cluster_database_instances',
            ),
        },
        'transformers': {
            'value': partial(base_transformers.make_boolean, field_name='used'),
            'name': partial(
                transformers.get_number_of_cluster_db_instances_in_same_evidence_set,
                field_name='number_of_instances',
                name='cluster_database_instances',
            ),
        },
        'loader': loaders.rac_parameters,
    },
    # RAC Instances (Fallback for when all RAC instances are mounted)
    {
        'name': 'DbFeature from GvParameter (all instances MOUNTED)',
        'model_class': oracle_db.GvParameter,
        'filters': {
            'name': 'cluster_database',
        },
        'validators': {
            '_id': partial(
                base_validators.this_objects_values_are_only_combination_in_evidence_set,
                fields=('value',),
                name='cluster_database',
            ),
            'inst_id': base_validators.is_integer,
            'value': base_validators.is_boolean,
            'name': validators.check_instances_are_mounted,
        },
        'transformers': {
            'value': partial(base_transformers.make_boolean, field_name='used'),
            '_id': partial(
                transformers.count_gv_instances_in_same_evidence_set,
                field_name='number_of_instances',
            ),
        },
        'loader': loaders.rac_parameters,
    },
    # Partitioning usage
    {
        'name': 'Partitioning DbFeature usage from DbaObjects',
        'model_class': oracle_db.DbaObjects,
        'validators': {
            'object_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.oracle_software_configurations.PARTITION_SCENARIOS,
                table_name='oracle_software_configurations.PARTITION_SCENARIOS',
            ),
            'owner': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.users.USERS,
                table_name='lookup_tables.users.USERS',
            ),
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name=DbFeatureName.PARTITIONING.value,
            owner_field='owner',
        ),
    },
    {
        'name': 'Partitioning DbFeature usage from DbaRecyclebin',
        'model_class': oracle_db.DbaRecyclebin,
        'validators': {
            'type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.oracle_software_configurations.RECYCLE_BIN_OBJECT_TYPES,
                table_name='oracle_software_configurations.RECYCLE_BIN_OBJECT_TYPES',
            ),
            'owner': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.users.USERS,
                table_name='lookup_tables.users.USERS',
            ),
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name=DbFeatureName.PARTITIONING.value,
            owner_field='owner',
        ),
    },
    {
        'name': 'Database Vault DbFeature usage from DbaDvRealm',
        'model_class': oracle_db.DbaDvRealm,
        'filters': {
            'name__ne': None,
            raw_paths.OracleDbSiblingLookup.to_sibling_dba_users_username: 'DVSYS',
        },
        'validators': {
            'name': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.oracle_software_configurations.DBA_DV_REALMS,
                table_name='lookup_tables.oracle_software_configurations.DBA_DV_REALMS',
            ),
        },
        'loader': loaders.store_database_vault_usage,
    },
    # Data Pump and Data Guard features from from DBA_FUS.FEATURE_INFO
    {
        'name': 'Data Pump and Data Guard features from DbaFeatureUsageStatistics.FEATURE_INFO',
        'model_class': oracle_db.DbaFeatureUsageStatistics,
        'filters': {
            'name__in': ('Oracle Utility Datapump (Export)', 'Data Guard'),
            'feature_info__notin': ('', None),
        },
        'validators': {
            'feature_info': partial(
                base_validators.is_in_lookup_table_regex,
                table=lookup_tables.database_features.DBA_FEATURE_INFO,
            ),
            'last_usage_date': partial(
                base_validators.value_in_past_and_before_field,
                comparison_field='last_sample_date',
            ),
        },
        'transformers': {
            'feature_info': partial(
                base_transformers.lookup_regex,
                table=lookup_tables.database_features.DBA_FEATURE_INFO,
            ),
            'last_usage_date': transformers.usage_conclusion,
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.DbFeature,
            tos=[(relations.BelongsTo, infrastructure.Database)],
        ),
    },
    # Advanced Security
    {
        'name': 'Advanced Security DbFeature usage from DbaEncryptedColumns',
        'model_class': oracle_db.DbaEncryptedColumns,
        'validators': {
            'owner': partial(
                base_validators.is_not_in_other_database_table,
                model_class=oracle_db.DbaLobs,
                fields=['owner', 'table_name', 'column_name'],
            ),
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name=DbFeatureName.TRANSPARENT_DATA_ENCRYPTION_FOR_COLUMNS.value,
        ),
    },
    {
        'name': 'Advanced Security DbFeature usage from DbaTablespaces',
        'model_class': oracle_db.DbaTablespaces,
        'filters': {
            'encrypted__ne': 'NO',
        },
        'validators': {
            'encrypted': partial(base_validators.is_one_of, values={'yes'}),
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name=DbFeatureName.TRANSPARENT_DATA_ENCRYPTION_FOR_TABLESPACES.value,
        ),
    },
    # Advanced Compression for LOB
    *[
        {
            'name': f'Advanced Compression DbFeature usage from {model.__name__} with {next(iter(validator))}',
            'model_class': model,
            'validators': {
                owner_field: partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.users.USERS,
                    table_name='lookup_tables.users.USERS',
                ),
                **validator,
            },
            'loader': partial(
                loaders.store_db_feature,
                feature_name=DbFeatureName.ADVANCED_LOB_COMPRESSION_DEDUPLICATION.value,
                owner_field=owner_field,
            ),
        }
        for model, owner_field in (
            (oracle_db.DbaLobs, 'owner'),
            (oracle_db.DbaLobPartitions, 'table_owner'),
            (oracle_db.DbaLobSubpartitions, 'table_owner'),
        )
        for validator in [
            {
                'compression': partial(
                    base_validators.is_in_lookup_table,
                    table=lookup_tables.oracle_software_configurations.LOB_COMPRESSION,
                    table_name='oracle_software_configurations.LOB_COMPRESSION',
                ),
            },
            {
                'deduplication': partial(
                    base_validators.is_in_lookup_table,
                    table=lookup_tables.oracle_software_configurations.LOB_DEDUPLICATION,
                    table_name='oracle_software_configurations.LOB_DEDUPLICATION',
                ),
            },
        ]
    ],
    # Advanced Compression for Tables
    *[
        {
            'name': f'Advanced Compression DbFeature usage from {model.__name__}',
            'model_class': model,
            'filters': {
                'compress_for__ne': None,
            },
            'validators': {
                'compress_for': partial(
                    base_validators.is_in_lookup_table,
                    table=lookup_tables.oracle_software_configurations.TABLE_COMPRESSION,
                    table_name='oracle_software_configurations.TABLE_COMPRESSION',
                ),
                owner_field: partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.users.USERS,
                    table_name='lookup_tables.users.USERS',
                ),
            },
            'loader': partial(
                loaders.store_db_feature,
                feature_name=DbFeatureName.ADVANCED_ROW_COMPRESSION.value,
                owner_field=owner_field,
                reliability=reliability_override,
            ),
        }
        for model, owner_field, reliability_override in (
            (oracle_db.DbaTables, 'owner', 90),
            (oracle_db.DbaTabPartitions, 'table_owner', None),
            (oracle_db.DbaTabSubpartitions, 'table_owner', None),
        )
    ],
    # Advanced Compression for Indexes
    *[
        {
            'name': 'Advanced Compression DbFeature usage from DbaIndexes',
            'model_class': oracle_db.DbaIndexes,
            'validators': {
                'compression': partial(
                    base_validators.is_in_lookup_table,
                    table=lookup_tables.oracle_software_configurations.INDEX_COMPRESSION,
                    table_name='oracle_software_configurations.INDEX_COMPRESSION',
                ),
                'owner': partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.users.USERS,
                    table_name='lookup_tables.users.USERS',
                ),
            },
            'loader': partial(
                loaders.store_db_feature,
                feature_name=DbFeatureName.ADVANCED_INDEX_COMPRESSION.value,
                owner_field='owner',
            ),
        },
    ],
    # OLAP
    *[
        {
            'name': f'OLAP DbFeature usage from {model.__name__}',
            'model_class': model,
            'validators': {
                'owner': partial(
                    base_validators.is_in_lookup_table_soft,
                    table=lookup_tables.users.USERS,
                    table_name='lookup_tables.users.USERS',
                ),
            },
            'loader': partial(
                loaders.store_db_feature,
                feature_name=feature,
                owner_field='owner',
            ),
        }
        for model, feature in (
            (oracle_db.DbaOlapCubes, DbFeatureName.ON_LINE_ANALYTICAL_PROCESSING_CUBES.value),
            (oracle_db.DbaCubes, DbFeatureName.ON_LINE_ANALYTICAL_PROCESSING_CUBES.value),
            (oracle_db.DbaAws, DbFeatureName.ON_LINE_ANALYTICAL_PROCESSING_ANALYTIC_WORKSPACES.value),
        )
    ],
    # Spatial and Graph
    {
        'name': 'Spatial and Graph DbFeature from SdoGeomMetadataTable',
        'model_class': oracle_db.SdoGeomMetadataTable,
        'validators': {
            'sdo_owner': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.users.USERS,
                table_name='lookup_tables.users.USERS',
            ),
        },
        'loader': partial(
            loaders.store_db_feature,
            feature_name='Spatial',
            owner_field='sdo_owner',
        ),
    },
]
