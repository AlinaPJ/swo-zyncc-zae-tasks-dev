# %% [markdown]
# # TDV report
#
# Generate a formatted Excel report in the output directory

# %%
from datetime import UTC, datetime
from itertools import chain

import regex as re

from zae_data_models import generic, microsoft, oracle_db

from taskrunner.graphdb import db
from taskrunner.task_utils import reporting
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.reporting import ReportField, ReportGroup
from taskrunner.util import report_result

from discovery.catalog import EVIDENCE_SETS_CATALOG
from raw_data_loading import utils
from raw_data_loading.oracle_lms.options.catalog import MAPPINGS
from shared import raw_paths
from shared.report_formulas import Formula
from transformations import base_transformers, base_validators

# %%
INPUT = ['validated_evidence_sets', 'deduplication_subset_metadata']
OUTPUT = ['file~2_tdv.xlsx']


# %%
def get_evidence_files_section_headers(evidence_sets):
    unique_sections = set()
    for results in evidence_sets.values():
        for file_results in results['evidence_files'].values():
            for section in file_results['sections']:
                unique_sections.add(section[0])
    return sorted(unique_sections) or ['No data']


# %%
def write_accuracy_validation_lines(evidence_set, related_errors, actions, lines, individual_lines=False):
    if individual_lines:
        for error in related_errors:
            lines.append(
                [
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('Evidence Set Type', evidence_set, 'type'),
                        ReportField('BU / Location', evidence_set, 'business_unit'),
                    ),
                    ReportField('Validation message', value=error),
                    ReportField('Action', value=actions),
                ],
            )
    else:
        if related_errors:
            lines.append(
                [
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('Evidence Set Type', evidence_set, 'type'),
                        ReportField('BU / Location', evidence_set, 'business_unit'),
                    ),
                    ReportField('Validation message', value=related_errors),
                    ReportField('Action', value=actions),
                ],
            )


# %%
def fetch_first_entry_set_else_none(data):
    try:
        return next(iter(data))
    except StopIteration:
        return None


# %%
def get_accuracy_validation_results(validated_evidence_sets):
    lines = []

    handle_oracle_lms_glas_validations(
        validated_evidence_sets['oracle_lms'],
        validated_evidence_sets['review_lite'],
        lines,
    )
    handle_review_lite_validations(validated_evidence_sets['review_lite'], lines)
    handle_cpu_queries_validations(validated_evidence_sets['cpu_queries'], lines)
    handle_rvtools_validations(validated_evidence_sets['rv_tools'], lines)
    handle_powercli_validations(validated_evidence_sets['power_cli'], lines)
    handle_middleware_validations(validated_evidence_sets['middleware'], lines)
    handle_fnms_validations(validated_evidence_sets['fnms_reports'], lines)
    handle_hp_ud_validations(validated_evidence_sets['hp_ud'], lines)
    handle_sccm_validations(validated_evidence_sets['sccm'], lines)
    handle_snow_validations(validated_evidence_sets['snow'], lines)
    handle_microsoft_validations(validated_evidence_sets['microsoft'], lines)
    handle_azure_exports_validations(validated_evidence_sets['azure_exports'], lines)

    header = [
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set'),
            ReportField('Evidence Set Type'),
            ReportField('BU / Location'),
        ),
        ReportField('Validation message'),
        ReportField('Action'),
    ]

    column_groups = []

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def handle_oracle_lms_glas_validations(oracle_lms_evidence_sets, review_lite_evidence_sets, lines):
    for oracle_lms_evidence_set, results in oracle_lms_evidence_sets.items():
        lms_errors = []
        lms_actions = []

        if results['found'] < results['total']:
            # check if ORCL_options.csv has not been miss-classified as Review Lite due to missing contents
            review_lite_match_found = False
            for review_lite_evidence_set in review_lite_evidence_sets:
                if (
                    oracle_lms_evidence_set.path == review_lite_evidence_set.path
                    and review_lite_evidence_set.name.lower().startswith('orcl')
                ):
                    review_lite_match_found = True
                    lms_errors.append('The ORCL_OPTIONS.csv file was empty.')
                    lms_actions.append(
                        'Please provide the data again ensuring data is populated in the ORCL_OPTIONS.csv file.',
                    )
            if not review_lite_match_found:
                lms_errors.append(
                    f'The following files are missing from the Oracle Database GLAS set: "{", ".join(results["not_found_types"])}"',
                )
                lms_actions.append('Please provide the data again with all 6 files in the set.')

        write_accuracy_validation_lines(oracle_lms_evidence_set, lms_errors, lms_actions, lines)


# %%
def handle_review_lite_validations(review_lite_evidence_sets, lines):
    for review_lite_evidence_set, results in review_lite_evidence_sets.items():
        review_lite_errors = []
        review_lite_actions = []

        if results['found'] < results['total'] and not review_lite_evidence_set.name.lower().startswith('orcl'):
            review_lite_errors.append(
                f'The following files are missing from the Review Lite Database Queries collection set: "{", ".join(results["not_found_types"])}".',
            )
            review_lite_actions.append('Please provide the data again with all 11 files in the set.')

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['script', 'date', 'user'],
            review_lite_evidence_set,
        )

        if not collection_data['script']:
            review_lite_errors.append(
                'No script version was found for the script ran on this database.',
            )
            review_lite_actions.append('Please re-run the DB Queries script on this database.')
        if not collection_data['user']:
            review_lite_errors.append(
                'No script user was found for the script ran on this database.',
            )
            review_lite_actions.append('Please re-run the DB Queries script on this database.')
        if collection_data['date']:
            parsed_date = base_validators.parse_datetime(collection_data['date'].pop())
            delta = (datetime.now(UTC) - parsed_date).days
            # TODO: re-evaluate time delta.
            if delta > 180:
                review_lite_errors.append(
                    'This DB Queries script output is older than 180 days.',
                )
                review_lite_actions.append('Please provide a recent set of DB Queries script output files.')
        else:
            review_lite_errors.append(
                'No script date was found for the script ran on this database.',
            )
            review_lite_actions.append('Please re-run the DB Queries script on this database.')

        write_accuracy_validation_lines(review_lite_evidence_set, review_lite_errors, review_lite_actions, lines)


