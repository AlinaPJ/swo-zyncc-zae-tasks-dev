# %%
# EBS Users per Responsibility Report

# Generate an Excel report in the output directory

# %%
from datetime import datetime

from zae_data_models import files, infrastructure, oracle_db

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField

from inventory.ebs import EbsApplication
from shared import consolidated_paths as paths

# %%
INPUT = ['consumptions']
OUTPUT = ['file~5_ebs_users_per_responsibility.xlsx']


# %%
def from_str_to_datetime(date_string):
    date_formats = ['%d/%m/%Y %H:%M', '%m/%d/%Y %H:%M', '%d/%m/%Y', '%m/%d/%Y %H:%M:%S']

    for date_format in date_formats:
        try:
            date_object = datetime.strptime(date_string, date_format)
            return date_object.date()
        except ValueError:
            pass

    raise ValueError(f'Unsupported date format: {date_string}')


# %%
def get_users_per_responsibility():
    """Show all users responsibility combinations and the related application'."""
    path_to_usage = paths.ConsolidatedEbsUser.to_login

    path_from_user_to_available_responsibilities = paths.ConsolidatedEbsUser.to_available_responsibilities

    path_from_responsibility_to_logins = paths.ConsolidatedEbsResponsibility.to_logins

    path_from_responsibility_to_application = paths.ConsolidatedEbsResponsibility.to_application

    path_to_authorization = paths.ConsolidatedEbsResponsibility.to_authorization

    path_from_authorization_to_user = paths.ConsolidatedEbsAuthorization.to_user_id

    path_to_fnd_user = paths.ConsolidatedEbsUser.to_fnd_user

    all_ebs_users = db.all_iter(
        infrastructure.ConsolidatedEbsUser,
        select_related=[
            path_to_usage,
            path_from_user_to_available_responsibilities,
        ],
    )

    path_from_application_to_product = paths.ConsolidatedEbsApplication.to_product_via_responsibility

    path_from_responsibility_to_ebs_fnd_responsibility = paths.ConsolidatedEbsResponsibility.to_fnd_responsibility

    path_from_responsibility_to_ebs_fnd_responsibility_tl = paths.ConsolidatedEbsResponsibility.to_fnd_responsibility_tl

    ebs_selfcheck_modules = [
        '0',
        '1',
        '160',
        '174',
        '175',
        '190',
        '231',
        '265',
        '515',
        '535',
        '542',
        '600',
        '601',
        '602',
        '603',
        '690',
        '872',
        '874',
    ]

    lines = []

    for user in all_ebs_users:
        evidence_set_id = db.get_one_related(user, path_to_fnd_user)._evidence_set_id
        evidence_set = db.get(files.EvidenceSet, _id=evidence_set_id)
        # TODO: Use transform_datetime function for transforming it or use get_oldest_ebs_collection_date
        collection_date = from_str_to_datetime(
            next(entry.sysdate for entry in db.filter_iter(oracle_db.Dual, _evidence_set_id=evidence_set_id)),
        )
        user_status = 'Enabled'  # Assuming users are initially enabled, adjust as needed
        if user.valid_to is not None and user.valid_to.date() < collection_date:
            user_status = 'Disabled'

        if user_status == 'Enabled' and int(user.id) >= 1000:
            # Users with id < 1000 are automatically created seed users not representing real users
            user_description = ''
            if user.email_address:
                user_description += f'email: {user.email_address}'

            for responsibility in user._related[path_from_user_to_available_responsibilities]:
                if db.get_related(responsibility, path_from_responsibility_to_ebs_fnd_responsibility) or db.get_related(
                    responsibility,
                    path_from_responsibility_to_ebs_fnd_responsibility_tl,
                ):
                    application = db.get_one_related(responsibility, path_from_responsibility_to_application)
                    authorizations = db.get_related(
                        responsibility,
                        path_to_authorization,
                        **{path_from_authorization_to_user: user._id},
                    )
                    first_valid_from_authorization = min(
                        (
                            authorization.valid_from
                            for authorization in authorizations
                            if authorization.valid_from is not None
                        ),
                        default=None,
                    )
                    last_valid_to_authorization = max(
                        (
                            authorization.valid_to
                            for authorization in authorizations
                            if authorization.valid_to is not None
                        ),
                        default=None,
                    )

                    logins = db.get_related(responsibility, path_from_responsibility_to_logins)
                    first_usage = min(
                        (login.start_time for login in logins if login.start_time is not None),
                        default=None,
                    )
                    last_usage = max(
                        (login.end_time for login in logins if login.end_time is not None),
                        default=None,
                    )

                    resp_status = 'Enabled'  # Assuming responsibilities are initially enabled, adjust as needed
                    auth_status = 'Disabled'  # Assuming authorizations are initially disabled, adjust as needed

                    if responsibility.valid_to is not None and responsibility.valid_to.date() < collection_date:
                        resp_status = 'Disabled'

                    if resp_status == 'Enabled' and (
                        last_valid_to_authorization is None or last_valid_to_authorization.date() > collection_date
                    ):
                        auth_status = 'Enabled'

                    self_check = ''
                    if application.id in ebs_selfcheck_modules:
                        self_check = 'TRUE'
                    elif application.id == EbsApplication.HUMAN_RESOURCES:
                        self_check = 'Check HR entitlements'

                    counted = 'Yes'
                    if self_check == 'TRUE' or (user_status == 'Enabled' and auth_status == 'Disabled'):
                        counted = 'No'

                    sw_products = db.get_related(application, path_from_application_to_product)
                    licensing_mapping_reliability = ''
                    if not sw_products:
                        licensing_mapping_reliability = 'Unknown Mapping'
                    elif any('check' in sw_product.name for sw_product in sw_products):
                        licensing_mapping_reliability = 'Suggested Mapping'
                    else:
                        licensing_mapping_reliability = 'Standard Mapping'

                    lines.append(
                        [
                            ReportField('Module Id', application, 'id'),
                            ReportField('For self-check only', value=self_check),
                            ReportField('Module Name', application, 'name'),
                            ReportField('User Name', user, 'name'),
                            ReportField('User ID', user, 'id'),
                            ReportField('User Description', value=user_description),
                            ReportField('User Start Date', user, 'valid_from'),
                            ReportField('User End Date', user, 'valid_to'),
                            ReportField('User Status', value=user_status),
                            ReportField('Responsibility Name', responsibility, 'name'),
                            ReportField('Responsibility Valid From', responsibility, 'valid_from'),
                            ReportField('Responsibility Valid To', responsibility, 'valid_to'),
                            ReportField('Responsibility Status', value=resp_status),
                            ReportField(
                                'Authorization for Responsibility Valid From',
                                value=first_valid_from_authorization,
                            ),
                            ReportField(
                                'Authorization for Responsibility Valid To',
                                value=last_valid_to_authorization,
                            ),
                            ReportField('Authorization Status', value=auth_status),
                            ReportField('First Usage', value=first_usage),
                            ReportField('Last Usage', value=last_usage),
                            ReportField('Instance', evidence_set, 'name'),
                            ReportField('Counted', value=counted),
                            ReportField('Collection Date', value=collection_date),
                            ReportField(
                                'Licensed Product',
                                value=', '.join(
                                    sorted({sw_product.name.partition(' - ')[0] for sw_product in sw_products}),
                                ),
                            ),
                            ReportField(
                                'Metric',
                                value=', '.join(
                                    sorted({sw_product.name.partition(' - ')[2] for sw_product in sw_products}),
                                ),
                            ),
                            ReportField('Licensing Mapping Reliability', value=licensing_mapping_reliability),
                        ],
                    )

    header = [
        ReportField('Licensed Product'),
        ReportField('Metric'),
        ReportField('Licensing Mapping Reliability'),
        ReportField('Module Id'),
        ReportField('For self-check only'),
        ReportField('Module Name'),
        ReportField('User Name'),
        ReportField('User ID'),
        ReportField('User Description'),
        ReportField('User Status'),
        ReportField('User Start Date'),
        ReportField('User End Date'),
        ReportField('Responsibility Name'),
        ReportField('Responsibility Status'),
        ReportField('Responsibility Valid From'),
        ReportField('Responsibility Valid To'),
        ReportField('Authorization Status'),
        ReportField('Authorization for Responsibility Valid From'),
        ReportField('Authorization for Responsibility Valid To'),
        ReportField('First Usage'),
        ReportField('Last Usage'),
        ReportField('Instance'),
        ReportField('Counted'),
        ReportField('Collection Date'),
    ]

    return {'header': header, 'data': lines}


# %%
def generate_users_report():
    with ExcelReport('5_ebs_users_per_responsibility.xlsx') as report:
        report.add_styled_data_sheet(
            **get_users_per_responsibility(),
            name='Users per Responsibility',
        )


# %%
def run(*args):
    generate_users_report()
    return {'file~5_ebs_users_per_responsibility.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
