# %%
from functools import partial

from zae_data_models import hyperion

from raw_data_loading import validators
from raw_data_loading.hyperion.provisioning_report import processors, regexes

SECTIONS = [
    {
        'name': 'Provisioning report Metadata',
        'regex': regexes.METADATA,
        'processor': processors.provisioning_metadata,
    },
    {
        'name': 'Provisioning report User Data',
        'regex': regexes.PROVISION_REPORT_SECTION,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'English User Data - standard',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Application Group,Application,User@Directory,Role',
                ),
                'processor': partial(
                    processors.process_user_provisioning,
                    model=hyperion.Provisioning,
                    mapping={
                        'Application Group': 'application_group',
                        'Application': 'application_subgroup',
                        'User@Directory': 'user_directory',
                        'Role': 'role',
                    },
                ),
            },
            {
                'name': 'English User Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Application Group,Application,User@Directory,Role,Inheritance Information',
                ),
                'processor': partial(
                    processors.process_user_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'Application Group': 'application_group',
                        'Application': 'application_subgroup',
                        'User@Directory': 'user_directory',
                        'Role': 'role',
                        'Inheritance Information': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'English Group Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Application Group,Application,Group@Directory,Role,Inheritance Information',
                ),
                'processor': partial(
                    processors.process_group_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'Application Group': 'application_group',
                        'Application': 'application_subgroup',
                        'Group@Directory': 'group_directory',
                        'Role': 'role',
                        'Inheritance Information': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'French User Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Groupe d’applications,Application,Utilisateur@Annuaire,Rôle,Informations d’héritage',
                ),
                'processor': partial(
                    processors.process_user_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'Groupe d’applications': 'application_group',
                        'Application': 'application_subgroup',
                        'Utilisateur@Annuaire': 'user_directory',
                        'Rôle': 'role',
                        'Informations d’héritage': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'Italian User Data - alternate encoding with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Gruppo applicazioni,Applicazione,Utente@Directory,Ruolo,Informazioni eredit�',
                ),
                'processor': partial(
                    processors.process_user_provisioning,
                    model=hyperion.Provisioning,
                    mapping={
                        'Gruppo applicazioni': 'application_group',
                        'Applicazione': 'application_subgroup',
                        'Utente@Directory': 'user_directory',
                        'Ruolo': 'role',
                        'Informazioni eredit�': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'Italian User Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Gruppo applicazioni,Applicazione,Utente@Directory,Ruolo,Informazioni eredità',
                ),
                'processor': partial(
                    processors.process_user_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'Gruppo applicazioni': 'application_group',
                        'Applicazione': 'application_subgroup',
                        'Utente@Directory': 'user_directory',
                        'Ruolo': 'role',
                        'Informazioni eredità': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'Japanese User Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='アプリケーション・グループ,アプリケーション,ユーザー@ディレクトリ,役割,継承情報',
                ),
                'processor': partial(
                    processors.process_user_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'アプリケーション・グループ': 'application_group',
                        'アプリケーション': 'application_subgroup',
                        'ユーザー@ディレクトリ': 'user_directory',
                        '役割': 'role',
                        '継承情報': 'inheritance_information',
                    },
                ),
            },
            {
                'name': 'Spanish User Data - standard',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Grupo de aplicaciones,Aplicación,Usuario@Directorio,Función',
                ),
                'processor': partial(
                    processors.process_user_provisioning,
                    model=hyperion.Provisioning,
                    mapping={
                        'Grupo de aplicaciones': 'application_group',
                        'Aplicación': 'application_subgroup',
                        'Usuario@Directorio': 'user_directory',
                        'Función': 'role',
                    },
                ),
            },
            {
                'name': 'Spanish User Data - alternate encoding',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Grupo de aplicaciones,Aplicaci�n,Usuario@Directorio,Funci�n',
                ),
                'processor': partial(
                    processors.process_user_provisioning,
                    model=hyperion.Provisioning,
                    mapping={
                        'Grupo de aplicaciones': 'application_group',
                        'Aplicaci�n': 'application_subgroup',
                        'Usuario@Directorio': 'user_directory',
                        'Funci�n': 'role',
                    },
                ),
            },
            {
                'name': 'Spanish User Data - standard with inheritance info',
                'regex': regexes.PROVISION_REPORT_SECTION_LANGUAGE.format(
                    header='Grupo de aplicaciones,Aplicación,Usuario@Directorio,Función,Información de herencia',
                ),
                'processor': partial(
                    processors.process_user_provisioning_inheritance,
                    model=hyperion.Provisioning,
                    mapping={
                        'Grupo de aplicaciones': 'application_group',
                        'Aplicación': 'application_subgroup',
                        'Usuario@Directorio': 'user_directory',
                        'Función': 'role',
                        'Información de herencia': 'inheritance_information',
                    },
                ),
            },
        ],
    },
]