# %%
def handle_cpu_queries_validations(cpu_queries_evidence_sets, lines):
    mandatory_sections = {
        'AIX': [
            'AIX: lparstat',
            'AIX: prtconf',
        ],
        'HP-UX': [
            'HP-UX: getconf',
            'HP-UX: ioscan',
        ],
        'SunOS': [
            'SunOS: pooladm',
            'SunOS: prtdiag output',
            'SunOS: psrinfo',
            'SunOS: zoneadm',
            'SunOS: zonename',
        ],
        'Linux': [
            'LINUX: cpuinfo',
            'LINUX: dmidecode',
        ],
        'Unix': [
            'Machine Name, Operating System Name and Release',
            'Script Command User',
            'Script End Time',
            'Script Name',
            'Script Version',
        ],
        'Windows': [
            '(WMI) Win32_OperatingSystem',
            'Win32_ComputerSystem',
            'Win32_Processor',
            'Windows script date',
            'Windows script version and name',
        ],
    }

    for cpu_queries_evidence_set, results in cpu_queries_evidence_sets.items():
        cpu_queries_errors = []
        cpu_queries_actions = []

        # Every CPU Queries EvidenceSet should consist of just 1 EvidenceFile.
        evidence_file_types = set()
        for evidence_file_results in results['evidence_files'].values():
            successful_sections = [
                header for header, status in evidence_file_results['sections'] if status == 'success'
            ]
            for cpu_queries_section in successful_sections:
                if cpu_queries_section.startswith('AIX'):
                    evidence_file_types.add('AIX')
                elif cpu_queries_section.startswith('HP-UX'):
                    evidence_file_types.add('HP-UX')
                elif cpu_queries_section.startswith('SunOS'):
                    evidence_file_types.add('SunOS')
                elif cpu_queries_section.startswith('LINUX'):
                    evidence_file_types.add('Linux')
                elif cpu_queries_section.startswith(('Windows', 'Win32', '(WMI)')):
                    evidence_file_types.add('Windows')

        # Errors positioned at Analyst
        if not evidence_file_types:
            evidence_file_type = None
            cpu_queries_errors.append(
                'It could not be established what OS type is used for this evidence file.',
            )
            cpu_queries_actions.append(
                'Action for analyst: Please check if the contents resemble any familiar type of script output and double check if ZAE is supposed to support it, if not escalate if needed.',
            )
        elif len(evidence_file_types) > 1:
            cpu_queries_errors.append(
                f'This evidence file was established to be "{", ".join(evidence_file_types)}" at the same time.',
            )
            cpu_queries_actions.append(
                'Action for analyst: Please investigate why the evidence file is associated with multiple OS types and escalate if needed.',
            )
            evidence_file_type = None
        else:
            evidence_file_type = evidence_file_types.pop()
            if evidence_file_type in ['AIX', 'HP-UX', 'SunOS', 'Linux']:
                missing_sections = {
                    section for section in mandatory_sections['Unix'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}".',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )
            if evidence_file_type == 'AIX':
                missing_sections = {
                    section for section in mandatory_sections['AIX'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}".',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )
            elif evidence_file_type == 'HP-UX':
                missing_sections = {
                    section for section in mandatory_sections['HP-UX'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}".',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )
            elif evidence_file_type == 'SunOS':
                missing_sections = {
                    section for section in mandatory_sections['SunOS'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}"',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )
            elif evidence_file_type == 'Linux':
                missing_sections = {
                    section for section in mandatory_sections['Linux'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}"',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )
            elif evidence_file_type == 'Windows':
                missing_sections = {
                    section for section in mandatory_sections['Windows'] if section not in successful_sections
                }
                if missing_sections:
                    cpu_queries_errors.append(
                        f'Not all mandatory sections are present in the output: "{", ".join(missing_sections)}"',
                    )
                    cpu_queries_actions.append(
                        'Action for analyst: Please investigate if mandatory sections were present in the raw data or if there is an issue with data ingestion, and escalate if needed.',
                    )

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['date', 'script_version', 'script_name', 'user'],
            cpu_queries_evidence_set,
        )

        if collection_data['date']:
            try:
                parsed_date = base_validators.parse_datetime(collection_data['date'].pop())
                delta = (datetime.now(UTC) - parsed_date).days
                # TODO: re-evaluate time delta.
                if delta > 180:
                    cpu_queries_errors.append(
                        'This CPU Queries script output is older than 180 days.',
                    )
                    cpu_queries_actions.append('Please provide a recent CPU Queries script output.')
            except ValueError as error:
                cpu_queries_errors.append(
                    f'Script run date could not be parsed from the output. {error}',
                )
                cpu_queries_actions.append('Please provide a new CPU Queries script output.')
        else:
            cpu_queries_errors.append(
                'Script run date was not available in the output.',
            )
            cpu_queries_actions.append('Please provide a new CPU Queries script output.')
        if not collection_data['script_name'] or not collection_data['script_version']:
            cpu_queries_errors.append(
                'No script name and/or version could be found.',
            )
            cpu_queries_actions.append('Please provide a new CPU Queries script output.')
        if collection_data['script_name']:
            script_name = collection_data['script_name'].pop()
            if not collection_data['user'] and script_name.endswith('.sh'):
                cpu_queries_errors.append(
                    'No script user was found whilst it was expected.',
                )
                cpu_queries_actions.append('Please provide a new CPU Queries script output.')
            elif (
                collection_data['user']
                and collection_data['user'].pop() != 'ROOT'
                and script_name.endswith('.sh')
                and evidence_file_type == 'Linux'
            ):
                cpu_queries_errors.append('The script was not run with ROOT user.')
                cpu_queries_actions.append('Please provide a new CPU Queries script output ran with ROOT user.')
        else:
            if not collection_data['user']:
                cpu_queries_errors.append('Unable to validate whether a script user is required.')
                cpu_queries_actions.append('Please provide a new CPU Queries script output.')

        write_accuracy_validation_lines(cpu_queries_evidence_set, cpu_queries_errors, cpu_queries_actions, lines)


# %%
def handle_rvtools_validations(rvtools_evidence_sets, lines):
    mandatory_tabs = {'vInfo', 'vHost'}
    mandatory_files = {'v_info', 'v_host'}

    for rvtools_evidence_set, results in rvtools_evidence_sets.items():
        rvtools_errors = []
        rvtools_actions = []

        # rv_tools presence means xlsx format was provided. If not in 'found_types', csv format was provided
        if 'rv_tools' in results['found_types']:
            for evidence_file_results in results['evidence_files'].values():
                found_tabs = {
                    tab
                    for tab in mandatory_tabs
                    for (section, status) in evidence_file_results['sections']
                    if tab == section and status == 'success'
                }
                difference_found_and_mandatory = mandatory_tabs - found_tabs
                if difference_found_and_mandatory:
                    rvtools_errors.append(
                        f'Mandatory tabs are missing: "{", ".join(difference_found_and_mandatory)}".',
                    )
                    rvtools_actions.append('Please provide new RVTools script output containing these tabs.')
        else:
            missing_files = [file for file in mandatory_files if file not in results['found_types']]
            if missing_files:
                rvtools_errors.append(
                    f'Mandatory files are missing: "{", ".join(missing_files)}".',
                )
                rvtools_actions.append('Please provide new RVTools script output containing these files.')

        write_accuracy_validation_lines(rvtools_evidence_set, rvtools_errors, rvtools_actions, lines)


# %%
def handle_powercli_validations(powercli_evidence_sets, lines):
    required_files = ['hw_inventory_information', 'vms_information_csv', 'vms_information_txt']

    for powercli_evidence_set, results in powercli_evidence_sets.items():
        powercli_errors = []
        powercli_actions = []

        missing_files = [file for file in required_files if file not in results['found_types']]

        if missing_files == ['vms_information_csv'] or missing_files == ['vms_information_txt']:
            continue
        elif missing_files:
            powercli_errors.append(
                f'Mandatory files are missing from the PowerCLI output: "{", ".join(missing_files)}".',
            )
            powercli_actions.append('Please re-run the PowerCLI script on this vCenter and provide its output.')

        for evidence_file, evidence_file_results in results['evidence_files'].items():
            if not evidence_file_results['valid']:
                powercli_errors.append(
                    f'Not all expected parts of evidence file "{evidence_file.name}" are found inside the script output.',
                )
                powercli_actions.append(
                    'Please re-run the PowerCLI script on this vCenter and provide the full set of data without alterations.',
                )

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['date'],
            powercli_evidence_set,
        )

        if collection_data['date']:
            parsed_date = base_validators.parse_datetime(collection_data['date'].pop())
            delta = (datetime.now(UTC) - parsed_date).days
            # TODO: re-evaluate time delta.
            if delta > 180:
                powercli_errors.append('This PowerCLI output is older than 180 days.')
                powercli_actions.append('Please provide a recent set of PowerCLI files.')
        else:
            powercli_errors.append('Script run date was not available in the output.')
            powercli_actions.append(
                'Please re-run the PowerCLI script on this vCenter and provide the full set of data.',
            )

        write_accuracy_validation_lines(powercli_evidence_set, powercli_errors, powercli_actions, lines)


# %%
def handle_middleware_validations(middleware_evidence_sets, lines):
    for middleware_evidence_set in middleware_evidence_sets:
        middleware_errors = []
        middleware_actions = []

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['search_start_date', 'script_version', 'script_name', 'script_command_user'],
            middleware_evidence_set,
        )

        if not collection_data['script_name']:
            middleware_errors.append('Script name was not available in the output.')
            middleware_actions.append('Please re-run the mwCollection script on this machine and provide the data.')
        else:
            if not collection_data['script_version']:
                middleware_errors.append('Script version was not available in the output.')
                middleware_actions.append('Please re-run the mwCollection script on this machine and provide the data.')
            if collection_data['script_name'].pop().endswith('.sh') and not collection_data['script_command_user']:
                middleware_errors.append('Script command user was not available in the output.')
                middleware_actions.append('Please re-run the mwCollection script on this machine and provide the data.')

        if collection_data['search_start_date']:
            parsed_date = base_validators.parse_datetime(collection_data['search_start_date'].pop())
            delta = (datetime.now(UTC) - parsed_date).days
            # TODO: re-evaluate time delta.
            if delta > 180:
                middleware_errors.append('This mwCollection script output is older than 180 days.')
                middleware_actions.append('Please provide a recent mwCollection script output.')
        else:
            middleware_errors.append('Script run date was not available in the output.')
            middleware_actions.append('Please provide a new mwCollection script output.')

        write_accuracy_validation_lines(middleware_evidence_set, middleware_errors, middleware_actions, lines)


# %%
def handle_fnms_validations(fnms_evidence_sets, lines):
    mandatory_files = [
        key for key, value in EVIDENCE_SETS_CATALOG['fnms_reports']['evidence_files'].items() if 'required' not in value
    ]

    for fnms_evidence_set, results in fnms_evidence_sets.items():
        fnms_errors = []
        fnms_actions = []

        missing_files = {file for file in mandatory_files if file not in results['found_types']}

        if missing_files:
            fnms_errors.append(
                f'Mandatory files are missing from the FNMS output: "{", ".join(missing_files)}".',
            )
            fnms_actions.append('Please provide a new set of FNMS output as per the data collection instructions.')

        write_accuracy_validation_lines(fnms_evidence_set, fnms_errors, fnms_actions, lines)


# %%
def handle_hp_ud_validations(hp_ud_evidence_sets, lines):
    mandatory_tabs = {
        'Installations',
        'Instances',
        'Physical',
        'Virtual',
    }

    for hp_ud_evidence_set, results in hp_ud_evidence_sets.items():
        hp_ud_errors = []
        hp_ud_actions = []

        for evidence_file_results in results['evidence_files'].values():
            found_tabs = {
                tab
                for tab in mandatory_tabs
                for (section, status) in evidence_file_results['sections']
                if tab == section and status == 'success'
            }
            difference_found_and_mandatory = mandatory_tabs - found_tabs
            if difference_found_and_mandatory:
                hp_ud_errors.append(
                    f'Mandatory tabs are missing: "{", ".join(difference_found_and_mandatory)}".',
                )
                hp_ud_actions.append('Please provide new HP-UD output containing these tabs.')

        write_accuracy_validation_lines(hp_ud_evidence_set, hp_ud_errors, hp_ud_actions, lines)


# %%
def handle_sccm_validations(sccm_evidence_sets, lines):
    mandatory_files = [
        key for key, value in EVIDENCE_SETS_CATALOG['sccm']['evidence_files'].items() if 'required' not in value
    ]

    for sccm_evidence_set, results in sccm_evidence_sets.items():
        sccm_errors = []
        sccm_actions = []

        missing_files = {file for file in mandatory_files if file not in results['found_types']}

        if missing_files:
            sccm_errors.append(
                f'Mandatory files are missing from the SCCM output: "{", ".join(missing_files)}".',
            )
            sccm_actions.append('Please provide a new set of SCCM output as per the data collection instructions.')

        write_accuracy_validation_lines(sccm_evidence_set, sccm_errors, sccm_actions, lines)


# %%
def handle_snow_validations(snow_evidence_sets, lines):
    mandatory_files = [
        key for key, value in EVIDENCE_SETS_CATALOG['snow']['evidence_files'].items() if 'required' not in value
    ]

    for snow_evidence_set, results in snow_evidence_sets.items():
        snow_errors = []
        snow_actions = []

        missing_files = {file for file in mandatory_files if file not in results['found_types']}

        if missing_files:
            snow_errors.append(
                f'Mandatory files are missing from the Snow output: "{", ".join(missing_files)}".',
            )
            snow_actions.append('Please provide a new set of Snow output as per the data collection instructions.')

        write_accuracy_validation_lines(snow_evidence_set, snow_errors, snow_actions, lines)


# %%
def handle_microsoft_validations(microsoft_evidence_sets, lines):
    path_to_found_in = raw_paths.EvidenceFile.to_microsoft_audit
    path_found_in_to = raw_paths.RawDataModel.to_evidence_file

    mandatory_files = [
        key for key, value in EVIDENCE_SETS_CATALOG['microsoft']['evidence_files'].items() if 'required' not in value
    ]

    upn_mapping = {
        microsoft.CoPilotActivityUserDetail: 'user_principal_name',
        microsoft.EntraIdUsersLastLogin: 'user_principal_name',
        microsoft.MailboxUsage: 'user_principal_name',
        microsoft.Mailboxes: ['email_address', 'email_addresses'],
        microsoft.MicrosoftAudit: 'user_id',
        microsoft.O365ActivationUserDetail: 'user_principal_name',
        microsoft.O365ActiveUser: 'user_principal_name',
        microsoft.OnedriveUsageAccount: 'owner_principal_name',
        microsoft.ProjectActivityUser: 'user_principal_name',
        microsoft.ProplusUsageUser: 'user_principal_name',
        microsoft.SharepointActivityUser: 'user_principal_name',
        microsoft.TeamsPhoneDirectRoutingCalls: 'upn',
        microsoft.TeamsPhonePstnCalls: 'upn',
        microsoft.User: 'user_principal_name',
        microsoft.VisioUsage: 'user_principal_name',
    }

    report_refresh_date_mapping = {
        microsoft.CoPilotActivityUserDetail: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activity_date',
                'last_activity_date_copilot_agent_utc',
                'last_activity_date_copilot_chat_web_utc',
                'last_activity_date_copilot_chat_work_utc',
                'last_activity_date_edge_utc',
                'last_activity_date_excel_copilot_utc',
                'last_activity_date_loop_copilot_utc',
                'last_activity_date_m365_copilot_app_utc',
                'last_activity_date_onenote_copilot_utc',
                'last_activity_date_outlook_copilot_utc',
                'last_activity_date_powerpoint_copilot_utc',
                'last_activity_date_teams_copilot_utc',
                'last_activity_date_word_copilot_utc',
            ],
        },
        microsoft.MailboxUsage: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'created_date',
                'deleted_date',
                'last_activity_date',
            ],
        },
        microsoft.O365ActivationUserDetail: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activated_date',
            ],
        },
        microsoft.O365ActiveUser: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'deleted_date',
                'exchange_last_activity_date',
                'exchange_license_assign_date',
                'onedrive_last_activity_date',
                'onedrive_license_assign_date',
                'sharepoint_last_activity_date',
                'sharepoint_license_assign_date',
                'skype_for_business_last_activity_date',
                'skype_for_business_license_assign_date',
                'teams_last_activity_date',
                'teams_license_assign_date',
                'yammer_last_activity_date',
                'yammer_license_assign_date',
            ],
        },
        microsoft.OnedriveUsageAccount: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activity_date',
            ],
        },
        microsoft.ProjectActivityUser: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activity_date',
            ],
        },
        microsoft.ProplusUsageUser: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activation_date',
                'last_activity_date',
            ],
        },
        microsoft.SharepointActivityUser: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'deleted_date',
                'last_activity_date',
            ],
        },
        microsoft.VisioUsage: {
            'report_refresh_date': 'report_refresh_date',
            'other_dates': [
                'last_activity_date',
            ],
        },
    }

    for microsoft_evidence_set, results in microsoft_evidence_sets.items():
        microsoft_errors = []
        microsoft_actions = []

        missing_files = [file for file in mandatory_files if file not in results['found_types']]

        for evidence_file in results['evidence_files']:
            if evidence_file.identified_type == 'audit_file':
                number_of_related_database_entries = len(
                    db.get_related(
                        evidence_file,
                        path_to_found_in,
                    ),
                )
                if number_of_related_database_entries % 10_000 == 0:
                    microsoft_errors.append(
                        f'File "{evidence_file.path}" has a multiple of 10.000 rows and may indicate a data collection issue with a limitation on items returned.',
                    )
                    microsoft_actions.append(
                        'Action for analyst: Please inform the MAS Consultant of this finding and align if the analysis should be continued or data collection should be performed again whilst ensuring there is no filtering on number of results.',
                    )

        if missing_files:
            microsoft_errors.append(
                f'Mandatory files are missing from the Microsoft output: "{", ".join(missing_files)}".',
            )
            microsoft_actions.append(
                'Please provide a new set of Microsoft output as per the data collection instructions.',
            )

        for key, value in upn_mapping.items():
            incorrect_user_names = []
            evidence_file_name = []
            report_refresh_date = set()
            encountered_dates = set()

            microsoft_objects = db.all_iter(key)
            for microsoft_object in microsoft_objects:
                if key in report_refresh_date_mapping:
                    if (
                        hasattr(microsoft_object, report_refresh_date_mapping[key]['report_refresh_date'])
                        and getattr(microsoft_object, report_refresh_date_mapping[key]['report_refresh_date'])
                        is not None
                    ):
                        report_refresh_date.add(
                            base_validators.parse_datetime(
                                getattr(microsoft_object, report_refresh_date_mapping[key]['report_refresh_date']),
                            ),
                        )
                    for other_date in report_refresh_date_mapping[key]['other_dates']:
                        if hasattr(microsoft_object, other_date) and getattr(microsoft_object, other_date) is not None:
                            encountered_dates.add(
                                base_validators.parse_datetime(
                                    getattr(microsoft_object, other_date),
                                ),
                            )

                if isinstance(value, list):
                    incorrect_user_names.extend(
                        getattr(microsoft_object, attribute_name, '')
                        for attribute_name in value
                        if getattr(microsoft_object, attribute_name) is not None
                        and '@' not in getattr(microsoft_object, attribute_name)
                    )
                else:
                    if getattr(microsoft_object, value) is not None and '@' not in getattr(microsoft_object, value, ''):
                        related_evidence_file = db.get_one_related(
                            microsoft_object,
                            path_found_in_to,
                        )
                        evidence_file_name.append(related_evidence_file)
                        incorrect_user_names.append(getattr(microsoft_object, value, ''))

            if incorrect_user_names:
                microsoft_errors.append(
                    f'Microsoft data contains user identifiers that do not appear to be valid UPNs in the following file(s) "{related_evidence_file.name}": "{", ".join(set(incorrect_user_names))}".',
                )
                microsoft_actions.append(
                    'Action for analyst: Please investigate if anonimization is applied to the data source(s) and dependent on the outcome escalate to ZAE engineering (ZAE issue) or MAS Consultant (anonimization of data) if needed.',
                )

            if report_refresh_date and encountered_dates and max(report_refresh_date) < max(encountered_dates):
                microsoft_errors.append(
                    f'The report refresh date for "{key.__name__}" is before some of the activity dates found in the data.',
                )
                microsoft_actions.append(
                    'Action for analyst: Align with the MAS Consultant about finding more recent activity dates compared to the report refresh date and determine next steps for the analysis.',
                )

            if report_refresh_date:
                delta = (datetime.now(UTC) - max(report_refresh_date)).days
                if delta > 90:
                    microsoft_errors.append(
                        f'The report refresh date for "{key.__name__}" is older than 90 days ago.',
                    )
                    microsoft_actions.append(
                        'Please provide a recent set of Microsoft outputs as per the data collection instructions.',
                    )

        write_accuracy_validation_lines(
            microsoft_evidence_set,
            microsoft_errors,
            microsoft_actions,
            lines,
            individual_lines=True,
        )


