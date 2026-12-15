# %%
from zae_data_models import generic, infrastructure, relations

from taskrunner.graphdb import db

from transformations import base_loaders


def load_provisioning_without_inheritance_info(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.HyperionUser(**data_by_field['user_directory'])
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    role = infrastructure.HyperionRoles(**data_by_field['role'])
    base_loaders.store_transformed_model(role, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsA(), role, db_handler=db_handler)

    application_group = infrastructure.HyperionApplicationGroup(application_group=raw_data_model.application_group)
    base_loaders.store_transformed_model(application_group, raw_data_model, db_handler=db_handler)

    metadata = db.filter_iter(
        generic.ProcessedMetadata,
        _evidence_set_id=raw_data_model._evidence_set_id,
        environment__ne=None,
    )
    metadata_environment = metadata[0].environment if metadata else None

    applications = infrastructure.HyperionApplications(
        **data_by_field['application_group'],
        **data_by_field['application_subgroup'],
        environment=metadata_environment,
    )
    base_loaders.store_transformed_model(applications, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        applications,
        relations.IsPartOf(),
        application_group,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(role, relations.Uses(), applications, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), applications, db_handler=db_handler)


def load_provisioning_with_inheritance_info(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.HyperionUser(**data_by_field['user_directory'])
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    role = infrastructure.HyperionRoles(**data_by_field['role'])
    base_loaders.store_transformed_model(role, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsA(), role, db_handler=db_handler)

    application_group = infrastructure.HyperionApplicationGroup(application_group=raw_data_model.application_group)
    base_loaders.store_transformed_model(application_group, raw_data_model, db_handler=db_handler)

    metadata = db.filter_iter(
        generic.ProcessedMetadata,
        _evidence_set_id=raw_data_model._evidence_set_id,
        environment__ne=None,
    )
    metadata_environment = metadata[0].environment if metadata else None

    applications = infrastructure.HyperionApplications(
        **data_by_field['application_group'],
        **data_by_field['application_subgroup'],
        environment=metadata_environment,
    )
    base_loaders.store_transformed_model(applications, raw_data_model, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        applications,
        relations.IsPartOf(),
        application_group,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(role, relations.Uses(), applications, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(user, relations.IsAuthorizedToUse(), applications, db_handler=db_handler)

    hyperion_user_group = infrastructure.HyperionUserGroup(**data_by_field['inheritance_information'])
    base_loaders.store_transformed_model(hyperion_user_group, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(user, relations.IsPartOf(), hyperion_user_group, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(hyperion_user_group, relations.IsA(), role, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        hyperion_user_group,
        relations.IsAuthorizedToUse(),
        applications,
        db_handler=db_handler,
    )
