# %%
from functools import partial

from zae_data_models import sap

from transformations import base_loaders, base_transformers, base_validators, lookup_tables
from transformations.sap import loaders, transformers, validators

TRANSFORMATIONS = [
    {
        'name': 'System, Instance, User, and Group from USR02',
        'model_class': sap.Usr02,
        'validators': {
            '_evidence_set_id': validators.validate_system_configuration,
            'client_name': partial(base_validators.is_integer, allow_none=True),
            'creation_date_of_user_master': validators.is_date_or_null,
            'last_logon_date': validators.is_date_or_null,
            'user_lock_status': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.users.USER_LOCK_STATUS,
                table_name='sap.users.USER_LOCK_STATUS',
                allow_none=True,
            ),
            'user_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.users.USER_TYPES,
                table_name='sap.users.USER_TYPES',
                allow_none=True,
            ),
            'valid_from': validators.is_date_or_null,
            'valid_to': validators.is_date_or_null,
        },
        'transformers': {
            '_evidence_set_id': transformers.transform_system_configuration,
            'client_name': partial(base_transformers.noop, field_name='name'),
            'creation_date_of_user_master': partial(transformers.transform_date, field_name='creation_date'),
            'last_logon_date': partial(transformers.transform_date, field_name='last_logon_date'),
            'user_group': partial(base_transformers.noop, field_name='name'),
            'user_lock_status': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.users.USER_LOCK_STATUS,
                allow_none=True,
            ),
            'user_name': partial(base_transformers.noop, field_name='name'),
            'user_type': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.users.USER_TYPES,
                allow_none=True,
            ),
            'valid_from': partial(transformers.transform_date, field_name='valid_from'),
            'valid_to': partial(transformers.transform_date, field_name='valid_to'),
        },
        'loader': loaders.user_info_from_usr02,
    },
    {
        'name': 'SoftwareProductGroup, Installation, and System from SystemData',
        'model_class': sap.SystemData,
        'validators': {
            'installation_number': base_validators.is_integer,
            'system_number': base_validators.is_integer,
            'system_role': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.systems.SYSTEM_ROLES,
                table_name='sap.systems.SYSTEM_ROLES',
                allow_none=True,
            ),
        },
        'transformers': {
            'installation_name': partial(base_transformers.noop, field_name='name'),
            'installation_number': partial(base_transformers.make_integer, field_name='number'),
            'software_product': partial(base_transformers.noop, field_name='name'),
            'system_id': partial(base_transformers.noop, field_name='id'),
            'system_name': partial(base_transformers.noop, field_name='name'),
            'system_number': partial(base_transformers.make_integer, field_name='number'),
            'system_role': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.systems.SYSTEM_ROLES,
                allow_none=True,
            ),
        },
        'loader': loaders.system_info_from_systemdata,
    },
    {
        'name': 'System, Instance, User, Group, and License Type from UserClassification',
        'model_class': sap.UserClassification,
        'filters': {
            'classification_type_text__notin': [
                't unclassified technical users',
                'x user excluded',
            ],
        },
        'validators': {
            '_evidence_set_id': validators.validate_system_configuration,
            'client': partial(base_validators.is_integer, allow_none=True),
            'contractual_user_type_id': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.license_types.LICENSE_TYPES,
                table_name='sap.license_types.LICENSE_TYPES',
                allow_none=True,
            ),
            'last_logon_date': validators.is_date_or_null,
            'technical_user_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.users.USER_TYPES,
                table_name='sap.users.USER_TYPES',
                allow_none=True,
            ),
            'valid_from_date': validators.is_date_or_null,
            'valid_to_date': validators.is_date_or_null,
        },
        'transformers': {
            '_evidence_set_id': transformers.transform_system_configuration,
            'client': partial(base_transformers.noop, field_name='name'),
            'contractual_user_type_id': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.license_types.LICENSE_TYPES,
                allow_none=True,
            ),
            'last_logon_date': partial(transformers.transform_date, field_name='last_logon_date'),
            'technical_user_type': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.users.USER_TYPES,
                allow_none=True,
            ),
            'user_group': partial(base_transformers.noop, field_name='name'),
            'user_name': partial(base_transformers.noop, field_name='name'),
            'valid_from_date': partial(transformers.transform_date, field_name='valid_from'),
            'valid_to_date': partial(transformers.transform_date, field_name='valid_to'),
        },
        'loader': loaders.user_info_from_userclassification,
    },
    {
        'name': 'AbstractMachine, SoftwareComponent, Installation, and System from SystemConfiguration',
        'model_class': sap.SystemConfiguration,
        'validators': {
            'installation_number': partial(base_validators.is_integer, allow_none=True),
            'system_number': partial(base_validators.is_integer, allow_none=True),
            'system_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.systems.SYSTEM_ROLES,
                table_name='sap.systems.SYSTEM_ROLES',
                allow_none=True,
            ),
        },
        'transformers': {
            'customer_key': partial(base_transformers.noop, field_name='publisher'),
            'installation_number': partial(base_transformers.make_integer, field_name='number', allow_none=True),
            'sap_system_id': partial(base_transformers.noop, field_name='id'),
            'system_database': partial(base_transformers.noop, field_name='name'),
            'system_number': partial(base_transformers.make_integer, field_name='number', allow_none=True),
            'system_type': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.systems.SYSTEM_ROLES,
                allow_none=True,
            ),
        },
        'loader': loaders.system_info_from_systemconfiguration,
    },
    {
        'name': 'Component from InstalledComponents',
        'model_class': sap.InstalledComponents,
        'transformers': {
            'component_name': partial(base_transformers.noop, field_name='name'),
            'patch_level': partial(base_transformers.noop, field_name='patch_level'),
            'release_code': partial(base_transformers.noop, field_name='release_code'),
        },
        'loader': loaders.component_info_from_installedcomponents,
    },
    {
        'name': 'System, Instance, User, and License Type from UserData',
        'model_class': sap.UserData,
        'validators': {
            'classification_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.users.USER_TYPES,
                table_name='sap.users.USER_TYPES',
                allow_none=True,
            ),
            'creation_date': validators.is_date_or_null,
            'license_type': partial(
                base_validators.is_in_lookup_table,
                table=lookup_tables.sap.license_types.LICENSE_TYPES,
                table_name='sap.license_types.LICENSE_TYPES',
                allow_none=True,
            ),
            'part_id': partial(base_validators.is_integer, allow_none=True),
            'last_login_date': validators.is_date_or_null,
        },
        'transformers': {
            'classification_type': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.users.USER_TYPES,
                allow_none=True,
            ),
            'creation_date': partial(transformers.transform_date, field_name='creation_date'),
            'email': partial(base_transformers.noop, field_name='email'),
            'first_name': partial(base_transformers.noop, field_name='first_name'),
            'last_login_date': partial(transformers.transform_date, field_name='last_logon_date'),
            'last_name': partial(base_transformers.noop, field_name='last_name'),
            'license_type': partial(
                base_transformers.lookup,
                table=lookup_tables.sap.license_types.LICENSE_TYPES,
                allow_none=True,
            ),
            'part_id': transformers.get_client_based_on_part,
            'sap_user_id': partial(base_transformers.noop, field_name='name'),
        },
        'loader': loaders.user_info_from_userdata,
    },
    {
        'name': 'Authorizations and Roles from Agr1251 with no high_search_range',
        'model_class': sap.Agr1251,
        'filters': {
            'high_search_range': None,
        },
        'validators': {
            'client': partial(base_validators.is_integer, allow_none=True),
            'role': base_validators.is_not_none,
            'field_name': validators.validate_field_name,
            'low_search_range': validators.validate_low_search_range,
        },
        'transformers': {
            'client': partial(base_transformers.noop, field_name='name'),
            'role': partial(base_transformers.noop, field_name='name'),
            'low_search_range': partial(transformers.transform_low_search_range, field_name='low_search_range'),
        },
        'loader': loaders.authorizations_from_agr1251,
    },
    {
        'name': 'System, Instance, Role, User, and Authorization from AGR_USERS',
        'model_class': sap.AgrUsers,
        'validators': {
            'client_id': partial(base_validators.is_integer, allow_none=True),
            'end_date': base_validators.is_date,
            'role': base_validators.is_not_none,
            'user_name': base_validators.is_not_none,
        },
        'transformers': {
            'client_id': partial(base_transformers.noop, field_name='name'),
            'end_date': partial(transformers.transform_date, field_name='valid_to'),
            'role': partial(base_transformers.make_lowercase, field_name='name'),
            'user_name': partial(base_transformers.make_lowercase, field_name='name'),
        },
        'loader': loaders.user_info_from_agr_users,
    },
    {
        'name': 'Dummy transformation to verify measurement dates from MeasurementInformation',
        'model_class': sap.MeasurementInformation,
        'validators': {
            'measurement_date': base_validators.is_date,
        },
        'loader': partial(base_loaders.dummy_loader),
    },
    {
        'name': 'SapInstance, Usage and SapEngine from MeasurementStatistics',
        'model_class': sap.MeasurementStatistics,
        'filters': {
            'unit__ne': None,
        },
        'validators': {
            'status_check': partial(validators.is_one_of_soft, values={'okay'}, field='status_check'),
            'part_id': validators.is_integer_soft,
            'client_id': validators.is_client_id_or_null_soft,
            'period_start_date': validators.is_date_or_null_soft,
            'period_end_date': validators.is_date_or_null_soft,
            'counter': validators.is_integer_soft,
            'stat_system_generic_id': validators.is_stat_system_generic_id,
            'unit': validators.is_unit_soft,
        },
        'transformers': {
            'part_id': partial(transformers.get_client_based_on_part, field_name='name'),
            'client_id': partial(base_transformers.noop, field_name='name'),
            'period_start_date': partial(transformers.transform_date, field_name='period_start_date'),
            'period_end_date': partial(transformers.transform_date, field_name='period_end_date'),
            'counter': partial(transformers.make_integer_soft, field_name='counter'),
            'stat_system_generic_id': partial(
                transformers.transform_stat_system_generic_id,
                field_name='stat_system_generic_id',
            ),
            'unit': partial(transformers.transform_unit, field_name='unit'),
        },
        'loader': loaders.infrastructure_from_measurement_statistics,
    },
    {
        'name': 'Dummy transformation to verify the engine status of MeasurementStatistics without a unit',
        'model_class': sap.MeasurementStatistics,
        'filters': {
            'unit': None,
        },
        'validators': {
            # Ignores other generic ids, which keeps the status check below limited to engine results.
            'stat_system_generic_id': validators.is_engine_generic_id_or_ignore,
            'status_check': partial(validators.is_one_of_soft, values={'okay'}, field='status_check'),
        },
        'loader': partial(base_loaders.dummy_loader),
    },
]
