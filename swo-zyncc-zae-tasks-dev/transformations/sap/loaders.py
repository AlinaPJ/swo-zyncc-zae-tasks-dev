# %%
from zae_data_models import infrastructure, relations, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.graphdb import db

from transformations import base_loaders


def user_info_from_usr02(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(**data_by_field['_evidence_set_id'])
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    instance = infrastructure.SapInstance(**data_by_field['client_name'])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    user = infrastructure.SapUser(
        **data_by_field['creation_date_of_user_master'],
        **data_by_field['last_logon_date'],
        **data_by_field['user_name'],
        **data_by_field['user_type'],
        **data_by_field['valid_from'],
        **data_by_field['valid_to'],
    )
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    group = infrastructure.SapGroup(**data_by_field['user_group'])
    base_loaders.store_transformed_model(group, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsPartOf(), group, db_handler=db_handler)


def system_info_from_systemdata(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(
        **data_by_field['system_id'],
        **data_by_field['system_name'],
        **data_by_field['system_number'],
        **data_by_field['system_role'],
    )
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    software_product = infrastructure.SapSoftwareProduct(**data_by_field['software_product'])
    base_loaders.store_transformed_model(software_product, raw_data_model, db_handler=db_handler)

    installation = infrastructure.SapInstallation(
        **data_by_field['installation_name'],
        **data_by_field['installation_number'],
    )
    base_loaders.store_transformed_model(installation, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(software_product, relations.Has(), installation, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(installation, relations.Contains(), system, db_handler=db_handler)


def user_info_from_userclassification(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(**data_by_field['_evidence_set_id'])
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    instance = infrastructure.SapInstance(**data_by_field['client'])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    user = infrastructure.SapUser(
        **data_by_field['user_name'],
        **data_by_field['technical_user_type'],
        **data_by_field['valid_from_date'],
        **data_by_field['valid_to_date'],
        **data_by_field['last_logon_date'],
    )
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    group = infrastructure.SapGroup(**data_by_field['user_group'])
    base_loaders.store_transformed_model(group, raw_data_model, db_handler=db_handler)

    license_type = infrastructure.SapLicenseType(**data_by_field['contractual_user_type_id'])
    base_loaders.store_transformed_model(license_type, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsPartOf(), group, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(license_type, relations.IsAllocatedTo(), user, db_handler=db_handler)


def system_info_from_systemconfiguration(merged_data, data_by_field, raw_data_model, db_handler=db):
    abstract_machine = infrastructure.AbstractMachine(_reliability=0)
    base_loaders.store_transformed_model(abstract_machine, raw_data_model, db_handler=db_handler)

    system = infrastructure.SapSystem(
        **data_by_field['sap_system_id'],
        **data_by_field['system_number'],
        **data_by_field['system_type'],
    )
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    software_component = infrastructure.SoftwareComponent(
        **data_by_field['customer_key'],
        **data_by_field['system_database'],
        type=SoftwareComponentType.DATABASE,
    )
    base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    installation = infrastructure.SapInstallation(**data_by_field['installation_number'])
    base_loaders.store_transformed_model(installation, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(installation, relations.Contains(), system, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        software_component,
        relations.IsOn(),
        abstract_machine,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(system, relations.Uses(), software_component, db_handler=db_handler)


def component_info_from_installedcomponents(merged_data, data_by_field, raw_data_model, db_handler=db):
    component = infrastructure.SapComponent(
        **data_by_field['component_name'],
        **data_by_field['patch_level'],
        **data_by_field['release_code'],
    )
    base_loaders.store_transformed_model(component, raw_data_model, db_handler=db_handler)


def user_info_from_userdata(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(_reliability=0)
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    instance = infrastructure.SapInstance(**data_by_field['part_id'])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    user = infrastructure.SapUser(
        **data_by_field['classification_type'],
        **data_by_field['creation_date'],
        **data_by_field['email'],
        **data_by_field['first_name'],
        **data_by_field['last_login_date'],
        **data_by_field['last_name'],
        **data_by_field['sap_user_id'],
    )
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    license_type = infrastructure.SapLicenseType(**data_by_field['license_type'])
    base_loaders.store_transformed_model(license_type, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(license_type, relations.IsAllocatedTo(), user, db_handler=db_handler)


def authorizations_from_agr1251(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(_reliability=0)
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    instance = infrastructure.SapInstance(**data_by_field['client'])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    role = infrastructure.SapRole(**data_by_field['role'])
    base_loaders.store_transformed_model(role, raw_data_model, db_handler=db_handler)

    for item in data_by_field['low_search_range']['low_search_range']:
        transaction = infrastructure.SapTransaction(**item)
        base_loaders.store_transformed_model(transaction, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            role,
            relations.IsAuthorizedFor(),
            transaction,
            db_handler=db_handler,
        )

    base_loaders.save_relation_if_models_exist(system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(role, relations.IsDefinedIn(), instance, db_handler=db_handler)


def user_info_from_agr_users(merged_data, data_by_field, raw_data_model, db_handler=db):
    system = infrastructure.SapSystem(_reliability=0)
    base_loaders.store_transformed_model(system, raw_data_model, db_handler=db_handler)

    instance = infrastructure.SapInstance(**data_by_field['client_id'])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    role = infrastructure.SapRole(**data_by_field['role'])
    base_loaders.store_transformed_model(role, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    user = infrastructure.SapUser(**data_by_field['user_name'])
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    authorization = infrastructure.SapAuthorization(**data_by_field['end_date'])
    base_loaders.store_transformed_model(authorization, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(role, relations.IsDefinedIn(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        authorization,
        relations.IsAuthorizedToUse(),
        role,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(user, relations.Has(), authorization, db_handler=db_handler)


def infrastructure_from_measurement_statistics(merged_data, data_by_field, raw_data_model, db_handler=db):
    # TXT variants of SAP USMM files do not contain a part_id.
    # When transforming the sap.MeasurementStatistics models use either the client_id or part_id
    if data_by_field['client_id'].get('name', None):
        instance_name_field = 'client_id'
    else:
        instance_name_field = 'part_id'

    instance = infrastructure.SapInstance(**data_by_field[instance_name_field])
    base_loaders.store_transformed_model(instance, raw_data_model, db_handler=db_handler)

    ghost_system = infrastructure.SapSystem(_reliability=0)
    base_loaders.store_transformed_model(ghost_system, raw_data_model, db_handler=db_handler)

    usage = infrastructure.SapUsage(
        **data_by_field['period_start_date'],
        **data_by_field['period_end_date'],
        **data_by_field['counter'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    engine = infrastructure.SapEngine(
        **data_by_field['stat_system_generic_id'],
        **data_by_field['unit'],
    )
    base_loaders.store_transformed_model(engine, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(ghost_system, relations.Has(), instance, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(instance, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), engine, db_handler=db_handler)
