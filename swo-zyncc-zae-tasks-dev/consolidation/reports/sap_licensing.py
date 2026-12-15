# %%
from zae_data_models import infrastructure, tangible

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from licensing.utils import get_highest_licenses
from shared import consolidated_paths as paths
from transformations.sap.transformers import get_oldest_sap_measurement_date

# %%
INPUT = ['deduplicate_relations']
OUTPUT = ['file~4_sap_licensing.xlsx']

# %%
path_to_user = paths.ConsolidatedIndividual.to_sap_user
path_to_license = paths.ConsolidatedSapUser.to_license_type
path_to_sap_system = paths.ConsolidatedSapUser.to_sap_system


# %%
def increment_counts(license_summary, field, measurement_date, last_logon_date):
    license_summary[field] += 1

    if last_logon_date:
        delta = (measurement_date - last_logon_date).days
        if delta <= 365:
            license_summary['365 Days'][field] += 1
        if delta <= 180:
            license_summary['180 Days'][field] += 1
        if delta <= 90:
            license_summary['90 Days'][field] += 1


# %%
def get_sap_licensing_overview():
    summary = {}

    # Get references date for recent activity periods
    measurement_date = get_oldest_sap_measurement_date()

    # Iterate over individuals, get list of all users associated with this individual
    individuals = db.all(
        tangible.ConsolidatedIndividual,
        select_related=[path_to_user],
    )
    for individual in individuals:
        users = individual._related[path_to_user]

        if not users:
            continue

        # Get the list of allocated licenses from all users of the current individual
        allocated_licenses = {
            license.id: license.description for user in users for license in db.get_related(user, path_to_license)
        }

        if not allocated_licenses:
            continue

        highest_licenses = get_highest_licenses(tuple(sorted(allocated_licenses)))

        # Get the list of last logon dates from all users of the current individual
        last_logon_date = max((user.last_logon_date for user in users if user.last_logon_date), default=None)

        if len(highest_licenses) == 1:
            license_id = highest_licenses[0]
            license_summary = summary.setdefault(
                license_id,
                {
                    'License Type': license_id,
                    'License Description': allocated_licenses[license_id],
                    'Number': 0,
                    'Combi': 0,
                    'Total': 0,
                    '365 Days': {
                        'Number': 0,
                        'Combi': 0,
                        'Total': 0,
                    },
                    '180 Days': {
                        'Number': 0,
                        'Combi': 0,
                        'Total': 0,
                    },
                    '90 Days': {
                        'Number': 0,
                        'Combi': 0,
                        'Total': 0,
                    },
                },
            )

            increment_counts(license_summary, 'Number', measurement_date, last_logon_date)
            increment_counts(license_summary, 'Total', measurement_date, last_logon_date)

        elif len(highest_licenses) > 1:
            # Add combi licenses
            combi_license = ' '.join(highest_licenses)
            license_description = 'Combination of User Types: ' + ', '.join(
                allocated_licenses[license_id] for license_id in highest_licenses
            )

            combi_summary = summary.setdefault(
                combi_license,
                {
                    'License Type': combi_license,
                    'License Description': license_description,
                    'Number': 0,
                    'Total': 0,
                    '365 Days': {
                        'Number': 0,
                        'Total': 0,
                    },
                    '180 Days': {
                        'Number': 0,
                        'Total': 0,
                    },
                    '90 Days': {
                        'Number': 0,
                        'Total': 0,
                    },
                },
            )

            increment_counts(combi_summary, 'Number', measurement_date, last_logon_date)
            increment_counts(combi_summary, 'Total', measurement_date, last_logon_date)

            # For combi licenses, increment combi count for each license part of the combi
            for license_id in highest_licenses:
                license_summary = summary.setdefault(
                    license_id,
                    {
                        'License Type': license_id,
                        'License Description': allocated_licenses[license_id],
                        'Number': 0,
                        'Combi': 0,
                        'Total': 0,
                        '365 Days': {
                            'Number': 0,
                            'Combi': 0,
                            'Total': 0,
                        },
                        '180 Days': {
                            'Number': 0,
                            'Combi': 0,
                            'Total': 0,
                        },
                        '90 Days': {
                            'Number': 0,
                            'Combi': 0,
                            'Total': 0,
                        },
                    },
                )

                increment_counts(license_summary, 'Combi', measurement_date, last_logon_date)
                increment_counts(license_summary, 'Total', measurement_date, last_logon_date)

    # Prepare data for report
    lines = [
        [
            ReportField('License Type', value=license_type),
            ReportField('License Description', value=license['License Description']),
            ReportField('Number', value=license['Number']),
            ReportField('Combi', value=license.get('Combi')),
            ReportField('Total', value=license['Total']),
            *(
                ReportGroup(
                    period,
                    ReportField('Number', value=license[period]['Number']),
                    ReportField('Combi', value=license[period].get('Combi')),
                    ReportField('Total', value=license[period]['Total']),
                )
                for period in ['365 Days', '180 Days', '90 Days']
            ),
            ReportField('Measurement Date', value=measurement_date.date()),
        ]
        for license_type, license in sorted(summary.items())
    ]

    return {'data': lines, 'header': lines[0] if lines else []}


