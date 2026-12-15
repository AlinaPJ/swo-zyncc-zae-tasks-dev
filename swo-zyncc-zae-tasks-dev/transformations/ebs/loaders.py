# %%
from zae_data_models import infrastructure, relations, tangible

from taskrunner.graphdb import db

from transformations import base_loaders


def load_fnd_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.EbsUser(
        **data_by_field['creation_date'],
        **data_by_field['email_address'],
        **data_by_field['employee_id'],
        **data_by_field['end_date'],
        **data_by_field['last_logon_date'],
        **data_by_field['start_date'],
        **data_by_field['user_id'],
        **data_by_field['user_name'],
        _reliability=90,
    )
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)


def load_fnd_user_resp_groups_all(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.EbsUser(**data_by_field['user_id'])
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    authorization = infrastructure.EbsAuthorization(
        **data_by_field['end_date'],
        **data_by_field['start_date'],
    )
    base_loaders.store_transformed_model(authorization, raw_data_model, db_handler=db_handler)

    responsibility = infrastructure.EbsResponsibility(**data_by_field['responsibility_id'])
    base_loaders.store_transformed_model(responsibility, raw_data_model, db_handler=db_handler)

    application = infrastructure.EbsApplication(**data_by_field['responsibility_application_id'])
    base_loaders.store_transformed_model(application, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(user, relations.Has(), authorization, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(
        authorization,
        relations.IsAuthorizedToUse(),
        responsibility,
        db_handler=db_handler,
    )
    base_loaders.save_relation_if_models_exist(responsibility, relations.IsPartOf(), application, db_handler=db_handler)


def load_fnd_user_responsibility(merged_data, data_by_field, raw_data_model, db_handler=db):
    responsibility = infrastructure.EbsResponsibility(
        **data_by_field['creation_date'],
        **data_by_field['end_date'],
        **data_by_field['responsibility_id'],
        **data_by_field['start_date'],
        **data_by_field['version'],
        _reliability=90,
    )
    base_loaders.store_transformed_model(responsibility, raw_data_model, db_handler=db_handler)

    application = infrastructure.EbsApplication(**data_by_field['application_id'])
    base_loaders.store_transformed_model(application, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(responsibility, relations.IsPartOf(), application, db_handler=db_handler)


def load_fnd_user_responsibility_tl(merged_data, data_by_field, raw_data_model, db_handler=db):
    if merged_data['language'] == 'AMERICAN' or merged_data['language'] == 'US':
        responsibility = infrastructure.EbsResponsibility(
            **data_by_field['description'],
            **data_by_field['language'],
            **data_by_field['responsibility_id'],
            **data_by_field['responsibility_name'],
            _reliability=90,
        )
    else:
        responsibility = infrastructure.EbsResponsibility(
            **data_by_field['description'],
            **data_by_field['language'],
            **data_by_field['responsibility_id'],
            **data_by_field['responsibility_name'],
            _reliability=10,
        )
    base_loaders.store_transformed_model(responsibility, raw_data_model, db_handler=db_handler)

    application = infrastructure.EbsApplication(**data_by_field['application_id'])
    base_loaders.store_transformed_model(application, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(responsibility, relations.IsPartOf(), application, db_handler=db_handler)


def load_fnd_logins(merged_data, data_by_field, raw_data_model, db_handler=db):
    user = infrastructure.EbsUser(**data_by_field['user_id'])
    base_loaders.store_transformed_model(user, raw_data_model, db_handler=db_handler)

    login = infrastructure.EbsLogin(
        **data_by_field['login_id'],
        **data_by_field['start_time'],
        **data_by_field['end_time'],
    )
    base_loaders.store_transformed_model(login, raw_data_model, db_handler=db_handler)

    individual = tangible.Individual()
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(user, relations.Creates(), login, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), user, db_handler=db_handler)


def load_fnd_login_responsibilities(merged_data, data_by_field, raw_data_model, db_handler=db):
    login = infrastructure.EbsLogin(
        **data_by_field['login_id'],
        **data_by_field['start_time'],
        **data_by_field['end_time'],
    )
    base_loaders.store_transformed_model(login, raw_data_model, db_handler=db_handler)

    responsibility = infrastructure.EbsResponsibility(**data_by_field['responsibility_id'])
    base_loaders.store_transformed_model(responsibility, raw_data_model, db_handler=db_handler)

    application = infrastructure.EbsApplication(**data_by_field['resp_appl_id'])
    base_loaders.store_transformed_model(application, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(login, relations.Accesses(), responsibility, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(responsibility, relations.IsPartOf(), application, db_handler=db_handler)


def load_fnd_application_tl(merged_data, data_by_field, raw_data_model, db_handler=db):
    if merged_data['language'] == 'AMERICAN' or merged_data['language'] == 'US':
        application = infrastructure.EbsApplication(
            **data_by_field['application_id'],
            **data_by_field['application_name'],
            **data_by_field['description'],
            **data_by_field['language'],
            _reliability=90,
        )
    else:
        application = infrastructure.EbsApplication(
            **data_by_field['application_id'],
            **data_by_field['application_name'],
            **data_by_field['description'],
            **data_by_field['language'],
            _reliability=10,
        )
    base_loaders.store_transformed_model(application, raw_data_model, db_handler=db_handler)
