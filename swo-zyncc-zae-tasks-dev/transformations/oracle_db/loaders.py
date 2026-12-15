# %%
from zae_data_models import files, infrastructure, oracle_db, relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from inventory.features import DbFeatureName
from shared import raw_paths
from transformations import base_loaders, base_transformers, exceptions, lookup_tables, utils
from transformations.oracle_db import transformers


def store_database_feature_usage(merged_data, data_by_field, raw_data_model, db_handler=db):
    # Determine number of DBA_PDBS: the number of rows in the DBA_PDBS table
    number_of_records = int(raw_data_model.num_rows)

    # The feature is in use whenever there is at least one DBA_PDBS.
    feature_is_in_use = number_of_records > 0

    data = {
        'name': DbFeatureName.MULTITENANT.value,
        'used': feature_is_in_use,
        'last_observation_date': base_loaders.get_script_execution_date(raw_data_model) if feature_is_in_use else None,
    }

    tos = [(relations.BelongsTo, infrastructure.Database)]
    base_loaders.store_transformed_data(
        data,
        None,
        raw_data_model,
        infrastructure.DbFeature,
        tos=tos,
        db_handler=db_handler,
    )


def store_features_based_on_dba_tables(merged_data, data_by_field, raw_data_model, db_handler=db):
    try:
        feature_or_component = base_transformers.lookup_tuple(
            None,
            raw_data_model,
            lookup_tables.database.DBA_TABLES_TABLE_NAME,
            ('table_name', 'owner'),
        )
    except KeyError:
        raise exceptions.IgnoranceError(
            f"'{raw_data_model.table_name}, {raw_data_model.owner}' is ignored or not in lookup table.",
        )

    data = {**feature_or_component}  # Make a copy to not modify the lookup table itself
    model_class = data.pop('model_class')

    used = merged_data['num_rows'] > 0
    reliability = raw_data_model.__reliability__ + 10 if used else raw_data_model.__reliability__

    if model_class == infrastructure.DbFeature:
        data = {
            'name': data['name'],
            'used': used,
            'last_observation_date': base_loaders.get_script_execution_date(raw_data_model),
            '_reliability': reliability,
        }

        tos = [(relations.BelongsTo, infrastructure.Database)]
        base_loaders.store_transformed_data(data, None, raw_data_model, model_class, tos=tos, db_handler=db_handler)
    elif model_class == infrastructure.SoftwareComponent:
        if merged_data['num_rows'] > 0:
            tos = [(relations.Uses, infrastructure.Database)]
            base_loaders.store_transformed_data(data, None, raw_data_model, model_class, tos=tos, db_handler=db_handler)
    else:
        raise exceptions.LoaderError(f"Unexpected model type '{model_class}' in lookup table")


def store_features_or_components_from_dba_users(merged_data, data_by_field, raw_data_model, db_handler=db):
    try:
        feature_or_component = base_transformers.lookup(
            raw_data_model.username,
            raw_data_model,
            lookup_tables.users.USERS,
        )
    except KeyError:
        feature_or_component = utils.IGNORED

    oracle_database = {
        'publisher': 'oracle',
        'name': 'database',
        'type': SoftwareComponentType.DATABASE,
    }

    if feature_or_component == utils.IGNORED:
        raise exceptions.IgnoranceError(f"User '{raw_data_model.username}' is ignored or not in list.")
    if feature_or_component['data'] == oracle_database:
        raise exceptions.IgnoranceError(
            f"User '{raw_data_model.username}' returned the Oracle Database software, which is ignored.",
        )

    if feature_or_component['model_class'] is infrastructure.DbFeature:
        data = {
            **feature_or_component['data'],
            'used': True,
            'last_observation_date': base_loaders.get_script_execution_date(raw_data_model),
        }

        tos = [(relations.BelongsTo, infrastructure.Database)]
        base_loaders.store_transformed_data(
            data,
            None,
            raw_data_model,
            infrastructure.DbFeature,
            tos=tos,
            db_handler=db_handler,
        )
    elif feature_or_component['model_class'] is infrastructure.SoftwareComponent:
        tos = [(relations.Uses, infrastructure.Database)]
        base_loaders.store_transformed_data(
            feature_or_component['data'],
            None,
            raw_data_model,
            infrastructure.SoftwareComponent,
            tos=tos,
            db_handler=db_handler,
        )
    else:
        raise exceptions.LoaderError(f"Unexpected model class '{feature_or_component['model_class']}' in lookup table")


