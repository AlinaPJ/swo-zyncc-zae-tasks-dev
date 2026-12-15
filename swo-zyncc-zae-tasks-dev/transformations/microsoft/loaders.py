# %%
import logging

from zae_data_models import infrastructure, relations, tangible

from taskrunner.graphdb import db

from transformations import base_loaders

logger = logging.getLogger('zae')


def load_copilot_activity_user_detail(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    feature = infrastructure.Feature(
        name='copilot',
    )
    base_loaders.store_transformed_model(feature, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), feature, db_handler=db_handler)


def load_audit_file(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['user_id'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['creation_date'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)

    if 'name' in data_by_field['record_type'] and data_by_field['record_type']['name'] == 'powerbi':
        online_component = infrastructure.SoftwareComponent(
            **data_by_field['record_type'],
        )
        base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)


def load_power_bi_last_activity(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['user_ids'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.SoftwareComponent(
        name='powerbi',
        publisher='microsoft',
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)


def load_mailboxes(merged_data, data_by_field, raw_data_model, db_handler=db):
    individual = tangible.Individual(
        **data_by_field['city'],
        **data_by_field['country_region'],
        **data_by_field['department'],
        **data_by_field['first_name'],
        **data_by_field['job_title'],
        **data_by_field['last_name'],
    )
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['email_address'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), account, db_handler=db_handler)


def load_mailbox_usage(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.OnlineComponent(
        name='exchange online',
        publisher='microsoft',
        **data_by_field['has_archive'],
        **data_by_field['recipient_type'],
        **data_by_field['storage_used_byte'],
        **reliability,
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)


def load_o365_activation_user_detail(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    shared_computer_activation_usage = None
    software_component = None
    mobile_component = None

    # if data_by_field['activated_on_shared_computer']['activated_on_shared_computer'] is True:
    shared_computer_activation_usage = infrastructure.Usage(
        name='shared computer activation',
        **data_by_field['last_activated_date'],
        **data_by_field['activated_on_shared_computer'],
    )
    base_loaders.store_transformed_model(shared_computer_activation_usage, raw_data_model, db_handler=db_handler)

    activation_usage = infrastructure.Usage(
        name='activation',
        **data_by_field['last_activated_date'],
    )
    base_loaders.store_transformed_model(activation_usage, raw_data_model, db_handler=db_handler)

    if data_by_field['product_type']['product_type'] in (
        'microsoft 365 apps for enterprise',
        'project online desktop client',
        'visio desktop app',
    ):
        software_component = infrastructure.SoftwareComponent(
            name=data_by_field['product_type']['product_type'],
            publisher='microsoft',
        )
        base_loaders.store_transformed_model(software_component, raw_data_model, db_handler=db_handler)

    elif data_by_field['product_type']['product_type'] == 'office mobile apps for office 365':
        mobile_component = infrastructure.MobileComponent(
            name=data_by_field['product_type']['product_type'],
            publisher='microsoft',
        )
        base_loaders.store_transformed_model(mobile_component, raw_data_model, db_handler=db_handler)

    # if shared_computer_activation_usage:
    base_loaders.save_relation_if_models_exist(
        account,
        relations.Creates(),
        shared_computer_activation_usage,
        db_handler=db_handler,
    )

    if software_component:
        base_loaders.save_relation_if_models_exist(
            shared_computer_activation_usage,
            relations.Accesses(),
            software_component,
            db_handler=db_handler,
        )

    if mobile_component:
        base_loaders.save_relation_if_models_exist(
            shared_computer_activation_usage,
            relations.Accesses(),
            mobile_component,
            db_handler=db_handler,
        )

    if activation_usage:
        base_loaders.save_relation_if_models_exist(
            account,
            relations.Creates(),
            activation_usage,
            db_handler=db_handler,
        )

        if software_component:
            base_loaders.save_relation_if_models_exist(
                activation_usage,
                relations.Accesses(),
                software_component,
                db_handler=db_handler,
            )

        if mobile_component:
            base_loaders.save_relation_if_models_exist(
                activation_usage,
                relations.Accesses(),
                mobile_component,
                db_handler=db_handler,
            )


def load_o365_active_user_simplified(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['sharepoint_last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['sharepoint_last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.OnlineComponent(
        name='sharepoint',
        publisher='microsoft',
        **reliability,
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)


def load_o365_active_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['sharepoint_last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['sharepoint_last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.OnlineComponent(
        name='sharepoint',
        publisher='microsoft',
        **reliability,
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)

    for assigned_product in data_by_field['assigned_products']['name']:
        microsoft_assigned_product = infrastructure.MicrosoftAssignedProduct(
            name=assigned_product,
        )
        base_loaders.store_transformed_model(microsoft_assigned_product, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            microsoft_assigned_product,
            relations.IsAllocatedTo(),
            account,
            db_handler=db_handler,
        )

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)


def load_onedrive_usage_account(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['owner_display_name'],
        **data_by_field['owner_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.OnlineComponent(
        **reliability,
        name='onedrive',
        publisher='microsoft',
        **data_by_field['storage_used_byte'],
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)


def load_product_list(merged_data, data_by_field, raw_data_model, db_handler=db):
    for assigned_product in data_by_field['product_title']['name']:
        microsoft_assigned_product = infrastructure.MicrosoftAssignedProduct(
            name=assigned_product,
        )
        base_loaders.store_transformed_model(microsoft_assigned_product, raw_data_model, db_handler=db_handler)


def load_project_activity_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    online_component = infrastructure.OnlineComponent(
        name='project',
        publisher='microsoft',
        **data_by_field['other_activity'],
        **data_by_field['projects_visited_desktop'],
        **reliability,
    )
    base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)

    web_component = infrastructure.WebComponent(
        name='project',
        publisher='microsoft',
        **data_by_field['other_activity'],
        **data_by_field['projects_visited_web'],
        **data_by_field['tasks_created_web'],
        **data_by_field['tasks_edited_web'],
    )
    base_loaders.store_transformed_model(web_component, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), web_component, db_handler=db_handler)


def load_proplus_usage_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    components = [
        'excel_mobile',
        'onenote_mobile',
        'outlook_mobile',
        'powerpoint_mobile',
        'teams_mobile',
        'word_mobile',
        'excel_windows',
        'onenote_windows',
        'outlook_windows',
        'powerpoint_windows',
        'teams_windows',
        'word_windows',
        'excel_mac',
        'onenote_mac',
        'outlook_mac',
        'powerpoint_mac',
        'teams_mac',
        'word_mac',
        'excel_web',
        'onenote_web',
        'outlook_web',
        'powerpoint_web',
        'teams_web',
        'word_web',
    ]

    for component in components:
        publisher = 'microsoft'
        model_class = infrastructure.SoftwareComponent

        if component.endswith('_mobile'):
            model_class = infrastructure.MobileComponent
        elif component.endswith('_web'):
            model_class = infrastructure.WebComponent
        elif component.endswith('_mac'):
            publisher = 'apple'

        if 'name' in data_by_field[component]:
            component_model = model_class(
                name=data_by_field[component]['name'],
                publisher=publisher,
            )
            base_loaders.store_transformed_model(component_model, raw_data_model, db_handler=db_handler)
            base_loaders.save_relation_if_models_exist(
                usage,
                relations.Accesses(),
                component_model,
                db_handler=db_handler,
            )

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)


def load_teams_phone_direct_routing_calls(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['upn'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['call_direction'],
        **data_by_field['invite_time'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    feature = infrastructure.Feature(
        name='teams phone direct routing call',
    )
    base_loaders.store_transformed_model(feature, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), feature, db_handler=db_handler)


def load_teams_phone_pstn_calls(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['upn'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['call_direction'],
        **data_by_field['start_time'],
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)

    feature = infrastructure.Feature(
        name='teams phone pstn',
    )
    base_loaders.store_transformed_model(feature, raw_data_model, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
    base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), feature, db_handler=db_handler)


def load_sharepoint_activity_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    account = infrastructure.EntraIdAccount(
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)


def load_microsoft_user_simplified(merged_data, data_by_field, raw_data_model, db_handler=db):
    individual = tangible.Individual(
        **data_by_field['city'],
        **data_by_field['country_region'],
        **data_by_field['department'],
        **data_by_field['first_name'],
        **data_by_field['last_name'],
        **data_by_field['title'],
    )
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    account = infrastructure.EntraIdAccount(
        **data_by_field['block_credential'],
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
        **data_by_field['when_created'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)


def load_microsoft_user(merged_data, data_by_field, raw_data_model, db_handler=db):
    individual = tangible.Individual(
        **data_by_field['city'],
        **data_by_field['country_region'],
        **data_by_field['department'],
        **data_by_field['first_name'],
        **data_by_field['last_name'],
        **data_by_field['title'],
    )
    base_loaders.store_transformed_model(individual, raw_data_model, db_handler=db_handler)

    account = infrastructure.EntraIdAccount(
        **data_by_field['block_credential'],
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
        **data_by_field['when_created'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    for license in data_by_field['licenses']['name']:
        microsoft_assigned_product = infrastructure.MicrosoftAssignedProduct(
            name=license,
        )
        base_loaders.store_transformed_model(microsoft_assigned_product, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(
            microsoft_assigned_product,
            relations.IsAllocatedTo(),
            account,
            db_handler=db_handler,
        )
    base_loaders.save_relation_if_models_exist(individual, relations.Uses(), account, db_handler=db_handler)


def load_visio_usage(merged_data, data_by_field, raw_data_model, db_handler=db):
    reliability = {
        '_reliability': data_by_field['last_activity_date'].pop('_reliability'),
    }

    account = infrastructure.EntraIdAccount(
        **data_by_field['display_name'],
        **data_by_field['user_principal_name'],
    )
    base_loaders.store_transformed_model(account, raw_data_model, db_handler=db_handler)

    usage = infrastructure.Usage(
        **data_by_field['last_activity_date'],
        **reliability,
    )
    base_loaders.store_transformed_model(usage, raw_data_model, db_handler=db_handler)
    if merged_data['web'] == 'True':
        online_component = infrastructure.OnlineComponent(
            name='visio',
            publisher='microsoft',
            **reliability,
        )
        base_loaders.store_transformed_model(online_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), online_component, db_handler=db_handler)

    if merged_data['desktop'] == 'True':
        web_component = infrastructure.WebComponent(
            name='visio',
            publisher='microsoft',
        )
        base_loaders.store_transformed_model(web_component, raw_data_model, db_handler=db_handler)
        base_loaders.save_relation_if_models_exist(usage, relations.Accesses(), web_component, db_handler=db_handler)

    base_loaders.save_relation_if_models_exist(account, relations.Creates(), usage, db_handler=db_handler)
