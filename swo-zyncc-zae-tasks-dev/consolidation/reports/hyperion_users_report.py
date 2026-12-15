# %% [markdown]
# # Hyperion Users Report
#
# Generate an Excel report in the output directory

# %%
from itertools import groupby
from operator import attrgetter

from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from shared import consolidated_paths as paths

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~4_hyperion_users_report.xlsx']


# %%
def get_generic_users():
    """Show all distinct users of which user type is 'default'.

    The 'Generic User' column is filled with the user ids. Values for the columns 'First Name',
    'Last Name', and 'Comments' need to be manually added by the analyst.

    """
    filtered_generic_users = db.filter(
        infrastructure.ConsolidatedHyperionUser,
        user_type='default',
    )

    lines = [
        [
            ReportField('Generic User', generic_users, 'user_id'),
        ]
        for generic_users in filtered_generic_users
    ]

    header = [
        ReportField('Generic User'),
        ReportField('First Name'),
        ReportField('Last Name'),
        ReportField('Comments'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_authorized_users():
    """Show all distinct user ids and whether the user is a generic user.

    And show and all application information that the users are authorized to use.

    Application information includes the standard application name, application group, client application name,
    and all environments on which the application has been found.

    """
    path_to_applications = paths.ConsolidatedHyperionUser.to_authorized_applications
    path_to_roles = paths.ConsolidatedHyperionUser.to_roles
    path_from_role_to_apps = paths.ConsolidatedHyperionRolesEntry.to_applications
    path_to_application_groups = paths.ConsolidatedHyperionApplications.to_application_groups

    lines = []

    for hyperion_user in db.all_iter(
        infrastructure.ConsolidatedHyperionUser,
        select_related=[path_to_applications, path_to_roles],
    ):
        related_applications = hyperion_user._related[path_to_applications]
        related_roles = hyperion_user._related[path_to_roles]

        grouped_applications = [
            list(applications)
            for _, applications in groupby(
                sorted(related_applications, key=attrgetter('client_application_name', 'environment')),
                key=attrgetter('client_application_name'),
            )
        ]

        application_lines = []
        for applications in grouped_applications:
            environments = {application.environment for application in applications}

            application = applications[0]
            name = application.standard_application_name.title() if application.standard_application_name else None

            related_application_groups = db.get_related(application, path_to_application_groups)
            groups = (
                ', '.join(group.application_group for group in related_application_groups)
                if related_application_groups
                else None
            )

            list_of_roles = set()
            for role in related_roles:
                if db.get_related_iter(
                    role,
                    path_from_role_to_apps,
                    client_application_name=application.client_application_name,
                ):
                    list_of_roles.add(role.role_name)

            application_lines.append(
                {
                    'data': [
                        ReportField('Software License', application, 'standard_application_name', value=name),
                        ReportField('Environment/Server', value=', '.join(environments)),
                        ReportField('Application', application, 'client_application_name'),
                        ReportField('Application Group', value=groups),
                        ReportField('Role(s) per Application', value=', '.join(list_of_roles)),
                    ],
                },
            )

        lines.append(
            {
                'data': [
                    ReportField('User ID', hyperion_user, 'user_id'),
                    ReportField('Generic User', value=True if hyperion_user.user_type == 'default' else None),
                ],
                'children': application_lines,
            },
        )

    header = [
        ReportField('Software License'),
        ReportField('Metric'),
        ReportField('User ID'),
        ReportField('Generic User'),
        ReportField('Environment/Server'),
        ReportField('Application Group'),
        ReportField('Application'),
        ReportField('Role(s) per Application'),
        ReportField('Comments'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_authorized_users_with_inheritance_information():
    """Show all distinct user ids and whether the user is a generic user.

    And show and all application information that the users are authorized to use.

    Application information includes the standard application name, application group, client application name,
    and all environments on which the application has been found.

    """
    path_to_applications = paths.ConsolidatedHyperionUser.to_authorized_applications
    path_to_roles = paths.ConsolidatedHyperionUser.to_roles
    path_to_user_groups = paths.ConsolidatedHyperionUser.to_user_groups
    path_to_application_groups = paths.ConsolidatedHyperionApplications.to_application_groups

    lines = []

    hyperion_users = db.all_iter(
        infrastructure.ConsolidatedHyperionUser,
        select_related=[path_to_applications, path_to_roles, path_to_user_groups],
    )

    for hyperion_user in hyperion_users:
        related_applications = hyperion_user._related[path_to_applications]
        related_user_groups = hyperion_user._related[path_to_user_groups]

        related_objects_per_related_user_groups = {
            user_group: db.get_all_related(user_group) for user_group in related_user_groups
        }

        grouped_applications = [
            list(applications)
            for _, applications in groupby(
                sorted(related_applications, key=attrgetter('client_application_name', 'environment')),
                key=attrgetter('client_application_name'),
            )
        ]

        application_lines = []
        for applications in grouped_applications:
            environments = sorted({application.environment for application in applications})
            application = applications[0]
            name = application.standard_application_name.title() if application.standard_application_name else None

            related_application_groups = db.get_related(application, path_to_application_groups)
            groups = (
                ', '.join(sorted({group.application_group for group in related_application_groups}))
                if related_application_groups
                else None
            )

            user_groups_per_list_of_roles_grouped_by_application = {
                group_name: {
                    related_object.role_name
                    for user_group, related_objects in related_objects_per_related_user_groups.items()
                    if user_group.group_name == group_name
                    for related_object in related_objects
                    if (
                        isinstance(related_object, infrastructure.ConsolidatedHyperionRoles)
                        and application in related_objects
                    )
                }
                for group_name in {user_group.group_name for user_group in related_objects_per_related_user_groups}
            }

            # Sorted so the report does not depend on set ordering or on the order the database returns
            list_of_roles_per_user_groups = {
                tuple(sorted(roles)): sorted(
                    user_group
                    for user_group in user_groups_per_list_of_roles_grouped_by_application
                    if user_groups_per_list_of_roles_grouped_by_application[user_group] == roles
                )
                for roles in user_groups_per_list_of_roles_grouped_by_application.values()
                if roles
            }

            for roles_per_user_group, user_groups in sorted(list_of_roles_per_user_groups.items()):
                application_lines.append(
                    {
                        'data': [
                            ReportField('Software License', application, 'standard_application_name', value=name),
                            ReportField('Environment/Server', value=', '.join(environments)),
                            ReportField('Application', application, 'client_application_name'),
                            ReportField('Application Group', value=groups),
                            ReportField('Inheritance Information', value=', '.join(user_groups)),
                            ReportField('Role(s) per Application', value=', '.join(roles_per_user_group)),
                        ],
                    },
                )

        lines.append(
            {
                'data': [
                    ReportField('User ID', hyperion_user, 'user_id'),
                    ReportField('Generic User', value=True if hyperion_user.user_type == 'default' else None),
                ],
                'children': application_lines,
            },
        )

    header = [
        ReportField('Software License'),
        ReportField('Metric'),
        ReportField('User ID'),
        ReportField('Generic User'),
        ReportField('Environment/Server'),
        ReportField('Application Group'),
        ReportField('Application'),
        ReportField('Inheritance Information'),
        ReportField('Role(s) per Application'),
        ReportField('Comments'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_group_information():
    """Show all distinct user ids per user group."""
    path_to_users = paths.ConsolidatedHyperionUserGroup.to_users
    hyperion_user_groups = db.all_iter(infrastructure.ConsolidatedHyperionUserGroup, select_related=[path_to_users])
    hyperion_grouped_users_per_user_group = sorted(
        {
            (hyperion_user_group.group_name, hyperion_user.user_id)
            for hyperion_user_group in hyperion_user_groups
            for hyperion_user in hyperion_user_group._related[path_to_users]
        },
    )

    lines = []

    for hyperion_user_group_name, hyperion_user_id in hyperion_grouped_users_per_user_group:
        lines.append(
            {
                'data': [
                    ReportField('Inheritance Information', value=hyperion_user_group_name),
                    ReportField('User ID', value=hyperion_user_id),
                ],
            },
        )

    header = [
        ReportField('Inheritance Information'),
        ReportField('User ID'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_users_report():
    with ExcelReport('4_hyperion_users_report.xlsx') as report:
        report.add_styled_data_sheet(
            **get_generic_users(),
            name='Generic Accounts Declaration',
        )
        report.add_styled_nested_data_sheet(
            **get_authorized_users(),
            name='Authorized Users',
        )
        report.add_styled_nested_data_sheet(
            **get_authorized_users_with_inheritance_information(),
            name='Authorized Users Inheritance',
        )
        report.add_styled_nested_data_sheet(
            **get_group_information(),
            name='Group Information',
        )


# %%
def run(*args):
    generate_users_report()
    return {'file~4_hyperion_users_report.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
