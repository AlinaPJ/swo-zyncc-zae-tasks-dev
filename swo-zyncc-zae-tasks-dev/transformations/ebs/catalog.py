# %%
from functools import partial

from zae_data_models import ebs, infrastructure

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.ebs import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'User from FndUser',
        'model_class': ebs.FndUser,
        'validators': {
            'creation_date': base_validators.is_date_in_the_past,
            'email_address': base_validators.is_email_address,
            'employee_id': partial(base_validators.is_integer, allow_none=True),
            'end_date': partial(validators.is_date, allow_none=True),
            'last_logon_date': base_validators.is_date_in_the_past,
            'start_date': base_validators.is_date,
            'user_id': partial(base_validators.is_integer, allow_negative=True),
            'user_name': base_validators.is_not_none,
        },
        'transformers': {
            'creation_date': partial(transformers.transform_date, field_name='creation_date'),
            'email_address': partial(base_transformers.make_lowercase, field_name='email_address'),
            'employee_id': partial(base_transformers.noop, field_name='employee_id'),
            'end_date': partial(transformers.transform_date, field_name='valid_to'),
            'last_logon_date': partial(transformers.transform_date, field_name='last_logon_date'),
            'start_date': partial(transformers.transform_date, field_name='valid_from'),
            'user_id': partial(base_transformers.noop, field_name='id'),
            'user_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': loaders.load_fnd_user,
    },
    {
        'name': 'Application, Authorization and Responsibility and User from FndUserRespGroupsAll',
        'model_class': ebs.FndUserRespGroupsAll,
        'validators': {
            'responsibility_application_id': base_validators.is_integer,
            'end_date': partial(validators.is_date, allow_none=True),
            'start_date': base_validators.is_date,
            'responsibility_id': base_validators.is_integer,
            'user_id': base_validators.is_integer,
        },
        'transformers': {
            'responsibility_application_id': partial(base_transformers.noop, field_name='id'),
            'end_date': partial(transformers.transform_date, field_name='valid_to'),
            'start_date': partial(transformers.transform_date, field_name='valid_from'),
            'responsibility_id': partial(base_transformers.noop, field_name='id'),
            'user_id': partial(base_transformers.noop, field_name='id'),
        },
        'loader': loaders.load_fnd_user_resp_groups_all,
    },
    {
        'name': 'Application and Responsibility from FndResponsibility',
        'model_class': ebs.FndResponsibility,
        'validators': {
            'application_id': base_validators.is_integer,
            'creation_date': base_validators.is_date_in_the_past,
            'end_date': partial(validators.is_date, allow_none=True),
            'responsibility_id': base_validators.is_integer,
            'start_date': base_validators.is_date,
            'version': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.ebs.ebs_lookup_table.RESPONSIBILITY_VERSIONS,
                table_name='ebs.ebs_lookup_table.RESPONSIBILITY_VERSIONS',
                allow_none=True,
            ),
        },
        'transformers': {
            'application_id': partial(base_transformers.noop, field_name='id'),
            'creation_date': partial(transformers.transform_date, field_name='creation_date'),
            'end_date': partial(transformers.transform_date, field_name='valid_to'),
            'responsibility_id': partial(base_transformers.noop, field_name='id'),
            'start_date': partial(transformers.transform_date, field_name='valid_from'),
            'version': partial(transformers.make_uppercase, allow_none=True, field_name='version'),
        },
        'loader': loaders.load_fnd_user_responsibility,
    },
    {
        'name': 'Application and Responsibility from FndResponsibilityTl',
        'model_class': ebs.FndResponsibilityTl,
        'validators': {
            'application_id': base_validators.is_integer,
            'language': base_validators.is_not_none,
            'responsibility_id': base_validators.is_integer,
            'responsibility_name': base_validators.is_not_none,
        },
        'transformers': {
            'application_id': partial(base_transformers.noop, field_name='id'),
            'description': partial(base_transformers.noop, field_name='description'),
            'language': partial(transformers.make_uppercase, field_name='language'),
            'responsibility_id': partial(base_transformers.noop, field_name='id'),
            'responsibility_name': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.load_fnd_user_responsibility_tl,
    },
    {
        'name': 'Application from FndApplication',
        'model_class': ebs.FndApplication,
        'validators': {
            'application_id': base_validators.is_integer,
            'application_short_name': base_validators.is_not_none,
        },
        'transformers': {
            'application_id': partial(base_transformers.noop, field_name='id'),
            'application_short_name': partial(transformers.make_uppercase, field_name='short_name'),
        },
        'loader': partial(
            base_loaders.store_transformed_data,
            model_class=infrastructure.EbsApplication,
        ),
    },
    {
        'name': 'Application from FndApplicationTl',
        'model_class': ebs.FndApplicationTl,
        'validators': {
            'application_id': base_validators.is_integer,
            'application_name': base_validators.is_not_none,
            'language': base_validators.is_not_none,
        },
        'transformers': {
            'application_id': partial(base_transformers.noop, field_name='id'),
            'application_name': partial(base_transformers.noop, field_name='name'),
            'description': partial(base_transformers.noop, field_name='description'),
            'language': partial(transformers.make_uppercase, field_name='language'),
        },
        'loader': loaders.load_fnd_application_tl,
    },
    {
        'name': 'User and Login from FndLogins',
        'model_class': ebs.FndLogins,
        'validators': {
            'user_id': base_validators.is_integer,
            'login_id': base_validators.is_integer,
            'start_time': base_validators.is_date_in_the_past,
            'end_time': base_validators.is_date_or_null,
        },
        'transformers': {
            'user_id': partial(base_transformers.noop, field_name='id'),
            'login_id': partial(base_transformers.noop, field_name='id'),
            'start_time': partial(transformers.transform_date, field_name='start_time'),
            'end_time': partial(transformers.transform_date, field_name='end_time'),
        },
        'loader': loaders.load_fnd_logins,
    },
    {
        'name': 'Login, Responsibility and Application from FndLoginResponsibilities',
        'model_class': ebs.FndLoginResponsibilities,
        'validators': {
            'login_id': base_validators.is_integer,
            'end_time': base_validators.is_date_or_null,
            'responsibility_id': base_validators.is_integer,
            'start_time': base_validators.is_date_in_the_past,
            'resp_appl_id': base_validators.is_integer,
        },
        'transformers': {
            'login_id': partial(base_transformers.noop, field_name='id'),
            'end_time': partial(transformers.transform_date, field_name='end_time'),
            'responsibility_id': partial(base_transformers.noop, field_name='id'),
            'start_time': partial(transformers.transform_date, field_name='start_time'),
            'resp_appl_id': partial(base_transformers.noop, field_name='id'),
        },
        'loader': loaders.load_fnd_login_responsibilities,
    },
]