# %%
def handle_azure_exports_validations(azure_exports_evidence_sets, lines):
    mandatory_files = [
        key
        for key, value in EVIDENCE_SETS_CATALOG['azure_exports']['evidence_files'].items()
        if 'required' not in value
    ]

    for azure_exports_evidence_set, results in azure_exports_evidence_sets.items():
        azure_exports_errors = []
        azure_exports_actions = []

        missing_files = {file for file in mandatory_files if file not in results['found_types']}

        if missing_files:
            azure_exports_errors.append(
                f'Mandatory files are missing from the Azure Exports output: "{", ".join(missing_files)}".',
            )
            azure_exports_actions.append(
                'Please provide a new set of Azure Exports output as per the data collection instructions.',
            )

        if len(missing_files) == 0:
            for evidence_file_info, evidence_file_results in results['evidence_files'].items():
                invalid_files = {
                    file
                    for file in mandatory_files
                    for (_, status) in evidence_file_results['sections']
                    if file == evidence_file_info.identified_type and status == 'invalid_input_data'
                }
                if invalid_files:
                    azure_exports_errors.append(
                        f'Invalid input in file(s): "{", ".join(invalid_files)}".',
                    )
                    azure_exports_actions.append(
                        'Please confirm that these file(s) are indeed supposed to be invalid. If not, request a new set of data.',
                    )
        write_accuracy_validation_lines(azure_exports_evidence_set, azure_exports_errors, azure_exports_actions, lines)


