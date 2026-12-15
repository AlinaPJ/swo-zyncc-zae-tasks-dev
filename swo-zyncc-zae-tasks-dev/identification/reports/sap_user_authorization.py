# %%
import copy

from zae_data_models import (
    infrastructure,
    tangible,
)

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from shared import consolidated_paths as paths
from transformations import lookup_tables
from transformations.sap.transformers import get_oldest_sap_measurement_date

# %%
INPUT = ['identification']
OUTPUT = ['file~5_sap_user_authorization.xlsx']


# %%
def get_sap_licenses_overview():
    # Define paths and get the list of all individuals
    users = db.all(infrastructure.ConsolidatedSapUser)
    path_to_authorization = paths.ConsolidatedSapUser.to_authorization
    path_to_license = paths.ConsolidatedSapUser.to_product_via_authorization
    summary = copy.deepcopy(lookup_tables.sap.license_types.LICENSE_TYPES)
    for license_id in summary:
        summary[license_id]['Number'] = 0

    measurement_date = get_oldest_sap_measurement_date()

    for user in users:
        authorizations = db.get_related_iter(
            user,
            path_to_authorization,
            valid_to__gte=measurement_date,
            select_related=[path_to_license],
        )
        licenses = {license for authorization in authorizations for license in authorization._related[path_to_license]}
        for license in licenses:
            summary[license.name]['Number'] += 1

    summary = [license for license in summary.values() if license['Number'] >= 1]

    # Generate report data
    lines = [
        [
            ReportField('License Type', value=license['id']),
            ReportField('License Description', value=license['description']),
            ReportField('Number', value=license['Number']),
        ]
        for license in summary
    ]

    return {'data': lines, 'header': lines[0] if lines else []}


# %%
def get_sap_systems_overview():
    # Define paths and get the list of all individuals
    sap_systems_all = db.all(infrastructure.ConsolidatedSapSystem)
    path_to_user = paths.ConsolidatedIndividual.to_sap_user
    path_to_sap_system = paths.ConsolidatedSapUser.to_sap_system
    path_to_authorization = paths.ConsolidatedSapUser.to_authorization
    path_to_license = paths.ConsolidatedSapUser.to_product_via_authorization
    path_individual_to_product = paths.ConsolidatedIndividual.to_software_product
    individuals = db.filter(
        tangible.ConsolidatedIndividual,
        select_related=[
            path_to_user,
            path_individual_to_product,
        ],
        **{path_individual_to_product: True},
    )
    lines = []
    measurement_date = get_oldest_sap_measurement_date()

    # Iterate over individuals, get list of all users associated with this individual
    for individual in individuals:
        users = individual._related[path_to_user]
        display_name = next((user.display_name for user in users if user.display_name), '(unknown)')
        systems = {}

        for user in users:
            # For each user account get authorizations, licenses and sap_system
            sap_system = db.get_one_related(user, path_to_sap_system)
            sap_system_id = sap_system.id or 'Unknown'
            authorizations = db.get_related_iter(
                user,
                path_to_authorization,
                valid_to__gte=measurement_date,
                select_related=[path_to_license],
            )
            licenses = {
                license.name for authorization in authorizations for license in authorization._related[path_to_license]
            }

            systems.setdefault(sap_system_id, licenses).update(licenses)

        total_licenses = set().union(*systems.values())

        lines.append(
            [
                ReportField('User', value=f'{display_name} [{len(users)}]'),
                ReportField('Total Licenses', value=' '.join(sorted(total_licenses))),
                ReportField('Measurement Date', value=measurement_date.date()),
                *[
                    ReportGroup(
                        system,
                        ReportField('licenses', value=' '.join(sorted(licenses))),
                    )
                    for system, licenses in systems.items()
                ],
            ],
        )

    header = [
        ReportField('User'),
        ReportField('Total Licenses'),
        ReportField('Measurement Date'),
        *[
            ReportGroup(
                system,
                ReportField('licenses'),
            )
            for system in sorted({system.id or 'Unknown' for system in sap_systems_all})
        ],
    ]

    return {'data': lines, 'header': header}


# %%
def generate_sap_user_authorization_report():
    with ExcelReport('5_sap_user_authorization.xlsx') as report:
        report.add_styled_data_sheet(
            **get_sap_licenses_overview(),
            name='Overview',
        )
        report.add_styled_data_sheet(
            **get_sap_systems_overview(),
            name='SAP Systems',
        )


# %%
def run(*args):
    generate_sap_user_authorization_report()
    return {'file~5_sap_user_authorization.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