def get_sap_systems_overview():
    # Define paths and get the list of all individuals
    sap_systems_all = db.all(infrastructure.ConsolidatedSapSystem)
    individuals = db.all(
        tangible.ConsolidatedIndividual,
        select_related=[path_to_user],
    )

    lines = []

    measurement_date = get_oldest_sap_measurement_date()

    # Iterate over individuals, get list of all users associated with this individual
    for individual in individuals:
        users = individual._related[path_to_user]
        if not users:
            continue

        systems = {}
        for user in users:
            # For each user account get sap system and allocated license
            sap_system = db.get_one_related(user, path_to_sap_system)
            try:
                license = db.get_one_related(user, path_to_license).id
            except ObjectDoesNotExist:
                license = None

            # Use 'Unknown' when id is None (or empty)
            sap_system_id = sap_system.id or 'Unknown'
            # Add sap system along with last logon date and license per individual
            system_info = systems.setdefault(sap_system_id, {})

            if license is not None:
                system_info.setdefault('license', set()).add(license)
            if user.last_logon_date:
                system_info['last logon date'] = max(
                    system_info.get('last logon date', user.last_logon_date.date()),
                    user.last_logon_date.date(),
                )

        if not systems:
            # Ignore individuals without any SapUser accounts
            continue

        allocated_licenses = {license.id for user in users for license in db.get_related(user, path_to_license)}
        highest_licenses = get_highest_licenses(tuple(sorted(allocated_licenses)))

        if not highest_licenses:
            # Ignore individuals without any licenses
            continue

        license_type = ' '.join(sorted(highest_licenses))

        # Identify applicable licenses for total, 365, 180 and 90 days per individual
        days_ranges = {
            365: 'Inactive',
            180: 'Inactive',
            90: 'Inactive',
        }

        last_logon_date = max((user.last_logon_date for user in users if user.last_logon_date), default=None)

        if last_logon_date:
            delta = (measurement_date - last_logon_date).days
            for days_range in days_ranges:
                if delta <= days_range:
                    days_ranges[days_range] = license_type

        # Get first user with a displayable name for the individual
        display_name = next((user.display_name for user in users if user.display_name), '(unknown)')

        lines.append(
            [
                ReportField('User', value=f'{display_name} [{len(users)}]'),
                ReportField('Total Licenses', value=license_type),
                ReportField('Licenses 365 Days', value=days_ranges[365]),
                ReportField('Licenses 180 Days', value=days_ranges[180]),
                ReportField('Licenses 90 Days', value=days_ranges[90]),
                ReportField('Measurement Date', value=measurement_date.date()),
                *[
                    ReportGroup(
                        system,
                        ReportField('License', value=' '.join(sorted(system_summary.get('license', [])))),
                        ReportField('Last Logon Date', value=system_summary.get('last logon date')),
                    )
                    for system, system_summary in systems.items()
                ],
            ],
        )

    header = [
        ReportField('User'),
        ReportField('Total Licenses'),
        ReportField('Licenses 365 Days'),
        ReportField('Licenses 180 Days'),
        ReportField('Licenses 90 Days'),
        ReportField('Measurement Date'),
        *[
            ReportGroup(
                system,
                ReportField('License'),
                ReportField('Last Logon Date'),
            )
            for system in sorted({system.id or 'Unknown' for system in sap_systems_all})
        ],
    ]

    return {'data': lines, 'header': header}


# %%
def generate_sap_licensing_report():
    with ExcelReport('4_sap_licensing.xlsx', use_cell_variants=False) as report:
        report.add_cover_sheet(show_index=True)
        report.add_styled_data_sheet(
            **get_sap_licensing_overview(),
            name='Overview',
            show_branding=False,
            index_description='Report on SAP licensing overview.',
            row_height_20=True,
        )
        report.add_styled_data_sheet(
            **get_sap_systems_overview(),
            name='SAP Systems',
            show_branding=False,
            index_description='Report on SAP systems overview.',
            row_height_20=True,
        )


# %%
def run(*args):
    generate_sap_licensing_report()
    return {'file~4_sap_licensing.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
