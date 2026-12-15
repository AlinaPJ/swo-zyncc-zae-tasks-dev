# %%
from zae_data_models import infrastructure, relations

from taskrunner.graphdb import db

from transformations import base_loaders


def load_windows_srv_vm(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Load transformed Windows Server Azure VM data.

    Creates: AbstractMachine, CloudConfiguration, SoftwareComponent (OS), Tags.
    """
    # Split size lookup data: number_of_logical_processors -> machine, rest -> cloud config
    machine_extra, cloud_extra = _split_size_data(data_by_field.get('size', {}))

    machine = infrastructure.AbstractMachine(
        **machine_extra,
        **data_by_field['vm_status'],
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_config = infrastructure.CloudConfiguration(
        provider='microsoft',
        **cloud_extra,
    )
    base_loaders.store_transformed_model(cloud_config, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_config,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    # Create SoftwareComponent (OS) from combined OS lookup
    if data_by_field.get('os_type'):
        os_software = infrastructure.SoftwareComponent(**data_by_field['os_type'])
        base_loaders.store_transformed_model(os_software, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            os_software,
            relations.IsOn(),
            machine,
            db_handler=db_handler,
        )


def load_sql_vm(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Load transformed SQL VM data.

    Creates: AbstractMachine, CloudConfiguration, SoftwareComponent (SQL), ghost DbInstance.
    """
    machine_extra, cloud_extra = _split_size_data(data_by_field.get('size', {}))

    machine = infrastructure.AbstractMachine(
        **machine_extra,
        **data_by_field['vm_status'],
        **data_by_field['_id'],
    )
    base_loaders.store_transformed_model(machine, raw_data_model, db_handler=db_handler)

    cloud_config = infrastructure.CloudConfiguration(
        provider='microsoft',
        **cloud_extra,
    )
    base_loaders.store_transformed_model(cloud_config, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        cloud_config,
        relations.RefersTo(),
        machine,
        db_handler=db_handler,
    )

    sql_software = infrastructure.SoftwareComponent(
        **data_by_field['sql_image_sku'],
        **data_by_field['image']['sql'],
    )
    base_loaders.store_transformed_model(sql_software, raw_data_model, db_handler=db_handler)

    os_software = infrastructure.SoftwareComponent(**data_by_field['image']['os'], _reliability=35)
    base_loaders.store_transformed_model(os_software, raw_data_model, db_handler=db_handler)

    db_instance = infrastructure.DbInstance(_reliability=0)
    base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        sql_software,
        relations.IsOn(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        os_software,
        relations.IsOn(),
        machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(
        sql_software,
        relations.Has(),
        db_instance,
        db_handler=db_handler,
    )


def load_sql_paas(merged_data, data_by_field, raw_data_model, db_handler=db):
    """Load transformed SQL PaaS data following the FinOps Database Tier Architecture.

    Creates graph structures based on resource type:
    - databases: CloudConfiguration - Sku, SoftwareComponent - DbInstance - Database
    - elasticpools: CloudConfiguration - Sku, ElasticPool
    """
    sku_data = data_by_field.get('sku', {})
    resource_info = data_by_field.get('_id', {})

    sku_name = sku_data.get('sku_name', '')
    sku_tier = sku_data.get('sku_tier')
    family = sku_data.get('family')
    capacity = sku_data.get('capacity')

    name = resource_info.get('name')
    resource_type = resource_info.get('resource_type', '')

    # --- Create CloudConfiguration ---
    cloud_config = infrastructure.CloudConfiguration(provider='microsoft')
    base_loaders.store_transformed_model(cloud_config, raw_data_model, db_handler=db_handler)

    # --- Create Sku and relate to CloudConfiguration ---
    sku = infrastructure.Sku(
        name=sku_name or None,
        tier=sku_tier,
        family=family,
        capacity=capacity,
    )
    base_loaders.store_transformed_model(sku, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(
        sku,
        relations.AppliesTo(),
        cloud_config,
        db_handler=db_handler,
    )

    # --- Build graph structure based on resource type ---
    if 'elasticpools' in resource_type:
        elastic_pool = infrastructure.ElasticPool(name=name)
        base_loaders.store_transformed_model(elastic_pool, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            cloud_config,
            relations.RefersTo(),
            elastic_pool,
            db_handler=db_handler,
        )

    elif any(type_string for type_string in ['databases', 'managedinstances'] if type_string in resource_type):
        # Create SoftwareComponent (Azure SQL Database service)
        software = infrastructure.SoftwareComponent(
            name='sql server',
            publisher='microsoft',
            type=infrastructure.SoftwareComponentType.DATABASE,
        )
        base_loaders.store_transformed_model(software, raw_data_model, db_handler=db_handler)

        if 'databases' in resource_type:
            database = infrastructure.Database(name=name)
            db_instance = infrastructure.DbInstance(_reliability=0)
        elif 'managedinstances' in resource_type:
            database = infrastructure.Database(_reliability=0)
            db_instance = infrastructure.DbInstance(name=name)

        base_loaders.store_transformed_model(database, raw_data_model, db_handler=db_handler)
        base_loaders.store_transformed_model(db_instance, raw_data_model, db_handler=db_handler)

        base_loaders.save_relation_if_models_exist(
            database,
            relations.IsConnected(),
            db_instance,
            db_handler=db_handler,
        )
        base_loaders.save_relation_if_models_exist(
            software,
            relations.Has(),
            db_instance,
            db_handler=db_handler,
        )

        if 'databases' in resource_type:
            base_loaders.save_relation_if_models_exist(
                cloud_config,
                relations.RefersTo(),
                database,
                db_handler=db_handler,
            )
        elif 'managedinstances' in resource_type:
            base_loaders.save_relation_if_models_exist(
                cloud_config,
                relations.RefersTo(),
                db_instance,
                db_handler=db_handler,
            )

        # Link pool member to its ElasticPool via Contains relation
        elastic_pool_name = sku_data.get('elastic_pool_name')
        if elastic_pool_name:
            elastic_pool = infrastructure.ElasticPool(name=elastic_pool_name)
            base_loaders.store_transformed_model(elastic_pool, raw_data_model, db_handler=db_handler)

            base_loaders.save_relation_if_models_exist(
                elastic_pool,
                relations.Contains(),
                db_instance,
                db_handler=db_handler,
            )


# Fields from CLOUD_MODELS that belong on AbstractMachine, not CloudConfiguration
_MACHINE_FIELDS = {'number_of_logical_processors'}
# Fields from CLOUD_MODELS that belong on CloudConfiguration
_CLOUD_FIELDS = {'family', 'instance_type', 'hyperthreading', 'ocpu'}


def _split_size_data(size_data):
    """Split CLOUD_MODELS lookup result into AbstractMachine and CloudConfiguration fields."""
    machine_data = {key: value for key, value in size_data.items() if key in _MACHINE_FIELDS}
    cloud_data = {key: value for key, value in size_data.items() if key in _CLOUD_FIELDS}
    return machine_data, cloud_data