def store_database_vault_from_dba_users(merged_data, data_by_field, raw_data_model, db_handler=db):
    feature_or_component = data_by_field['username']
    path_to_db_realm = raw_paths.OracleDbSiblingLookup.to_sibling_dba_dv_realm
    if db.get_related(raw_data_model, path_to_db_realm):
        data = {
            **feature_or_component['data'],
            'used': True,
            'last_observation_date': base_loaders.get_script_execution_date(raw_data_model),
        }

        tos = [(relations.BelongsTo, infrastructure.Database)]
        base_loaders.store_transformed_data(
            data,
            None,
            raw_data_model,
            infrastructure.DbFeature,
            tos=tos,
            db_handler=db_handler,
        )
    else:
        raise exceptions.IgnoranceError('DbaDvRealm does not exist.')


def store_records_from_mgmt_targets(merged_data, data_by_field, raw_data_model, db_handler=db):
    if 'load_timestamp' in data_by_field:
        reliability = max(
            data_by_field['load_timestamp']['reliability'],
            data_by_field['last_load_time']['reliability'],
        )
    else:
        reliability = data_by_field['last_metric_load_time']['reliability']

    if raw_data_model.target_type in ['oracle_database', 'rac_database']:
        host, instance, raw_oem_mapping = transformers.get_oem_mapping(
            data_by_field['host_name'],
            data_by_field['target_name'],
        )
        software_component = infrastructure.SoftwareComponent(
            **data_by_field['target_type'],
            _reliability=reliability,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

        db_instance = infrastructure.DbInstance(
            **instance,
            _reliability=reliability,
        )
        base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            software_component,
            relations.Has(),
            db_instance,
            db_handler=db_handler,
        )

        oem_software_component = infrastructure.SoftwareComponent(_reliability=0)
        base_loaders.store_transformed_model(oem_software_component, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            oem_software_component,
            relations.Manages(),
            db_instance,
            db_handler=db_handler,
        )
    else:
        software_component = infrastructure.SoftwareComponent(
            **data_by_field['target_type'],
            _reliability=reliability,
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

        host = data_by_field['host_name']
        raw_oem_mapping = None

    abstract_machine = infrastructure.AbstractMachine(
        **host,
        _reliability=reliability,
    )
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )

    if raw_oem_mapping:
        base_loaders.save_relation_if_models_exist(
            raw_oem_mapping,
            relations.Proves(),
            db_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            raw_oem_mapping,
            relations.Proves(),
            abstract_machine,
            db_handler=db_handler,
        )


def store_records_from_mgmt_licensed_targets(merged_data, data_by_field, raw_data_model, db_handler=db):
    data = {
        **merged_data,
        'used': True,
        'last_observation_date': base_loaders.get_script_execution_date(raw_data_model),
    }
    base_loaders.store_transformed_data(
        data,
        None,
        raw_data_model,
        infrastructure.OemFeature,
        froms=[(infrastructure.SoftwareComponent, relations.Has)],
        tos=[(relations.Manages, infrastructure.DbInstance)],
        db_handler=db_handler,
    )