# %%
def get_softwareone_script_evidence_files_data(evidence_sets):
    lines = []

    for evidence_set, results in evidence_sets.items():
        machine_name = (
            re.search(r'(?P<machine_name>.*)-java-installations_.*\.csv', evidence_set.name)
            .group('machine_name')
            .lower()
        )

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['script_version', 'collection_date', 'collection_time', 'machine_os_type', 'machine_os_specs'],
            evidence_set,
        )

        collection_dates = ', '.join(sorted(collection_data['collection_date']))
        collection_times = ', '.join(sorted(collection_data['collection_time']))
        collection_os_types = ', '.join(sorted(collection_data['machine_os_type']))
        script_versions = ', '.join(sorted(collection_data['script_version']))
        collection_os_specs = ', '.join(sorted(collection_data['machine_os_specs']))

        lines.extend(
            [
                ReportField('Machine Name', value=machine_name),
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Validated Script Version', value=script_versions),
                    ReportField('Collection Date', value=collection_dates),
                    ReportField('Collection Time', value=collection_times),
                    ReportField('Collection OS Type', value=collection_os_types),
                    ReportField('Collection OS Specs', value=collection_os_specs),
                    ReportField(
                        'Valid',
                        value='Valid' if results['valid'] else 'Not valid',
                    ),
                    ReportField('Evidence File', value=evidence_file.name),
                ),
            ]
            for evidence_file in results['evidence_files']
        )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Validated Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Date', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Time', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection OS Type', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection OS Specs', formula=Formula.COUNT_UNIQUE),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
            ReportField('Evidence File', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_cpu_queries_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        machine_domain_name = utils.extract_and_split_machine_and_domain_name(evidence_set)

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['script_version', 'script_name', 'date', 'user'],
            evidence_set,
        )
        collection_dates = ', '.join(sorted(collection_data['date']))
        collection_users = ', '.join(sorted(collection_data['user']))
        script_versions = ', '.join(sorted(collection_data['script_version']))
        script_names = ', '.join(sorted(collection_data['script_name']))

        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']

            lines.append(
                [
                    ReportField('Machine Name', value=machine_domain_name[0]),
                    ReportField('Domain', value=machine_domain_name[1]),
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                        ReportField('Expected Script Name', evidence_set, 'collection_name'),
                        ReportField('Expected Script Version', evidence_set, 'collection_version'),
                        ReportField('Validated Script Name', value=script_names),
                        ReportField('Validated Script Version', value=script_versions),
                        ReportField('Collection Date', value=collection_dates),
                        ReportField('User', value=collection_users),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Evidence File ID', value=evidence_file.name),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
            ReportField('Expected Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Expected Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Validated Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Validated Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Date', formula=Formula.COUNT_UNIQUE),
            ReportField('User', formula=Formula.COUNT_UNIQUE),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Evidence File ID', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_power_cli_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        machine_domain_name = utils.extract_and_split_machine_and_domain_name(evidence_set)

        collection_dates = ', '.join(
            sorted(utils.find_fact_found_in_evidence_set(generic.ProcessedMetadata, 'date', evidence_set)),
        )

        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']

            lines.append(
                [
                    ReportField('Machine Name', value=machine_domain_name[0]),
                    ReportField('Domain', value=machine_domain_name[1]),
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                        ReportField('Expected Script Name', evidence_set, 'collection_name'),
                        ReportField('Expected Script Version', evidence_set, 'collection_version'),
                        ReportField('Collection Date', value=collection_dates),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Evidence File ID', value=evidence_file.name),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT),
            ReportField('Expected Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Expected Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Date', formula=Formula.COUNT_UNIQUE),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Evidence File ID', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_review_lite_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        host = base_transformers.process_host_name(evidence_set.name.rpartition('_')[0], None)

        machine_domain_name = (host.get('ip_address', host.get('name')), host.get('domain_name', '').partition('_')[0])

        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['script', 'date', 'user'],
            evidence_set,
        )
        collection_scripts = ', '.join(sorted(collection_data['script']))
        collection_dates = ', '.join(sorted(collection_data['date']))
        collection_users = ', '.join(sorted(collection_data['user']))

        instance_name, _, contained_database_name = evidence_set.name.partition('_')[2].partition('~')

        # If there is a contained database, write contained database name to the instance column, and instance name to the container column
        if contained_database_name:
            machine_instance_name = (
                f'{machine_domain_name[0]} - {instance_name.upper()} - {contained_database_name.upper()}'
            )
            instance, container = contained_database_name, instance_name
        else:
            machine_instance_name = f'{machine_domain_name[0]} - {instance_name.upper()}'
            instance, container = instance_name, ''

        gv_instances = db.filter_iter(
            oracle_db.GvInstance,
            _evidence_set_id=evidence_set._id,
            status__ne=None,
        )

        db_instance_statuses = ', '.join(
            sorted(
                {
                    gv_instance.status
                    for gv_instance in gv_instances
                    if gv_instance.instance_name.lower() == instance_name.lower()
                },
            ),
        )

        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']

            lines.append(
                [
                    ReportField('Machine Name', value=machine_domain_name[0]),
                    ReportField('Domain', value=machine_domain_name[1]),
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Instance Details',
                        ReportField('Instance', value=instance.upper()),
                        ReportField('Container', value=container.upper()),
                        ReportField('Machine - Instance', value=machine_instance_name),
                        ReportField('Status', value=db_instance_statuses),
                    ),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('SET Valid', value='Valid' if results['valid'] else 'Not valid'),
                        ReportField('Expected Script Name', evidence_set, 'collection_name'),
                        ReportField('Expected Script Version', evidence_set, 'collection_version'),
                        ReportField('Validated Script', value=collection_scripts),
                        ReportField('Collection Date', value=collection_dates),
                        ReportField('User', value=collection_users),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Evidence File ID', evidence_file, 'name'),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Instance Details',
            ReportField('Instance', formula=Formula.COUNT_UNIQUE),
            ReportField('Container', formula=Formula.COUNT_UNIQUE),
            ReportField('Machine - Instance', formula=Formula.COUNT_UNIQUE),
            ReportField('Status', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set', formula=Formula.COUNT),
            ReportField('SET Valid', formula=Formula.COUNT),
            ReportField('Expected Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Expected Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Validated Script', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Date', formula=Formula.COUNT_UNIQUE),
            ReportField('User', formula=Formula.COUNT_UNIQUE),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Evidence File ID', formula=Formula.COUNT),
        ),
        ReportField('Valid', formula=Formula.COUNT),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (('Instance Details', 'Machine - Instance'), ('Instance Details', 'Machine - Instance')),
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_middleware_evidence_files_data(evidence_sets):
    lines = []

    for evidence_set, results in evidence_sets.items():
        valid, message, collection_data = utils.validity_direct_mw_evidences(evidence_set)

        related_info_txt = db.get_related_iter(
            evidence_set,
            raw_paths.EvidenceSet.to_evidence_files,
            identified_type='info',
        )
        if related_info_txt:
            host = base_transformers.process_host_name(related_info_txt[0].name.removesuffix('-info.txt'), None)
            machine_domain_name = (
                host.get('ip_address', host.get('name')),
                host.get('domain_name', '').partition('_')[0],
            )
        else:
            machine_domain_name = utils.extract_and_split_machine_and_domain_name(evidence_set)

        running_processes_length = utils.running_processes_length_processor(evidence_set)

        line_count = str(
            next(
                (
                    evidence_file.line_count
                    for evidence_file in results['evidence_files']
                    if evidence_file.identified_type == 'mwcollection'
                ),
                '',
            ),
        )

        lines.append(
            [
                ReportField('Machine Name', value=machine_domain_name[0]),
                ReportField('Domain', value=machine_domain_name[1]),
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set', evidence_set, 'name'),
                    ReportField('Valid', value='Valid' if valid else 'Not Valid'),
                    ReportField('Expected Script Name', evidence_set, 'collection_name'),
                    ReportField('Expected Script Version', evidence_set, 'collection_version'),
                    ReportField('Validated Script Name', value=', '.join(sorted(collection_data['script_name']))),
                    ReportField('Validated Script Version', value=', '.join(sorted(collection_data['script_version']))),
                    ReportField('Collection Start', value=', '.join(sorted(collection_data['search_start_date']))),
                    ReportField('Collection End', value=', '.join(sorted(collection_data['search_finish_date']))),
                    ReportField('User', value=', '.join(sorted(collection_data['script_command_user']))),
                    ReportField('Script arguments', value=', '.join(sorted(collection_data['script_command_options']))),
                    ReportField('NFS Drive', value=', '.join(sorted(collection_data['nfs_available']))),
                    ReportField('NFS included', value=', '.join(sorted(collection_data['search_nfs']))),
                    ReportField('Number of running processes', value=running_processes_length),
                    ReportField('Files', value=', '.join(sorted(collection_data['sorted_files_count']))),
                    ReportField('Line count', value=line_count),
                ),
                ReportGroup(
                    'Major XML Files',
                    *utils.get_xml_file_counts(evidence_set, results, 'registry.xml', 'registry'),
                    *utils.get_xml_file_counts(evidence_set, results, 'domain-registry.xml', 'domain_registry'),
                    *utils.get_xml_file_counts(evidence_set, results, 'config.xml', 'config'),
                    *utils.get_xml_file_counts(evidence_set, results, 'opmn.xml', 'opmn'),
                    *utils.get_xml_file_counts(evidence_set, results, 'comps.xml', 'comps'),
                ),
                ReportField('Internal Comments', value=message),
            ],
        )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT),
            ReportField('Expected Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Expected Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Validated Script Name', formula=Formula.COUNT_UNIQUE),
            ReportField('Validated Script Version', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection Start', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection End', formula=Formula.COUNT_UNIQUE),
            ReportField('User', formula=Formula.COUNT_UNIQUE),
            ReportField('Script arguments'),
            ReportField('NFS Drive'),
            ReportField('NFS included'),
            ReportField('Number of running processes'),
            ReportField('Files'),
            ReportField('Line count'),
        ),
        ReportGroup(
            'Major XML Files',
            *[
                ReportGroup(
                    evidence_file_type.replace('_', '-'),
                    ReportField('Expected'),
                    ReportField('Found'),
                    ReportField('Validated'),
                )
                for evidence_file_type in ['registry', 'domain_registry', 'config', 'opmn', 'comps']
            ],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_microsoft_evidence_files_data(evidence_sets):
    lines = []
    expected_files = [key for key in EVIDENCE_SETS_CATALOG['microsoft']['evidence_files']]

    for evidence_set, results in evidence_sets.items():
        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                    ReportField(
                        'No. Valid Audit Files',
                        value=len(
                            [
                                evidence_file
                                for evidence_file, file_results in results['evidence_files'].items()
                                if evidence_file.identified_type == 'audit_file' and file_results['valid']
                            ],
                        ),
                    ),
                    ReportField(
                        'No. Invalid Audit Files',
                        value=len(
                            [
                                evidence_file
                                for evidence_file, file_results in results['evidence_files'].items()
                                if evidence_file.identified_type == 'audit_file' and not file_results['valid']
                            ],
                        ),
                    ),
                    ReportField(
                        'No. Valid teams_directrouting_calls Files',
                        value=len(
                            [
                                evidence_file
                                for evidence_file, file_results in results['evidence_files'].items()
                                if evidence_file.identified_type == 'teams_directrouting_calls'
                                and file_results['valid']
                            ],
                        ),
                    ),
                    ReportField(
                        'No. Invalid teams_directrouting_calls Files',
                        value=len(
                            [
                                evidence_file
                                for evidence_file, file_results in results['evidence_files'].items()
                                if evidence_file.identified_type == 'teams_directrouting_calls'
                                and not file_results['valid']
                            ],
                        ),
                    ),
                ),
                ReportGroup(
                    'Found Files',
                    *[
                        ReportField(
                            evidence_file.identified_type,
                            value='Valid' if file_results['valid'] else 'Found, not valid',
                        )
                        for evidence_file, file_results in results['evidence_files'].items()
                        if evidence_file.identified_type not in ['audit_file', 'teams_directrouting_calls']
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportField('Tenant ID', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
            ReportField('No. Valid Audit Files', formula=Formula.COUNT),
            ReportField('No. Invalid Audit Files', formula=Formula.COUNT),
            ReportField('No. Valid teams_directrouting_calls Files', formula=Formula.COUNT),
            ReportField('No. Invalid teams_directrouting_calls Files', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Found Files',
            *[ReportField(name, formula=Formula.COUNT) for name in expected_files],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.SUM),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_rvtools_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)
    path_to_evidence_set = raw_paths.EvidenceFile.to_evidence_set
    lines = []

    for results in evidence_sets.values():
        evidence_file_prefix = None
        valid_sections = set()

        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']
            evidence_set = db.get_one_related(
                evidence_file,
                path_to_evidence_set,
            )

            if evidence_file.identified_type == 'rv_tools':
                lines.append(
                    [
                        ReportField('BU / Location', evidence_set, 'business_unit'),
                        ReportGroup(
                            'Received Data',
                            ReportField('Evidence File ID', value=evidence_file.name),
                            ReportField('Valid', value='Valid' if file_results['valid'] else 'Not valid'),
                        ),
                        ReportGroup(
                            'Found Sections',
                            *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                        ),
                    ],
                )
            else:
                evidence_file_prefix = evidence_file.prefix
                valid_sections.update(name for name, status in file_results['sections'] if status == 'success')

        if evidence_file_prefix:
            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence File ID', value=evidence_file_prefix),
                        ReportField(
                            'Valid',
                            value='Valid' if valid_sections.issuperset(('vInfo', 'vHost')) else 'Not valid',
                        ),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in valid_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence File ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_sccm_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []
    for evidence_set, results in evidence_sets.items():
        successful_sections = [
            section_header
            for evidence_file, file_results in results['evidence_files'].items()
            for section_header, status in file_results['sections']
            if status == 'success'
        ]
        non_successful_sections = [section for section in results['not_found_types']]
        evidence_files_sections_headers.extend(non_successful_sections)

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Sections',
                    *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    *[ReportField(section_header, value='') for section_header in non_successful_sections],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_hp_ud_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        for file_results in results['evidence_files'].values():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']

            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set ID', value=evidence_set.name),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_snow_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []
    for evidence_set, results in evidence_sets.items():
        successful_sections = list(
            dict.fromkeys(
                header
                for evidence_file, file_results in results['evidence_files'].items()
                for header, status in file_results['sections']
                if status == 'success'
            ),
        )

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Sections',
                    *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_fnms_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)
    path_to_evidence_set = raw_paths.EvidenceFile.to_evidence_set

    lines = []
    for results in evidence_sets.values():
        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [section[0] for section in file_results['sections'] if section[1] == 'success']
            evidence_set = db.get_one_related(
                evidence_file,
                path_to_evidence_set,
            )

            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence File ID', value=evidence_file.name),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence File ID', formula=Formula.COUNT),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_hyperion_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        collection_data = utils.find_facts_found_in_evidence_set(
            generic.ProcessedMetadata,
            ['collection_date', 'environment', 'type_report'],
            evidence_set,
        )
        collection_date = ', '.join(sorted(collection_data['collection_date']))
        collection_environment = ', '.join(sorted(collection_data['environment']))
        type_report = ','.join(sorted(collection_data['type_report']))

        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [section[0] for section in file_results['sections'] if section[1] == 'success']

            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence File ID', value=evidence_file.name),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                        ReportField('Report type', value=type_report),
                        ReportField('Collection date', value=collection_date),
                        ReportField('Environment', value=collection_environment),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence File ID', formula=Formula.COUNT),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
            ReportField('Report type', formula=Formula.COUNT_UNIQUE),
            ReportField('Collection date', formula=Formula.COUNT_UNIQUE),
            ReportField('Environment', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_hyperion_hss_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        for evidence_file, file_results in results['evidence_files'].items():
            successful_sections = [section[0] for section in file_results['sections'] if section[1] == 'success']

            short_path_name = re.split(r'.+_\d{8}/', evidence_file.path, 1)[-1]

            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence File ID', value=evidence_file.name),
                        ReportField('File Coverage (%)', value=file_results['coverage']['%']),
                        ReportField('Valid', value='Valid' if evidence_file.valid else 'Not valid'),
                        ReportField('Path Name', value=short_path_name),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence File ID', formula=Formula.COUNT),
            ReportField('File Coverage (%)', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
            ReportField('Path Name', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_ebs_evidence_files_data(evidence_sets):
    lines = []
    expected_files = [key for key in EVIDENCE_SETS_CATALOG['ebs']['evidence_files']]

    for evidence_set, results in evidence_sets.items():
        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Files',
                    *[
                        ReportField(
                            evidence_file.identified_type,
                            value='Valid' if file_results['valid'] else 'Found, not valid',
                        )
                        for evidence_file, file_results in results['evidence_files'].items()
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportGroup(
            'Found Files',
            *[ReportField(name, formula=Formula.COUNT) for name in expected_files],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.SUM),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def tuple_strings(value: tuple[str | None, ...]) -> tuple[str, ...]:
    """Return tuple of strings, any None values are replaced by empty strings."""
    return tuple(element if isinstance(element, str) else '' for element in value)


# %%
def get_oracle_lms_options_file_data(evidence_sets):
    """Generate TDV report for Oracle LMS Options.

    This is done by first generating a reverse mapping to use as a reference.
    The database is queried for instances of models that appear in the reverse mapping.
    If the model appears in the database, then the corresponding entry is removed from the (simplified) reverse mapping.
    The report then utilizes the remaining mappings to determine which mappings are missing and which are present.
    This is done per evidence set.

    """
    lines = []
    reverse_lookup_table = {}
    path_to_dba_feature_usage_statistics = raw_paths.OracleDbDbaFeatureUsageStatistics.to_found_from

    for evidence_set, results in evidence_sets.items():
        for evidence_file in results['evidence_files']:
            if evidence_file.identified_type == 'options':
                dba_feature_usage_statistics = db.get_related(
                    evidence_file,
                    path_to_dba_feature_usage_statistics,
                )
                count = 0
                correctly_grouped = True
                for dba_feature_usage_statistic in dba_feature_usage_statistics:
                    if count == 0:
                        count += 1
                    if not all(
                        [
                            dba_feature_usage_statistic.name,
                            dba_feature_usage_statistic.version,
                            dba_feature_usage_statistic.dbid,
                            dba_feature_usage_statistic.feature_info,
                            dba_feature_usage_statistic.sample_interval,
                            dba_feature_usage_statistic.last_sample_date,
                        ],
                    ):
                        correctly_grouped = False
                        break
                if not correctly_grouped:
                    lines.append(
                        [
                            ReportField('BU / Location', evidence_set, 'business_unit'),
                            ReportGroup(
                                'Received Data',
                                ReportField('Evidence Set ID', value=evidence_set.name),
                                ReportField('Valid', value='Not valid'),
                            ),
                            ReportGroup(
                                'Data Collection',
                                ReportField('Missing', value='TRUE'),
                                ReportField('Action', value='Please provide a new set of Oracle GLAS data.'),
                            ),
                            ReportField(
                                'Internal Comments',
                                value='Not all DbaFeatureUsageStatistics rows could be correctly combined. Data is invalid.',
                            ),
                        ],
                    )
    # Generate reversed mapping lookup table of the form {model: mapping_keys}
    for mapping_type, mapping_lookup in MAPPINGS.items():
        # Single mappings take the form mapping: (model, model fields)
        if mapping_type == 'single_mappings':
            simplified_mapping_lookup = {
                mapping_keys: model_class for mapping_keys, (model_class, _) in mapping_lookup.items()
            }
            reverse_lookup_table.update(
                {
                    model_class: [
                        mapping_keys
                        for mapping_keys in simplified_mapping_lookup
                        if simplified_mapping_lookup[mapping_keys] == model_class
                    ]
                    for model_class in simplified_mapping_lookup.values()
                },
            )
        # Multiple mappings take the form mapping: [(model, fields), (model2, fields2)]
        # Related mappings take a similar form
        elif mapping_type in ['multiple_mappings', 'related_mappings']:
            for mapping_keys, submapping_list in mapping_lookup.items():
                mapping_signature = tuple(model_class for model_class, *_ in submapping_list)
                reverse_lookup_table[mapping_signature] = mapping_keys
        # Sub mappings take the form mapping: {feature: (model, fields)} over multiple features
        elif mapping_type == 'sub_mappings':
            for mapping_keys, submapping_dict in mapping_lookup.items():
                mapping_signature = tuple(model_class for model_class, _ in submapping_dict.values())
                reverse_lookup_table.update({(*mapping_signature, 'only_one'): mapping_keys})
        # Feature usage statistics take the form of a dict, where the mapping field is {mapping: fields}.
        # All utilize the same model.
        elif mapping_type == 'feature_usage_statistics_mappings':
            reverse_lookup_table.update(
                {
                    (mapping_lookup['model_class'], 'any'): [
                        mapping_keys for mapping_keys in mapping_lookup['mappings']
                    ],
                },
            )
    # The resulting reverse lookup table contains multiple different model mappings
    # depending on how they should be handled.
    # Generate a simplified table, where each mapping per model is separate.
    reverse_lookup_list = chain.from_iterable(
        [mapping_keys for mapping_keys in reverse_lookup_table.values() if isinstance(mapping_keys, list)],
    )
    reverse_lookup_tuple = [
        mapping_keys for mapping_keys in reverse_lookup_table.values() if isinstance(mapping_keys, tuple)
    ]
    simplified_reverse_lookup = [
        *reverse_lookup_list,
        *reverse_lookup_tuple,
    ]

    for evidence_set, results in evidence_sets.items():
        mappings_not_seen_per_evidence_file = {}

        # Get all models per evidence file
        path_to_found_models = raw_paths.EvidenceFileFoundModels.to_found_models
        models_by_evidence_file = {
            # TODO: consider rewriting to filter over relations, get model from _from
            evidence_file: {
                model.__class__
                for model in db.get_related_iter(
                    evidence_file,
                    path_to_found_models,
                )
            }
            for evidence_file in results['evidence_files']
            if evidence_file.identified_type == 'options' and evidence_file.identified_evidence_set_type == 'oracle_lms'
        }

        # Check which models have been seen at least once for each file in the evidence set
        for evidence_file, models_in_file in models_by_evidence_file.items():
            models_not_seen = set(reverse_lookup_table.keys()).symmetric_difference(models_in_file)
            # Check all models that are stored as tuples
            # i.e. check cases where multiple models are needed per mapping
            model_tuples = [
                model_tuple
                for model_tuple in models_not_seen
                if isinstance(model_tuple, tuple) and 'only_one' not in model_tuple
            ]
            # Check cases for multiple model tuples corresponding to a single mapping
            for model_tuple in model_tuples:
                if models_in_file.issuperset(model_tuple):
                    models_not_seen.discard(model_tuple)
            # Check cases for sub_mappings, where only one mapping needs to be seen
            [
                models_in_file.discard(model)
                for model in model_tuple
                if model in models_in_file
                for model_tuple in models_not_seen
                if isinstance(model_tuple, tuple) and 'only_one' in model_tuple
            ]
            # Generate a list of unseen mappings to report on based on which models were seen
            mappings_not_seen = [
                reverse_lookup_table[model][0]
                if isinstance(reverse_lookup_table[model], list)
                else reverse_lookup_table[model]
                for model in models_not_seen
                if model in reverse_lookup_table
            ]
            # Check cases for feature usage statistics, where any mapping can apply for one model
            mappings_not_seen = [
                mapping
                for mapping in mappings_not_seen
                for models, mappings in reverse_lookup_table.items()
                if mapping not in mappings
                and isinstance(models, tuple)
                and 'any' in models
                and models[0] in models_not_seen
            ]
            mappings_not_seen_per_evidence_file.update({evidence_file: mappings_not_seen})

        # Obtain corresponding mappings of models
        simplified_mappings_not_seen_per_evidence_file = [
            mapping for mapping in chain.from_iterable(mappings_not_seen_per_evidence_file.values())
        ]
        # Generate summary of which models were actually seen.
        models_seen_summary = chain.from_iterable(
            [
                set(simplified_reverse_lookup).difference(simplified_mappings_not_seen_per_evidence_file),
            ],
        )

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Mappings',
                    *[
                        ReportField(str(section_header), value=section_header is not None)
                        for section_header in set(models_seen_summary)
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportGroup(
            'Found Mappings',
            *[
                ReportField(str(section_header), formula=Formula.COUNT)
                for section_header in sorted(set(simplified_reverse_lookup), key=tuple_strings)
            ],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.SUM),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_peoplesoft_evidence_files_data(evidence_sets):
    lines = []
    expected_files = [key for key in EVIDENCE_SETS_CATALOG['peoplesoft']['evidence_files']]

    for evidence_set, results in evidence_sets.items():
        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Files',
                    *[
                        ReportField(
                            evidence_file.identified_type,
                            value='Valid' if file_results['valid'] else 'Found, not valid',
                        )
                        for evidence_file, file_results in results['evidence_files'].items()
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportGroup(
            'Found Files',
            *[ReportField(name, formula=Formula.COUNT) for name in expected_files],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.SUM),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_sap_evidence_files_data(evidence_sets):
    lines = []
    expected_files = [key for key in EVIDENCE_SETS_CATALOG['sap']['evidence_files']]

    for evidence_set, results in evidence_sets.items():
        # TODO: Improve logic, should probably include check if all found files are valid
        if any(
            evidence_file.identified_type in ('usmm_measurement_xml', 'usmm_measurement_txt') and file_results['valid']
            for evidence_file, file_results in results['evidence_files'].items()
        ) and any(
            evidence_file.identified_type in ('usmm_user_classification_tsv', 'usmm_user_classification_xlsx')
            and file_results['valid']
            for evidence_file, file_results in results['evidence_files'].items()
        ):
            evidence_set_valid = 'Valid'
        else:
            evidence_set_valid = 'Not Valid'

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value=evidence_set_valid),
                ),
                ReportGroup(
                    'Found Files',
                    *[
                        ReportField(
                            evidence_file.identified_type,
                            value='Valid' if file_results['valid'] else 'Found, not valid',
                        )
                        for evidence_file, file_results in results['evidence_files'].items()
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportGroup(
            'Found Files',
            *[ReportField(name, formula=Formula.COUNT) for name in expected_files],
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_oracle_linux_kvm_output_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []

    for evidence_set, results in evidence_sets.items():
        for file_results in results['evidence_files'].values():
            successful_sections = [header for header, status in file_results['sections'] if status == 'success']

            lines.append(
                [
                    ReportField('BU / Location', evidence_set, 'business_unit'),
                    ReportGroup(
                        'Received Data',
                        ReportField('Evidence Set', evidence_set, 'name'),
                        ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                    ),
                    ReportGroup(
                        'Found Sections',
                        *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                    ),
                ],
            )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_sap_system_data_evidence_files_data(evidence_sets):
    lines = []

    for evidence_set, results in evidence_sets.items():
        if len(results['evidence_files'].items()) > 1 or any(
            not file_results['valid'] for file_results in results['evidence_files'].values()
        ):
            evidence_set_valid = 'Not Valid'
        else:
            evidence_set_valid = 'Valid'

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value=evidence_set_valid),
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_lansweeper_evidence_files_data(evidence_sets):
    normalized_tab_names = {
        'AD Users': 'AD Users',
        'AD_Users': 'AD Users',
        'All_AzureVMs': 'All Azure VMs',
        'All_AzureMachines': 'All Azure VMs',
        'All Devices': 'All Devices',
        'All_Devices': 'All Devices',
        'All_devices': 'All Devices',
        'All_Devices_SpecialEdition': 'All Devices',
        'All Physical Servers': 'All Physical Servers',
        'All_PhysicalServers': 'All Physical Servers',
        'All_Physicalmachines': 'All Physical Servers',
        'All Software': 'All Software',
        'All_Software': 'All Software',
        'All-softwares': 'All Software',
        'All SQL Servers': 'All SQL Servers',
        'All_SQLservers': 'All SQL Servers',
        'All_SQLServers': 'All SQL Servers',
        'SQL_Servers': 'All SQL Servers',
        'All Virtual Machine': 'All Virtual Machines',
        'All_VirtualMachines': 'All Virtual Machines',
        'All_Virtualmachines': 'All Virtual Machines',
        'DC Overview': 'Cluster Overview',
        'DC_Overview': 'Cluster Overview',
        'Cluster_Overview': 'Cluster Overview',
        'LoggedOnUsersPerDevice': 'Logged On Users Per Device',
        'LoggedOnUsersperDevice': 'Logged On Users Per Device',
    }

    unique_evidence_files_sections_headers = sorted(set(normalized_tab_names.values()))
    lines = []

    for evidence_set, results in evidence_sets.items():
        all_sections = set()
        all_successful_sections = set()

        for file_results in results['evidence_files'].values():
            successful_sections = [
                normalized_tab_names.get(header, header)
                for header, status in file_results['sections']
                if status == 'success'
            ]
            all_sections.update(normalized_tab_names.get(header, header) for header, _ in file_results['sections'])
            all_successful_sections.update(successful_sections)

        lines.append(
            [
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Sections',
                    *[
                        ReportField(section_header, value='TRUE' if section_header in all_successful_sections else '')
                        for section_header in unique_evidence_files_sections_headers
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[
                ReportField(section_header, formula=Formula.COUNT)
                for section_header in unique_evidence_files_sections_headers
            ],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', unique_evidence_files_sections_headers[0]),
            ('Found Sections', unique_evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_generic_evidence_files_data(evidence_sets):
    lines = []
    evidence_file_types = [key for key in EVIDENCE_SETS_CATALOG['generic']['evidence_files']]

    for evidence_set, results in evidence_sets.items():
        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('File count', value=len(results['evidence_files'])),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Files',
                    *[
                        ReportField(
                            evidence_file.identified_type,
                            value='Valid' if file_results['valid'] else 'Found, not valid',
                        )
                        for evidence_file, file_results in results['evidence_files'].items()
                    ],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('File count', formula=Formula.SUM),
            ReportField('Valid', formula=Formula.COUNT_VALID),
        ),
        ReportGroup(
            'Found Files',
            *[ReportField(name, formula=Formula.COUNT) for name in evidence_file_types],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.SUM),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def get_azure_exports_evidence_files_data(evidence_sets):
    evidence_files_sections_headers = get_evidence_files_section_headers(evidence_sets)

    lines = []
    for evidence_set, results in evidence_sets.items():
        successful_sections = [
            header
            for file_results in results['evidence_files'].values()
            for header, status in file_results['sections']
            if status == 'success'
        ]

        lines.append(
            [
                ReportField('BU / Location', evidence_set, 'business_unit'),
                ReportGroup(
                    'Received Data',
                    ReportField('Evidence Set ID', value=evidence_set.name),
                    ReportField('Valid', value='Valid' if results['valid'] else 'Not valid'),
                ),
                ReportGroup(
                    'Found Sections',
                    *[ReportField(section_header, value='TRUE') for section_header in successful_sections],
                ),
            ],
        )

    header = [
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Received Data',
            ReportField('Evidence Set ID', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT_UNIQUE),
        ),
        ReportGroup(
            'Found Sections',
            *[ReportField(section_header, formula=Formula.COUNT) for section_header in evidence_files_sections_headers],
        ),
        ReportGroup(
            'Data Collection',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Action'),
        ),
        ReportField('Internal Comments'),
    ]

    column_groups = [
        (
            ('Found Sections', evidence_files_sections_headers[0]),
            ('Found Sections', evidence_files_sections_headers[-1]),
        ),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def generate_report(validated_evidence_sets):
    with reporting.ExcelReport('2_tdv.xlsx') as report:
        report.add_styled_data_sheet(
            **get_accuracy_validation_results(validated_evidence_sets),
            name='Accuracy validations',
        )
        report.add_styled_data_sheet(
            **get_cpu_queries_evidence_files_data(validated_evidence_sets.pop('cpu_queries')),
            name='CPU Queries',
        )
        report.add_styled_data_sheet(
            **get_power_cli_evidence_files_data(validated_evidence_sets.pop('power_cli')),
            name='VMWare Power CLI',
        )
        report.add_styled_data_sheet(
            **get_review_lite_evidence_files_data(validated_evidence_sets.pop('review_lite')),
            name='Oracle DB',
        )
        report.add_styled_data_sheet(
            **get_middleware_evidence_files_data(validated_evidence_sets.pop('middleware')),
            name='FMW',
        )
        report.add_styled_data_sheet(
            **get_rvtools_evidence_files_data(validated_evidence_sets.pop('rv_tools')),
            name='RVTools',
        )
        report.add_styled_data_sheet(
            **get_sccm_evidence_files_data(validated_evidence_sets.pop('sccm')),
            name='SCCM',
        )
        report.add_styled_data_sheet(
            **get_hp_ud_evidence_files_data(validated_evidence_sets.pop('hp_ud')),
            name='HP-UD',
        )
        report.add_styled_data_sheet(
            **get_softwareone_script_evidence_files_data(validated_evidence_sets.pop('softwareone_scripts')),
            name='SWO Java Installations',
        )
        report.add_styled_data_sheet(
            **get_snow_evidence_files_data(validated_evidence_sets.pop('snow')),
            name='Snow',
        )
        report.add_styled_data_sheet(
            **get_fnms_evidence_files_data(validated_evidence_sets.pop('fnms_reports')),
            name='FNMS',
        )
        report.add_styled_data_sheet(
            **get_hyperion_evidence_files_data(validated_evidence_sets.pop('hyperion')),
            name='Hyperion',
        )
        report.add_styled_data_sheet(
            **get_hyperion_hss_evidence_files_data(validated_evidence_sets.pop('hyperion_hss')),
            name='Hyperion HSS',
        )
        report.add_styled_data_sheet(
            **get_ebs_evidence_files_data(validated_evidence_sets.pop('ebs')),
            name='EBS',
        )
        report.add_styled_data_sheet(
            **get_peoplesoft_evidence_files_data(validated_evidence_sets.pop('peoplesoft')),
            name='Peoplesoft',
        )
        report.add_styled_data_sheet(
            **get_microsoft_evidence_files_data(validated_evidence_sets.pop('microsoft')),
            name='MS Health Check',
        )
        report.add_styled_data_sheet(
            **get_oracle_lms_options_file_data(validated_evidence_sets.pop('oracle_lms')),
            name='Oracle LMS',
        )
        report.add_styled_data_sheet(
            **get_sap_evidence_files_data(validated_evidence_sets.pop('sap')),
            name='SAP',
        )
        report.add_styled_data_sheet(
            **get_oracle_linux_kvm_output_files_data(validated_evidence_sets.pop('oracle_linux_kvm_output')),
            name='Accuracy OLKVM Data',
        )
        report.add_styled_data_sheet(
            **get_sap_system_data_evidence_files_data(validated_evidence_sets.pop('sap_system_data')),
            name='SAP System',
        )
        report.add_styled_data_sheet(
            **get_lansweeper_evidence_files_data(validated_evidence_sets.pop('lansweeper')),
            name='Lansweeper',
        )
        report.add_styled_data_sheet(
            **get_azure_exports_evidence_files_data(validated_evidence_sets.pop('azure_exports')),
            name='Azure Exports',
        )
        report.add_styled_data_sheet(
            **get_generic_evidence_files_data(validated_evidence_sets.pop('generic')),
            name='Generic',
        )

    if validated_evidence_sets:
        report_result(
            status=Impact.WARNING,
            message=f"The following evidence sets are not included in the TDV report because report generation for them hasn't been implemented yet: {list(validated_evidence_sets.keys())}",
        )


# %%
def run(validated_evidence_sets, *args):
    generate_report(validated_evidence_sets)
    return {'file~2_tdv.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