def rac_instances(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['host_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='database',
        type=SoftwareComponentType.DATABASE,
        publisher='oracle',
        version=raw_data_model.version_full or raw_data_model.version,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(
        **data_by_field['instance_name'],
        **data_by_field['status'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)

    script_date = base_loaders.get_script_execution_date(raw_data_model)
    number_of_records = merged_data['number_of_records']

    rac_feature = infrastructure.DbFeature(
        name=DbFeatureName.REAL_APPLICATION_CLUSTERS.value,
        used=number_of_records > 1,
        last_observation_date=script_date,
    )
    base_loaders.store_transformed_model(rac_feature, raw_data_model, db_handler=db_handler)

    rac_one_node_feature = infrastructure.DbFeature(
        name=DbFeatureName.REAL_APPLICATION_CLUSTERS_ONE_NODE.value,
        used=number_of_records == 1,
        last_observation_date=script_date,
    )
    base_loaders.store_transformed_model(rac_one_node_feature, raw_data_model, db_handler=db_handler)

    database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(rac_feature, relations.BelongsTo(), database, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        rac_one_node_feature,
        relations.BelongsTo(),
        database,
        db_handler=db_handler,
    )

    save_single_or_multi_tenant_database(raw_data_model, database, db_instance, db_handler=db_handler)


def gv_instance_information(merged_data, data_by_field, raw_data_model, db_handler=db):
    machine = infrastructure.AbstractMachine(**data_by_field['host_name'])
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        name='database',
        type=SoftwareComponentType.DATABASE,
        publisher='oracle',
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.IsOn(), machine, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(
        **data_by_field['instance_name'],
        **data_by_field['status'],
    )
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_component, relations.Has(), db_instance, db_handler=db_handler)

    database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    save_single_or_multi_tenant_database(raw_data_model, database, db_instance, db_handler=db_handler)


def save_single_or_multi_tenant_database(raw_data_model, database, db_instance, db_handler=db):
    """To determine if this is multi- or single-tenant check VContainers and DbaPdbs from same EvidenceSet."""
    evidence_set_type = db.get(files.EvidenceSet, _id=raw_data_model._evidence_set_id).type

    if evidence_set_type == 'review_lite':
        v_containers = db.filter(
            oracle_db.VContainers,
            _evidence_set_id=raw_data_model._evidence_set_id,
            _reference_key=raw_data_model._reference_key,
            **{raw_paths.RawDataModel.to_evidence_file_identified_type: 'summary'},
        )
        dba_pdbs = db.filter_iter(
            oracle_db.DbaPdbs,
            _evidence_set_id=raw_data_model._evidence_set_id,
            _reference_key=raw_data_model._reference_key,
        )
    elif evidence_set_type == 'oracle_lms':
        v_containers = db.filter(
            oracle_db.VContainers,
            _evidence_set_id=raw_data_model._evidence_set_id,
            _reference_key=raw_data_model._reference_key,
            **{raw_paths.RawDataModel.to_evidence_file_identified_type: 'options'},
        )
        dba_pdbs = []
    else:
        raise RuntimeError(f'Unexpected evidence set type "{evidence_set_type}", please update the loader')

    if len(v_containers) == 1 and v_containers[0].con_id == '0' and v_containers[0].name != 'CDB$ROOT':
        # This indicates a single-tenant scenario
        base_loaders.save_relation_if_models_exist(
            database,
            relations.IsConnected(),
            db_instance,
            db_handler=db_handler,
        )
    elif v_containers or dba_pdbs:
        # This indicates a multi-tenant scenario
        container_database = infrastructure.Database(_reliability=0)
        base_loaders.store_transformed_model(container_database, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            container_database,
            relations.IsConnected(),
            db_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            container_database,
            relations.Contains(),
            database,
            db_handler=db_handler,
        )
    else:
        # This indicates a single-tenant scenario
        base_loaders.save_relation_if_models_exist(
            database,
            relations.IsConnected(),
            db_instance,
            db_handler=db_handler,
        )


def rac_parameters(merged_data, data_by_field, raw_data_model, db_handler=db):
    script_date = base_loaders.get_script_execution_date(raw_data_model)
    number_of_instances = merged_data['number_of_instances']

    if merged_data['used'] and number_of_instances > 1:
        rac_used = True
        rac_one_node_used = False
    elif merged_data['used'] and number_of_instances == 1:
        rac_used = False
        rac_one_node_used = True
    elif not merged_data['used'] and number_of_instances == 1:
        rac_used = False
        rac_one_node_used = False
    else:
        raise exceptions.LoaderError('Unexpected conditions encountered.')

    rac_feature = infrastructure.DbFeature(
        name=DbFeatureName.REAL_APPLICATION_CLUSTERS.value,
        used=rac_used,
        last_observation_date=script_date,
    )
    base_loaders.store_transformed_model(rac_feature, raw_data_model, db_handler=db_handler)

    rac_one_node_feature = infrastructure.DbFeature(
        name=DbFeatureName.REAL_APPLICATION_CLUSTERS_ONE_NODE.value,
        used=rac_one_node_used,
        last_observation_date=script_date,
    )
    base_loaders.store_transformed_model(rac_one_node_feature, raw_data_model, db_handler=db_handler)

    database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(rac_feature, relations.BelongsTo(), database, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        rac_one_node_feature,
        relations.BelongsTo(),
        database,
        db_handler=db_handler,
    )

    # To determine if this is multi- or single-tenant check VContainers and DbaPdbs from same EvidenceSet.
    v_containers = db.filter(
        oracle_db.VContainers,
        _evidence_set_id=raw_data_model._evidence_set_id,
        _reference_key=raw_data_model._reference_key,
        **{raw_paths.RawDataModel.to_evidence_file_identified_type: 'summary'},
    )
    dba_pdbs = db.filter_iter(
        oracle_db.DbaPdbs,
        _evidence_set_id=raw_data_model._evidence_set_id,
        _reference_key=raw_data_model._reference_key,
    )

    if len(v_containers) == 1 and v_containers[0].con_id == '0' and v_containers[0].name != 'CDB$ROOT':
        # This indicates a single-tenant scenario
        pass
    elif v_containers or dba_pdbs:
        # This indicates a multi-tenant scenario
        container_database = infrastructure.Database(_reliability=0)
        base_loaders.store_transformed_model(container_database, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            container_database,
            relations.Contains(),
            database,
            db_handler=db_handler,
        )


def store_database_vault_usage(merged_data, data_by_field, raw_data_model, db_handler=db):
    db_feature, _ = store_db_feature(
        merged_data,
        data_by_field,
        raw_data_model,
        DbFeatureName.DATABASE_VAULT.value,
    )

    try:
        data_from_table = base_transformers.lookup(
            raw_data_model.name,
            raw_data_model,
            lookup_tables.oracle_software_configurations.DBA_DV_REALMS,
            allow_none=True,
        )
    except KeyError:
        data_from_table = None

    if data_from_table:
        # Create a SoftwareComponent record and link it to the DbFeature created above via the Uses relation.
        if data_from_table['type'] == SoftwareComponentType.DATABASE:
            # In case of database type, the software component should be combined with the database from V$VERSION.
            # Consider this a ghost.
            software_component = infrastructure.SoftwareComponent(_reliability=0)
        elif data_from_table['name'] == 'enterprise manager':
            software_component = infrastructure.SoftwareComponent(**data_from_table)
        else:
            raise exceptions.LoaderError('Unexpected software component.')
    else:
        software_component = infrastructure.SoftwareComponent(name='custom usage')

    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Uses(), db_feature, db_handler=db_handler)


def store_active_data_guard_for_archive(merged_data, data_by_field, raw_data_model, db_handler=db):
    _, database = store_db_feature(
        merged_data,
        data_by_field,
        raw_data_model,
        DbFeatureName.ACTIVE_DATA_GUARD_REAL_TIME_QUERY_ON_PHYSICAL_STANDBY.value,
    )

    if raw_data_model.type == 'PHYSICAL' and raw_data_model.db_unique_name:
        dr_database = infrastructure.Database(db_unique_name=raw_data_model.db_unique_name)
        base_loaders.store_transformed_model(dr_database, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(dr_database, relations.BacksUp(), database, db_handler=db_handler)


def store_db_feature(
    merged_data,
    data_by_field,
    raw_data_model,
    feature_name,
    owner_field=None,
    reliability=None,
    db_handler=db,
):
    db_feature = infrastructure.DbFeature(
        name=feature_name,
        used=True,
        last_observation_date=base_loaders.get_script_execution_date(raw_data_model),
        _reliability=reliability,
    )
    base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)

    ghost_database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(ghost_database, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(db_feature, relations.BelongsTo(), ghost_database, db_handler=db_handler)

    if owner_field:
        process_feature_or_component_and_owner(
            db_feature,
            raw_data_model,
            owner_field,
            feature_name,
            db_handler=db_handler,
        )

    return db_feature, ghost_database


def process_feature_or_component_and_owner(db_feature, raw_data_model, owner_field, feature_name, db_handler=db):
    owner = getattr(raw_data_model, owner_field)

    try:
        if owner:
            feature_or_component = base_transformers.lookup(owner, raw_data_model, lookup_tables.users.USERS)
        else:
            feature_or_component = utils.IGNORED
    except KeyError:
        feature_or_component = utils.IGNORED

    if feature_or_component == utils.IGNORED:
        custom_software_component = infrastructure.SoftwareComponent(name='custom usage')
        base_loaders.store_transformed_model(custom_software_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            custom_software_component,
            relations.Uses(),
            db_feature,
            db_handler=db_handler,
        )
        return None
    elif feature_name not in feature_or_component['generates']:
        return None

    related_object = feature_or_component['model_class'](**feature_or_component['data'])
    base_loaders.store_transformed_model(related_object, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(related_object, relations.Uses(), db_feature, db_handler=db_handler)


def store_database_from_dba_pdbs(merged_data, data_by_field, raw_data_model, db_handler=db):
    data = {
        **data_by_field['pdb_name'],
        **data_by_field['dbid'],
    }

    froms = [(infrastructure.Database, relations.Contains)]
    base_loaders.store_transformed_data(
        data,
        None,
        raw_data_model,
        infrastructure.Database,
        froms=froms,
        db_handler=db_handler,
    )

    cdb_data = {
        'name': 'cdb$root',
        **data_by_field['foreign_cdb_dbid'],
    }

    froms = [(infrastructure.Database, relations.Contains)]
    base_loaders.store_transformed_data(
        cdb_data,
        None,
        raw_data_model,
        infrastructure.Database,
        froms=froms,
        db_handler=db_handler,
    )


def store_db_feature_from_gv_parameter(merged_data, data_by_field, raw_data_model, db_handler=db):
    db_feature = infrastructure.DbFeature(
        **merged_data,
        last_observation_date=base_loaders.get_script_execution_date(raw_data_model),
    )
    base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)

    ghost_database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(ghost_database, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(db_feature, relations.BelongsTo(), ghost_database, db_handler=db_handler)


def store_tuning_features_from_dba_sqlset_and_sqlsetreferences(
    merged_data,
    data_by_field,
    raw_data_model,
    db_handler=db,
    software_component_name_field='name',
    last_modified_date_field='last_modified',
):
    db_feature = infrastructure.DbFeature(
        name=DbFeatureName.SQL_TUNING_SETS.value,
        used=True,
        last_observation_date=data_by_field[last_modified_date_field]['last_observation_date'],
    )
    base_loaders.store_transformed_model(db_feature, raw_data_model, db_handler=db_handler)

    ghost_database = infrastructure.Database(_reliability=0)
    base_loaders.store_transformed_model(ghost_database, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(db_feature, relations.BelongsTo(), ghost_database, db_handler=db_handler)
    software_component = infrastructure.SoftwareComponent(
        **data_by_field[software_component_name_field],
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(software_component, relations.Uses(), db_feature, db_handler=db_handler)
