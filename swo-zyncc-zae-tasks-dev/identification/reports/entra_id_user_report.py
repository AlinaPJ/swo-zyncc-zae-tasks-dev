# %%
from contextlib import suppress
from datetime import datetime
from enum import StrEnum
from operator import attrgetter
from typing import NamedTuple

from first import first
from xlsxwriter.utility import xl_cell_to_rowcol, xl_col_to_name, xl_rowcol_to_cell
from zae_data_models import infrastructure, microsoft

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import (
    CustomWorksheet,
    ExcelReport,
    NumFormat,
    ReportField,
    ReportGroup,
)

from identification.reports.entra_id_user_report_utils.mappings import COLUMN_MAPPINGS, ROW_MAPPINGS, SheetName
from shared import consolidated_paths as paths
from shared.report_formulas import Formula
from transformations import base_validators
from transformations.lookup_tables.application_name import M365
from transformations.microsoft.transformers import transform_date
from transformations.microsoft.validators import DATE_TIME_FORMATS

INPUT = ['identification']
OUTPUT = ['file~5_entra_id_user_report.xlsx']


ACCOUNT_SEARCH_LIST = [
    '0',
    '1',
    '2',
    '3',
    '4',
    '5',
    '6',
    '7',
    '8',
    '9',
    '10',
    '#ext',
    "(', ')",
    'account',
    'admin',
    'adoptie',
    'adoption',
    'afdeling',
    'applicatie',
    'application',
    'archief',
    'archive',
    'auto',
    'azure',
    'b2b',
    'back',
    'balie',
    'beheer',
    'beveiliging',
    'bijlage',
    'booking',
    'catering',
    'central',
    'centre',
    'centrum',
    'cloud',
    'cmdb',
    'communic',
    'computer',
    'connect',
    'control',
    'corona',
    'country',
    'crediteuren',
    'dashboard',
    'data',
    'debiteuren',
    'demo',
    'department',
    'desktop',
    'develop',
    'devops',
    'dienst',
    'directie',
    'employee',
    'exchange',
    'expertise',
    'fabriek',
    'facilitair',
    'facility',
    'facturen',
    'factuur',
    'fax',
    'financ',
    'flow',
    'foon',
    'functie',
    'function',
    'gebruiker',
    'global',
    'google',
    'groep',
    'group',
    'hrm',
    'human',
    'ict',
    'info',
    'infra',
    'inhuur',
    'inkoop',
    'innovatie',
    'innovation',
    'intranet',
    'invoice',
    'ipad',
    'kamer',
    'kantine',
    'kiosk',
    'kiosk',
    'laptop',
    'license',
    'licentie',
    'local',
    'location',
    'machine',
    'mail',
    'maintenance',
    'manage',
    'meeting',
    'microsoft',
    'mobiel',
    'mobile',
    'monitor',
    'netwerk',
    'office',
    'onedrive',
    'ontwikkel',
    'operat',
    'opslag',
    'payroll',
    'personeel',
    'phone',
    'plann',
    'postbus',
    'power',
    'presentatie',
    'presentation',
    'print',
    'procurement',
    'product',
    'project',
    'provision',
    'pwr',
    'rapport',
    'receptie',
    'reception',
    'reply',
    'report',
    'resource',
    'restaurant',
    'retail',
    'robot',
    'room',
    'rpa',
    'ruimte',
    'sales',
    'scan',
    'sccm',
    'scherm',
    'scom',
    'score',
    'script',
    'secretariaat',
    'security',
    'server',
    'service',
    'sharepoint',
    'site',
    'smtp',
    'solution',
    'storage',
    'store',
    'storing',
    'student',
    'support',
    'surface',
    'svc',
    'systeem',
    'system',
    'tableau',
    'tablet',
    'team',
    'test',
    'topdesk',
    'tst',
    'ultimo',
    'user',
    'verdieping',
    'vergader',
    'warehouse',
    'werkplek',
    'windows',
    'work',
    'wsus',
]

SORT_LIST = [
    'M365E5',
    'M365E3',
    'M365E3unatt',
    'M365F3',
    'M365F1',
    'O365E5',
    'O365E3',
    'O365E1',
    'O365F3',
    'EMSE5',
    'EMSE3',
    'WINE5',
    'WINE3',
    'E5Sec',
    'E5Sec-EMSE5',
    'F5Sec&Compl',
    'F5Security',
    'DefO365F1',
    'DefO365P2',
    'DefO365P1',
    'DefO365F1',
    'DefID',
    'DefCloud',
    'EntraIDP2',
    'EntraIDP1',
    'DefEndP2',
    'DefEndP1',
    'IntuneUsr',
    'IntuneDev',
    'E5Com',
    'F5Compliance',
    'E5IP&Gov',
    'F5IP&Gov',
    'E5InsRskMng',
    'F5InsRskMng',
    'E5eDiscAud',
    'F5eDiscAud',
    'PwrBiPremium',
    'PwrBiPremAddon',
    'PwrBiPro',
    'TeamsPhoneStd',
    'AudioConf',
    'AdvComm',
    'TeamsPremium',
    'TeamsMobilePhone',
    'TeamsShrdDev',
    'TeamsRoomsStd',
    'TeamsRoomsPrem',
    'TeamsRoomsPro',
    'M365AppsEntUsr',
    'M365AppsEntDvc',
    'EXOP2',
    'EXOP1',
    'EXOKiosk',
    'EXOArch',
    'SPP2',
    'SPP1',
    'OneDriveP2',
    'OneDriveP1',
    'CopilotM365',
    'PwrAppsP2',
    'PwrAppsUsr',
    'PwrAppsApp',
    'PwrApps1App',
    'PwrAutP2',
    'PwrAutUsr',
    'PwrAutAttUsr',
    'PwrAutFlow',
    'PwrAutUnattBot',
    'VisioP2',
    'VisioP1',
    'ProjP5',
    'Planner&ProjectP5',
    'ProjP3',
    'Planner&ProjectP3',
    'ProjP1',
    'ProjEss',
    'O365DLP',
    'UniversalPrint',
    'VivaLearning',
    'VivaSuite',
    'VivaTopics',
    'VivaInsights',
    'VivaGoals',
    'D365BCTeamMem',
    'D365CommerceAttach',
    'D365Commerce',
    'D365CustVoice',
    'D365CustSrvcPro',
    'D365CustSrvcEntAttach',
    'D365CustSrvcEnt',
    'D365CustSrvcEntCommVoice',
    'D365OperatActiv',
    'D365ProjOpAttach',
    'D365ProjOp',
    'D365SalesEnt',
    'D365SalesProAttach',
    'D365SalesPro',
    'D365SalesInsights',
    'D365SupplyCMAttach',
    'D365SupplyCM',
    'D365TeamMemberEnt',
    'D365TeamMember',
    'D365UniOpPlan',
    'D365CustEngPlan',
    'D365FinanceAttach',
    'D365Finance',
    'D365Guides',
    'D365RemoteAss',
    'D365Talent',
    'Win365-2vCPU-4-64',
    'Win365-2vCPU-4-128',
    'Win365-2vCPU-4-256',
    'Win365-2vCPU-16-128',
    'Win365-2vCPU-16-256',
    'Win365-4vCPU-16-128',
    'Win365-4vCPU-16-256',
    'Win365-4vCPU-16-512',
    'Win365-8vCPU-32-128',
    'Win365-8vCPU-32-256',
    'Win365-8vCPU-32-512',
]


class AccountType(StrEnum):
    NON_365_SUB = 'non-365 sub'
    EXO_ONLY = 'EXO-only'
    F1 = 'F1'
    F3 = 'F3'
    E1 = 'E1'
    E3 = 'E3'
    E5 = 'E5'


class Opportunity(StrEnum):
    DOWNGRADE_OPPTY = 'downgrade oppty'
    VISIO_P2_TO_P1_OPPTY = 'Visio P2 to P1 oppty'
    PROJ_P3_P5_TO_P1_OPPTY = 'Proj P3/P5 to P1 oppty'
    VISIO_PROJ_OPPTY = 'Visio/Proj Oppty'


class OptimizationCategory(StrEnum):
    BLOCKED_ACCOUNTS = 'Blocked accounts'
    DOUBLE_LICENSED = 'Double licensed'


class OpportunityFamily(StrEnum):
    BLOCKED = 'Blocked'
    INACTIVE_365_RECENT_SIGN_IN = 'Inactive 365 | Recent sign-in'
    INACTIVE_365 = 'Inactive 365'
    INACTIVE_NON_365 = 'Inactive non-365'
    POT_365_DOWNGRADE = 'Pot. 365 downgrade'
    POT_DOWNGRADE = 'Pot. downgrade'
    DOUBLE_LIC = 'Double lic.'


class NextStepAdvice(StrEnum):
    REVIEW_REMOVE_SUBS = 'review & remove subs'
    REVIEW_DOWNGRADE_TO_SEC_MIN = 'review & downgrade to sec. min.'
    REVIEW_DOWNGRADE_SUBS = 'review & downgrade subs'
    REVIEW_DOWNGRADE = 'review & downgrade'
    REVIEW_UNDOUBLE_SUBS = 'review & undouble subs'
    UNDOUBLE_SUBS = 'undouble subs'
    REMOVE_VISIO_PROJECT_SUBS = 'remove visio & project subs'
    REMOVE_VISIO_SUB = 'remove visio sub'
    REMOVE_PROJECT_SUB = 'remove project sub'


class ExchangeOnlinePlan(StrEnum):
    EXCHANGE_ONLINE_PLAN_2 = 'Exchange Online Plan 2'
    EXCHANGE_ONLINE_PLAN_1 = 'Exchange Online Plan 1'
    EXCHANGE_ONLINE_KIOSK = 'Exchange Online Kiosk'


class OneDriveBusinessPlan(StrEnum):
    ONEDRIVE_BUSS_PLAN_1 = 'OneDrive Buss Plan 1'
    ONEDRIVE_BUSS_PLAN_2 = 'OneDrive Buss Plan 2'
    ONEDRIVE_BUSS_KIOSK = 'OneDrive Buss Kiosk'


class ProbabilityCategory(StrEnum):
    HIGHEST_PROBABILITY = '1. highest probability'
    MEDIUM_PROBABILITY = '2. medium probability'
    LOWEST_PROBABILITY = '3. lowest probability'


class CallDirection(StrEnum):
    INBOUND = 'inbound'
    OUTBOUND = 'outbound'


# %%
path_to_individual = paths.ConsolidatedEntraIdAccount.to_individual
path_from_entra_id_to_products = paths.ConsolidatedEntraIdAccount.to_assigned_products
path_to_usage = paths.ConsolidatedEntraIdAccount.to_usage
path_to_feature_name = paths.ConsolidatedEntraIdAccount.to_feature_name
path_to_o365_activation_user_detail = paths.ConsolidatedEntraIdAccount.to_o365_activation_user_detail


# %%
def get_individual_from_account(entra_id_account):
    individual = None
    if entra_id_account._related[path_to_individual]:
        [individual] = entra_id_account._related[path_to_individual]
    return individual


def is_active_license(product):
    return product.name.lower() not in ['free or trial license', 'unlicensed']


def get_sort_key_by_product_name(product_name):
    try:
        return SORT_LIST.index(product_name)
    except ValueError:
        return 0


def get_sort_key_by_product(product):
    try:
        return SORT_LIST.index(product.name)
    except ValueError:
        return 0


def get_active_license_product_names(products):
    return ' + '.join(
        sorted((product.name for product in products if is_active_license(product)), key=get_sort_key_by_product_name),
    )


def convert_boolean(value):
    if value is True:
        return 'YES'
    elif value is False:
        return 'NO'

    return None


def active_license_exists(products):
    return any(product for product in products if is_active_license(product))


def days_to_date_range(days, upper_bound=None, uppercase_year=True):
    if days < 90:
        return 'recent'
    elif days < 180:
        return '3-6m'
    elif days < 365:
        return '6-12m'
    elif days < 730 or upper_bound == '1Yr+':
        return '1YR+' if uppercase_year else '1Yr+'
    elif days < 1095 or upper_bound == '2Yr+':
        return '2YR+' if uppercase_year else '2Yr+'
    else:
        return '3YR+' if uppercase_year else '3Yr+'


def get_max_report_refresh_date():
    refresh_dates = [
        base_validators.parse_datetime(record.report_refresh_date)
        for record in [
            *db.all(microsoft.MailboxUsage),
            *db.all(microsoft.ProplusUsageUser),
            *db.all(microsoft.OnedriveUsageAccount),
            *db.all(microsoft.O365ActiveUser),
        ]
        if record.report_refresh_date
    ]
    return max(refresh_dates, default=None)


# %%
def get_optimization_details_column_range(optimization_details_sheet, column_name):
    return f"'{SheetName.OPTIMIZATION_DETAILS}'!{COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS][column_name]}{optimization_details_sheet._start_row}:{COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS][column_name]}{optimization_details_sheet._end_row}"


class SummarisationMethod(StrEnum):
    SUM = 'SUM'
    COUNT = 'COUNT'


class PivotTableField(NamedTuple):
    source_column_name: str
    """The name of source column in the optimization details sheet to summarise."""

    pivot_table_column_name: str
    """The name will be used in the pivot table column header."""

    summarise_by: SummarisationMethod
    """The method to summarise the source column."""

    extra_calculation: str | None = None
    """
    A string with the format key `summarisation` into which the final
    summarisation will be formatted. This can be used to add extra calculation
    to a value.
    """


def create_pivot_table(
    optimization_details_sheet: CustomWorksheet,
    table_name: str,
    pivot_table_rows: list[str],
    pivot_table_fields: list[PivotTableField],
    n_extra_rows: int = 25,
    add_totals: bool = True,
):
    """Create a pivot tables using formulas.

    Args:
        optimization_details_sheet: The worksheet object for the optimization details sheet.
        table_name: The name of the pivot table to be created.
        pivot_table_rows: A list of names of columns for which to get unique combinations to group on.
            Excel calls this pivot table "rows"
        pivot_table_fields: A list of PivotTableFields each representing a value field for the pivot table.
        n_extra_rows: The number of extra rows to add to the table to make space for any unique row combinations.
        add_totals: Whether to add a formula line with SUM totals for the field columns.
    """
    pivot_table_rows_column_indexes = [
        xl_cell_to_rowcol(f'{COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS][column_name]}1')[1]
        for column_name in pivot_table_rows
    ]
    max_column_index = max(pivot_table_rows_column_indexes)

    # formula to get the unique combinations of values from the given columns in the optimization details sheet
    # this is what excel would call the "rows" of the pivot table
    pivot_table_rows_array = f"UNIQUE(CHOOSECOLS('{SheetName.OPTIMIZATION_DETAILS}'!{xl_rowcol_to_cell(optimization_details_sheet._start_row, 0)}:{xl_rowcol_to_cell(optimization_details_sheet._end_row, max_column_index)},{','.join(str(index + 1) for index in pivot_table_rows_column_indexes)}))"

    # Use matrix multiplication to covert the 2D array of lines and columns into a 1D array with TRUE/FALSE
    # for each lines depending on whether it's all blanks or not. The nested curly brackets are necessary
    # because arrays are written using curly brackets in excel and they need to be escaped for the f-string
    # below and the .format that is called on any formula when writing the report to a file
    pivot_table_rows_empty_filter = f'MMULT(--({pivot_table_rows_array}<>{{{{{",".join(['""'] * len(pivot_table_rows))}}}}}),{{{{{";".join("1" * len(pivot_table_rows))}}}}}),"")'

    # filter the rows with all empty columns because they are handled by the blank formulas
    pivot_table_rows_formula = f'=FILTER({pivot_table_rows_array},{pivot_table_rows_empty_filter}'
    # strip '=' so this can be embedded inside INDEX(...) without creating a nested formula string
    unique_filtered_inner = pivot_table_rows_formula[1:]

    # Create the conditions which the summarisation cells will use to filter the optimization details sheet
    pivot_table_rows_column_ranges = [
        get_optimization_details_column_range(optimization_details_sheet, column_name)
        for column_name in pivot_table_rows
    ]
    pivot_table_row_conditions = ','.join(
        f'{pivot_table_rows_column_ranges[index]},{xl_col_to_name(optimization_details_sheet._column_offset + index)}{{row}}'
        for index in range(len(pivot_table_rows_column_ranges))
    )
    pivot_table_row_conditions_blank = ','.join(
        f'{pivot_table_rows_column_ranges[index]},""' for index in range(len(pivot_table_rows_column_ranges))
    )

    field_formulas = {}
    for pivot_table_field in pivot_table_fields:
        optimization_details_column_range = get_optimization_details_column_range(
            optimization_details_sheet,
            pivot_table_field.source_column_name,
        )

        if pivot_table_field.summarise_by == 'COUNT':
            summarisation = f'COUNTIFS({optimization_details_column_range},"<>",{pivot_table_row_conditions})'
            summarisation_blank = f'COUNTIFS({pivot_table_row_conditions_blank})'
        elif pivot_table_field.summarise_by == 'SUM':
            summarisation = f'SUMIFS({optimization_details_column_range},{pivot_table_row_conditions})'
            summarisation_blank = f'SUMIFS({optimization_details_column_range},{pivot_table_row_conditions_blank})'
        else:
            raise RuntimeError('Unknown summarisation method.')

        if pivot_table_field.extra_calculation:
            summarisation = pivot_table_field.extra_calculation.format(summarisation=summarisation)
            summarisation_blank = pivot_table_field.extra_calculation.format(summarisation=summarisation_blank)

        # if all pivot table "row" columns are empty, this is an extra row so don't show anything in the value cell
        pivot_table_rows_filter = '*'.join(
            f'({xl_col_to_name(optimization_details_sheet._column_offset + index)}{{row}}<>"")'
            for index in range(len(pivot_table_rows_column_ranges))
        )

        field_formulas[pivot_table_field] = {
            'formula': f'=FILTER({summarisation},{pivot_table_rows_filter},"")',
            'formula_blank': f'={summarisation_blank}',
        }

    lines = [
        # Handle the blank row
        [
            ReportGroup(
                table_name,
                *[ReportField(column_name, value='(blank)') for column_name in pivot_table_rows],
                *[
                    ReportField(
                        pivot_table_field.pivot_table_column_name,
                        value=field_formulas[pivot_table_field]['formula_blank'],
                    )
                    for pivot_table_field in pivot_table_fields
                ],
            ),
        ],
        # Each row independently extracts one unique combination via INDEX rather than a single spill
        # formula, so that rows can be sorted in Excel without triggering "can't change part of an array".
        *[
            [
                ReportGroup(
                    table_name,
                    *[
                        ReportField(
                            pivot_table_rows[col_idx],
                            value=f'=IFERROR(INDEX({unique_filtered_inner},{row_idx},{col_idx + 1}),"")',
                        )
                        for col_idx in range(len(pivot_table_rows))
                    ],
                    *[
                        ReportField(
                            pivot_table_field.pivot_table_column_name,
                            value=field_formulas[pivot_table_field]['formula'],
                        )
                        for pivot_table_field in pivot_table_fields
                    ],
                ),
            ]
            for row_idx in range(1, n_extra_rows + 1)
        ],
    ]

    header = [
        ReportGroup(
            table_name,
            *[ReportField(column_name) for column_name in pivot_table_rows],
            *[
                ReportField(
                    pivot_table_field.pivot_table_column_name,
                    formula=Formula.SUBTOTAL_SUM if add_totals else None,
                )
                for pivot_table_field in pivot_table_fields
            ],
        ),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def create_ao_accounts_sheet(optimization_details_sheet):
    pivot_table_row_names = ['Account Type']
    pivot_table_fields = [
        PivotTableField(
            source_column_name='Account Type',
            pivot_table_column_name='Total',
            summarise_by=SummarisationMethod.COUNT,
        ),
    ]

    return create_pivot_table(optimization_details_sheet, '# Accounts', pivot_table_row_names, pivot_table_fields)


# %%
def add_ratio_pie_chart(report, ao_user_functional_sheet):
    pie_chart = report._workbook.add_chart({'type': 'pie'})

    values_range = f"='{SheetName.AO_USER_FUNCTIONAL}'!{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['#']}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Users']}:{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['#']}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Functionals']}"
    categories_range = f"='{SheetName.AO_USER_FUNCTIONAL}'!{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Type']}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Users']}:{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Type']}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Functionals']}"
    pie_chart.add_series(
        {
            'values': values_range,
            'categories': categories_range,
        },
    )

    pie_chart.set_title({'name': 'USER / FUNCTIONAL RATIO #'})
    ao_user_functional_sheet.insert_chart(ao_user_functional_sheet._end_row + 2, 1, pie_chart)


def create_ao_user_functional_sheet(ao_account_sheet):
    account_type_range = f"'{SheetName.AO_ACCOUNTS}'!{COLUMN_MAPPINGS[SheetName.AO_ACCOUNTS]['Account type']}{ao_account_sheet._start_row + 1}:{COLUMN_MAPPINGS[SheetName.AO_ACCOUNTS]['Account type']}{ao_account_sheet._end_row + 1}"
    account_type_total_range = f"'{SheetName.AO_ACCOUNTS}'!{COLUMN_MAPPINGS[SheetName.AO_ACCOUNTS]['Total']}{ao_account_sheet._start_row + 1}:{COLUMN_MAPPINGS[SheetName.AO_ACCOUNTS]['Total']}{ao_account_sheet._end_row + 1}"

    n_users_cell = (
        f'{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]["#"]}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]["Users"]}'
    )
    n_functionals_cell = f'{COLUMN_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]["#"]}{ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]["Functionals"]}'

    n_users_formula = f'=SUMIF({account_type_range},"*user*",{account_type_total_range})'
    n_functionals_formula = f'=SUM({account_type_total_range})-{n_users_cell}'

    percentage_users_formula = (
        f'=IF(SUM({account_type_total_range})<>0,{n_users_cell}/SUM({account_type_total_range}),0)'
    )
    percentage_functionals_formula = (
        f'=IF(SUM({account_type_total_range})<>0,{n_functionals_cell}/SUM({account_type_total_range}),0)'
    )

    lines = [
        [
            ReportGroup(
                'USER / FUNCTIONAL RATIO',
                ReportField('Type', value='Users'),
                ReportField('#', value=n_users_formula),
                ReportField('%', value=percentage_users_formula, num_format=NumFormat.PERCENTAGE),
            ),
        ],
        [
            ReportGroup(
                'USER / FUNCTIONAL RATIO',
                ReportField('Type', value='Functionals'),
                ReportField('#', value=n_functionals_formula),
                ReportField('%', value=percentage_functionals_formula, num_format=NumFormat.PERCENTAGE),
            ),
        ],
    ]

    header = [
        ReportGroup(
            'USER / FUNCTIONAL RATIO',
            ReportField('Type'),
            ReportField('#', formula=Formula.SUM),
            ReportField('%', formula=Formula.SUM),
        ),
    ]

    return {
        'header': header,
        'data': lines,
    }


# %%
def create_ao_365_distribution_sheet(optimization_details_sheet):
    pivot_table_row_names = ['Account Category']
    pivot_table_fields = [
        PivotTableField(
            source_column_name='Account Category',
            pivot_table_column_name='Total',
            summarise_by=SummarisationMethod.COUNT,
        ),
    ]

    return create_pivot_table(
        optimization_details_sheet,
        'Current 365 distribution',
        pivot_table_row_names,
        pivot_table_fields,
    )


# %%
def create_licenses_sheet():
    product_lists = db.all(microsoft.ProductList)

    if product_lists and product_lists[0].available_licenses:
        # New scenario
        total_licenses = f'=IF({COLUMN_MAPPINGS[SheetName.LICENSES]["Available"]}{{row}}="Unlimited","Unlimited",{COLUMN_MAPPINGS[SheetName.LICENSES]["Available"]}{{row}} + {COLUMN_MAPPINGS[SheetName.LICENSES]["Currently Assigned"]}{{row}})'

        lines = [
            [
                ReportField('Product Title', value=product_list.product_title),
                ReportField('Total Licenses', value=total_licenses, num_format=NumFormat.INTEGER),
                ReportField('Currently Assigned', value=product_list.assigned_licenses, num_format=NumFormat.INTEGER),
                ReportField('Available', value=product_list.available_licenses, num_format=NumFormat.INTEGER),
            ]
            for product_list in product_lists
        ]
    else:
        # Old scenario
        available_licenses = f'=IF({COLUMN_MAPPINGS[SheetName.LICENSES]["Currently Assigned"]}{{row}}="","",{COLUMN_MAPPINGS[SheetName.LICENSES]["Total Licenses"]}{{row}}-{COLUMN_MAPPINGS[SheetName.LICENSES]["Currently Assigned"]}{{row}})'

        lines = [
            [
                ReportField('Product Title', value=product_list.product_title),
                ReportField('Total Licenses', value=product_list.total_licenses, num_format=NumFormat.INTEGER),
                ReportField('Currently Assigned', value=product_list.assigned_licenses, num_format=NumFormat.INTEGER),
                ReportField('Available', value=available_licenses, num_format=NumFormat.INTEGER),
            ]
            for product_list in product_lists
        ]

    header = [
        ReportField('Product Title'),
        ReportField('Total Licenses'),
        ReportField('Currently Assigned'),
        ReportField('Available'),
    ]

    return {
        'header': header,
        'data': lines,
    }


# %%
def get_recently_created_formula(recently_created_count, optimization_details_column_mapping):
    return f'=IF({optimization_details_column_mapping["Days Since Creation"]}{{row}}<{recently_created_count},"YES","")'


def get_365_inactivity_formula(optimization_details_column_mapping):
    return f"""=IF(
        {optimization_details_column_mapping['Last O365 Usage']}{{row}}="",
        "inactive",

        IF({optimization_details_column_mapping['Days Since Usage']}{{row}}<90,
        "recent",

        IF({optimization_details_column_mapping['Days Since Usage']}{{row}}<180,
        "3-6m",

        IF({optimization_details_column_mapping['Days Since Usage']}{{row}}<365,
        "6-12m",

        IF({optimization_details_column_mapping['Days Since Usage']}{{row}}<730,
        "1Yr+",

        IF({optimization_details_column_mapping['Days Since Usage']}{{row}}<1095,
        "2Yr+",
        "3Yr+"
    ))))))"""


def get_potential_downgrade_oppty_formula(optimization_details_column_mapping):
    return f"""=IF(
        {optimization_details_column_mapping['Potential non-O365']}{{row}}=1,
        "{AccountType.NON_365_SUB}",

        IF({optimization_details_column_mapping['Potential EXO-only']}{{row}}=1,
        "{AccountType.EXO_ONLY}",

        IF({optimization_details_column_mapping['Potential F3']}{{row}}=1,
        "{AccountType.F3}",

        IF({optimization_details_column_mapping['Potential E1']}{{row}}=1,
        "{AccountType.E1}",
        ""
    ))))"""


def get_visio_oppty_formula(optimization_details_column_mapping, visio_column_mapping):
    return f'=IF(XLOOKUP({optimization_details_column_mapping["User Principal Name"]}{{row}},\'{SheetName.VISIO}\'!{visio_column_mapping["User Principal Name"]}:{visio_column_mapping["User Principal Name"]},\'{SheetName.VISIO}\'!{visio_column_mapping["Visio optimizing oppty"]}:{visio_column_mapping["Visio optimizing oppty"]},"")="{Opportunity.VISIO_P2_TO_P1_OPPTY}","{Opportunity.DOWNGRADE_OPPTY}",XLOOKUP({optimization_details_column_mapping["User Principal Name"]}{{row}},\'{SheetName.VISIO}\'!{visio_column_mapping["User Principal Name"]}:{visio_column_mapping["User Principal Name"]},\'{SheetName.VISIO}\'!{visio_column_mapping["Visio optimizing oppty"]}:{visio_column_mapping["Visio optimizing oppty"]},""))'


def get_project_oppty_formula(optimization_details_column_mapping, project_column_mapping):
    return f'=IF(XLOOKUP({optimization_details_column_mapping["User Principal Name"]}{{row}},\'{SheetName.PROJECT}\'!{project_column_mapping["User Principal Name"]}:{project_column_mapping["User Principal Name"]},\'{SheetName.PROJECT}\'!{project_column_mapping["Project optimizing oppty"]}:{project_column_mapping["Project optimizing oppty"]},"")="{Opportunity.PROJ_P3_P5_TO_P1_OPPTY}","{Opportunity.DOWNGRADE_OPPTY}",XLOOKUP({optimization_details_column_mapping["User Principal Name"]}{{row}},\'{SheetName.PROJECT}\'!{project_column_mapping["User Principal Name"]}:{project_column_mapping["User Principal Name"]},\'{SheetName.PROJECT}\'!{project_column_mapping["Project optimizing oppty"]}:{project_column_mapping["Project optimizing oppty"]},""))'


def get_double_licensed_oppty_formula(optimization_details_column_mapping, license_group_pricing_column_mapping):
    return f'=IF(XLOOKUP({optimization_details_column_mapping["Current License Group"]}{{row}},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["License Group"]}:{license_group_pricing_column_mapping["License Group"]},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["Possible Double licensed?(YES)"]}:{license_group_pricing_column_mapping["Possible Double licensed?(YES)"]},"")="","",XLOOKUP({optimization_details_column_mapping["Current License Group"]}{{row}},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["License Group"]}:{license_group_pricing_column_mapping["License Group"]},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["Possible Double licensed?(YES)"]}:{license_group_pricing_column_mapping["Possible Double licensed?(YES)"]},""))'


def get_account_category_formula(account_category_information, optimization_details_column_mapping):
    return f'="{account_category_information} " & IF(ISNUMBER(SEARCH("*user*", {optimization_details_column_mapping["Account Type"]}{{row}})), "user", "functional")'


def get_opportunity_family_formula(optimization_details_column_mapping):
    return f"""=IF(
        {optimization_details_column_mapping['Optimization Details']}{{row}} = "{OptimizationCategory.BLOCKED_ACCOUNTS}",
        "{OpportunityFamily.BLOCKED}",

        IF(
            ISNUMBER(SEARCH("last sign-in: recent", {optimization_details_column_mapping['Optimization Details']}{{row}})),
            "{OpportunityFamily.INACTIVE_365_RECENT_SIGN_IN}",

            IF(ISNUMBER(SEARCH("Inactive 365", {optimization_details_column_mapping['Optimization Details']}{{row}})),
            "{OpportunityFamily.INACTIVE_365}",

                IF(ISNUMBER(SEARCH("Inactive non", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                "{OpportunityFamily.INACTIVE_NON_365}",

                    IF(
                        OR(
                            ISNUMBER(SEARCH("downgrade: {AccountType.E1}", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                            ISNUMBER(SEARCH("downgrade: {AccountType.F3}", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                            ISNUMBER(SEARCH("downgrade: {AccountType.F1}", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                            ISNUMBER(SEARCH("downgrade: {AccountType.EXO_ONLY}", {optimization_details_column_mapping['Optimization Details']}{{row}}))
                            ),
                            "{OpportunityFamily.POT_365_DOWNGRADE}",

                                IF(
                                    OR(
                                        ISNUMBER(SEARCH("Visio", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                        ISNUMBER(SEARCH("Project", {optimization_details_column_mapping['Optimization Details']}{{row}}))
                                        ),
                                        "{Opportunity.VISIO_PROJ_OPPTY}",

                                            IF(
                                                {optimization_details_column_mapping['Optimization Details']}{{row}} = "{OptimizationCategory.DOUBLE_LICENSED}",
                                                "{OpportunityFamily.DOUBLE_LIC}",
                                                ""
                                                )
                                    )
                        )
                    )
                )
            )
        )
    """


def get_optimization_category_name_formula(optimization_details_column_mapping):
    return f"""=IF(
        AND(
            {optimization_details_column_mapping['Disabled']}{{row}} = "YES",
            {optimization_details_column_mapping['Created < 90 Days']}{{row}} = "",
            {optimization_details_column_mapping['Mailbox Type']}{{row}} <> "shared"
        ),
        "{OptimizationCategory.BLOCKED_ACCOUNTS}",

        IF(
            AND(
                ISNUMBER(SEARCH("other",{optimization_details_column_mapping['Account Category']}{{row}})) = TRUE,
                {optimization_details_column_mapping['Last Entra Login']}{{row}} <> "",
                {optimization_details_column_mapping['Last Entra Login']}{{row}} <> "recent",
                {optimization_details_column_mapping['Created < 90 Days']}{{row}} = ""
            ),
            "Inactive non-365 accounts | last sign in: " & {optimization_details_column_mapping['Last Entra Login']}{{row}},

            IF(
                AND(
                    ISNUMBER(SEARCH("other",{optimization_details_column_mapping['Account Category']}{{row}})) = FALSE,
                    {optimization_details_column_mapping['O365 Usage']}{{row}} <> "",
                    {optimization_details_column_mapping['O365 Usage']}{{row}} <> "recent",
                    {optimization_details_column_mapping['Created < 90 Days']}{{row}} = ""
                ),
                "Inactive 365 accounts | last activity: " & {optimization_details_column_mapping['O365 Usage']}{{row}} &
                " | last sign-in: " & {optimization_details_column_mapping['Last Entra Login']}{{row}},

                IF(
                    AND(
                        OR(
                            {optimization_details_column_mapping['O365 Downgrade']}{{row}} <> "",
                            {optimization_details_column_mapping['Visio']}{{row}} = "{Opportunity.DOWNGRADE_OPPTY}",
                            {optimization_details_column_mapping['Project']}{{row}} = "{Opportunity.DOWNGRADE_OPPTY}"
                        ),
                        {optimization_details_column_mapping['Days Since Creation']}{{row}} > 90
                    ),
                    "Potential downgrade: " & MID(
                        IF({optimization_details_column_mapping['O365 Downgrade']}{{row}} <> "", " & " & {optimization_details_column_mapping['O365 Downgrade']}{{row}}, "") &
                        IF({optimization_details_column_mapping['Visio']}{{row}}="downgrade oppty"," & Visio","") &
                        IF({optimization_details_column_mapping['Project']}{{row}}="downgrade oppty"," & Project","") &
                        IF(
                            AND(ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})), ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}}))),
                            " , Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})) &
                            " , Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})),
                            IF(
                                ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})),
                                " , Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})),
                                IF(
                                    ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}})),
                                    " , Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})),
                                    ""
                                )
                            )
                        ) &
                        IF({optimization_details_column_mapping['Duplicate Licensing']}{{row}}<>""," , Double lic.",""),
                    4, 1000),

                    IF(
                        AND(ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})),ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}})),{optimization_details_column_mapping['Duplicate Licensing']}{{row}}<>""),
                        "Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})) &
                        " , Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})) &
                        " , Double licensed",
                        IF(
                            AND(ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})),{optimization_details_column_mapping['Duplicate Licensing']}{{row}}<>""),
                            "Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})) &
                            " , Double licensed",
                            IF(
                                AND(ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}})),{optimization_details_column_mapping['Duplicate Licensing']}{{row}}<>""),
                                "Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})) &
                                " , Double licensed",
                                IF(
                                    AND(ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})),ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}}))),
                                    "Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})) &
                                    " , Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})),
                                    IF(
                                        ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Visio']}{{row}})),
                                        "Visio last activity: " & MID({optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Visio']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Visio']}{{row}})),
                                        IF(
                                            ISNUMBER(SEARCH("last activity",{optimization_details_column_mapping['Project']}{{row}})),
                                            "Project last activity: " & MID({optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}, SEARCH(" ", {optimization_details_column_mapping['Project']}{{row}}) + 1) + 1, LEN({optimization_details_column_mapping['Project']}{{row}})),
                                            IF({optimization_details_column_mapping['Duplicate Licensing']}{{row}}<>"","Double licensed","")
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )"""


def get_next_step_advice_formula(optimization_details_column_mapping):
    return f"""=IF(
        {optimization_details_column_mapping['Optimization Details']}{{row}}="{OptimizationCategory.BLOCKED_ACCOUNTS}",
        "{NextStepAdvice.REVIEW_REMOVE_SUBS}",

        IF(
            {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.INACTIVE_NON_365}",
            "{NextStepAdvice.REVIEW_REMOVE_SUBS}",

            IF(
                {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.INACTIVE_365}",
                "{NextStepAdvice.REVIEW_REMOVE_SUBS}",

                IF(
                    {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.INACTIVE_365_RECENT_SIGN_IN}",
                    "{NextStepAdvice.REVIEW_DOWNGRADE_TO_SEC_MIN}",

                    IF(
                        {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.POT_DOWNGRADE}",
                        "{NextStepAdvice.REVIEW_DOWNGRADE_SUBS}",

                        IF(
                            {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.POT_DOWNGRADE} + {OpportunityFamily.DOUBLE_LIC}",
                            "{NextStepAdvice.REVIEW_DOWNGRADE} + {NextStepAdvice.UNDOUBLE_SUBS}",

                            IF(
                                AND(
                                    ISNUMBER(SEARCH("downgrade", {optimization_details_column_mapping['Optimization Details']}{{row}})) = TRUE,
                                    ISNUMBER(SEARCH("double", {optimization_details_column_mapping['Optimization Details']}{{row}})) = TRUE
                                ),
                                "{NextStepAdvice.REVIEW_DOWNGRADE} + {NextStepAdvice.UNDOUBLE_SUBS}",

                                IF(
                                    ISNUMBER(SEARCH("downgrade", {optimization_details_column_mapping['Optimization Details']}{{row}})) = TRUE,
                                    "{NextStepAdvice.REVIEW_DOWNGRADE_SUBS}",

                                    IF(
                                        ISNUMBER(SEARCH("double", {optimization_details_column_mapping['Optimization Details']}{{row}})) = TRUE,
                                        "{NextStepAdvice.REVIEW_UNDOUBLE_SUBS}",

                                        IF(
                                            AND(
                                                ISNUMBER(SEARCH("visio last activity", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                ISNUMBER(SEARCH("project last activity", {optimization_details_column_mapping['Optimization Details']}{{row}}))
                                            ),
                                            IF(
                                                ISNUMBER(SEARCH("downgrade", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                "{NextStepAdvice.REVIEW_DOWNGRADE} + ",
                                                ""
                                            ) & "{NextStepAdvice.REMOVE_VISIO_PROJECT_SUBS}",

                                            IF(
                                                ISNUMBER(SEARCH("visio last activity", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                IF(
                                                    ISNUMBER(SEARCH("downgrade", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                    "{NextStepAdvice.REVIEW_DOWNGRADE} + ",
                                                    ""
                                                ) & "{NextStepAdvice.REMOVE_VISIO_SUB}",

                                                IF(
                                                    ISNUMBER(SEARCH("project last activity", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                    IF(
                                                        ISNUMBER(SEARCH("downgrade", {optimization_details_column_mapping['Optimization Details']}{{row}})),
                                                        "{NextStepAdvice.REVIEW_DOWNGRADE} + ",
                                                        ""
                                                    ) & "{NextStepAdvice.REMOVE_PROJECT_SUB}",
                                                    ""
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
    )"""


def get_probability_category_formula(optimization_details_column_mapping):
    return f"""=IF(
        OR(
            {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.BLOCKED}",
            {optimization_details_column_mapping['Optimization Family']}{{row}} = "{OpportunityFamily.DOUBLE_LIC}",
            {optimization_details_column_mapping['Optimization Family']}{{row}} = "{Opportunity.VISIO_PROJ_OPPTY}"
        ),
        "{ProbabilityCategory.HIGHEST_PROBABILITY}",
        IF(
            ISNUMBER(SEARCH("{OpportunityFamily.POT_365_DOWNGRADE}", {optimization_details_column_mapping['Optimization Family']}{{row}})),
            "{ProbabilityCategory.LOWEST_PROBABILITY}",

            IF(
                OR(
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: 6-12m",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: 6-12m",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: 6-12m",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: 6-12m",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: 6-12m",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: no sign-ins",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: 3YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: 2YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: 1YR+",
                    {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: 6-12m"
                ),
                "{ProbabilityCategory.HIGHEST_PROBABILITY}",

                IF(
                    OR(
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: no sign-ins",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: 3YR+",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: 2YR+",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: 1YR+",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: 6-12m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: 3-6m",
                        {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive non-365 accounts | last sign in: 3-6m"
                    ),
                    "{ProbabilityCategory.MEDIUM_PROBABILITY}",

                    IF(
                        OR(
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: inactive | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3YR+ | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 2YR+ | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 1YR+ | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 6-12m | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Inactive 365 accounts | last activity: 3-6m | last sign-in: recent",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Potential downgrade: {AccountType.E1}",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Potential downgrade: {AccountType.F3}",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Potential downgrade: {AccountType.F1}",
                            {optimization_details_column_mapping['Optimization Details']}{{row}} = "Potential downgrade: {AccountType.EXO_ONLY}"
                        ),
                        "{ProbabilityCategory.LOWEST_PROBABILITY}",
                        ""
                    )
                )
            )
        )
    )"""


def get_optimized_license_group_formula(optimization_details_column_mapping):
    return f'=IF({optimization_details_column_mapping["Advice"]}{{row}}="{NextStepAdvice.REVIEW_REMOVE_SUBS}","remove subs","")'


def get_current_cost_formula(optimization_details_column_mapping, license_group_pricing_column_mapping):
    return f"=IF(XLOOKUP({optimization_details_column_mapping['Current License Group']}{{row}},'{SheetName.LICENSE_GROUP_PRICING}'!{license_group_pricing_column_mapping['License Group']}:{license_group_pricing_column_mapping['License Group']},'{SheetName.LICENSE_GROUP_PRICING}'!{license_group_pricing_column_mapping['License Group Price (monthly)']}:{license_group_pricing_column_mapping['License Group Price (monthly)']})=\"\",\"\",XLOOKUP({optimization_details_column_mapping['Current License Group']}{{row}},'{SheetName.LICENSE_GROUP_PRICING}'!{license_group_pricing_column_mapping['License Group']}:{license_group_pricing_column_mapping['License Group']},'{SheetName.LICENSE_GROUP_PRICING}'!{license_group_pricing_column_mapping['License Group Price (monthly)']}:{license_group_pricing_column_mapping['License Group Price (monthly)']}))"


def get_optimized_cost_formula(optimization_details_column_mapping, license_group_pricing_column_mapping):
    return f'=IF({optimization_details_column_mapping["Optimized License Group"]}{{row}}="",{optimization_details_column_mapping["Current Cost"]}{{row}},XLOOKUP({optimization_details_column_mapping["Optimized License Group"]}{{row}},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["License Group"]}:{license_group_pricing_column_mapping["License Group"]},\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["License Group Price (monthly)"]}:{license_group_pricing_column_mapping["License Group Price (monthly)"]},"lic group not exists"))'


def get_savings_formula(optimization_details_column_mapping):
    return f'=IF({optimization_details_column_mapping["Optimized Cost"]}{{row}}="lic group not exists",{optimization_details_column_mapping["Optimized Cost"]}{{row}},{optimization_details_column_mapping["Current Cost"]}{{row}}-{optimization_details_column_mapping["Optimized Cost"]}{{row}})'


def get_potential_non_o365_account_formula(optimization_details_column_mapping):
    return f'=IF(ISNUMBER(SEARCH(" ",{optimization_details_column_mapping["Account Category"]}{{row}}))=FALSE,"",IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["Office Web / Mobile Apps Usage"]}{{row}}=0,{optimization_details_column_mapping["Teams Usage"]}{{row}}=0,{optimization_details_column_mapping["EXO Usage"]}{{row}}=0,{optimization_details_column_mapping["OneDrive Usage"]}{{row}}=0,{optimization_details_column_mapping["SharePoint Usage"]}{{row}}=0),1,0))'
    return f'=IF(ISNUMBER(SEARCH(" ",{optimization_details_column_mapping["Account Category"]}{{row}}))=FALSE,"",IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["Office Web / Mobile Apps Usage"]}{{row}}=0,{optimization_details_column_mapping["Teams Usage"]}{{row}}=0,{optimization_details_column_mapping["EXO Usage"]}{{row}}=0,{optimization_details_column_mapping["OneDrive Usage"]}{{row}}=0,{optimization_details_column_mapping["SharePoint Usage"]}{{row}}=0),1,0))'


def get_potential_f3_account_formula(optimization_details_column_mapping):
    return f'=IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["EXO K Eligible"]}{{row}}=1,{optimization_details_column_mapping["OneDrive K Eligible"]}{{row}}=1),1,0)'
    return f'=IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["EXO K Eligible"]}{{row}}=1,{optimization_details_column_mapping["OneDrive K Eligible"]}{{row}}=1),1,0)'


def get_potential_e1_account_formula(optimization_details_column_mapping):
    return f'=IF(ISNUMBER(SEARCH(" ",{optimization_details_column_mapping["Account Category"]}{{row}}))=FALSE,"",IF(OR(ISNUMBER(SEARCH("EXO",{optimization_details_column_mapping["Account Category"]}{{row}})),ISNUMBER(SEARCH("F3",{optimization_details_column_mapping["Account Category"]}{{row}})),ISNUMBER(SEARCH("E1",{optimization_details_column_mapping["Account Category"]}{{row}})),ISNUMBER(SEARCH("F1",{optimization_details_column_mapping["Account Category"]}{{row}}))),"",IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["EXO P1 Eligible"]}{{row}}=1,{optimization_details_column_mapping["OneDrive P1 Eligible"]}{{row}}=1),1,0)))'


def get_potential_exo_only_account_formula(optimization_details_column_mapping):
    return f'=IF(ISNUMBER(SEARCH(" ",{optimization_details_column_mapping["Account Category"]}{{row}}))=FALSE,"",IF(ISNUMBER(SEARCH("EXO",{optimization_details_column_mapping["Account Category"]}{{row}})),"",IF(AND({optimization_details_column_mapping["M365 AppsEnt Usage"]}{{row}}=0,{optimization_details_column_mapping["Office Web / Mobile Apps Usage"]}{{row}}=0,{optimization_details_column_mapping["Teams Usage"]}{{row}}=0,{optimization_details_column_mapping["OneDrive Usage"]}{{row}}=0,{optimization_details_column_mapping["SharePoint Usage"]}{{row}}=0),1,0)))'


def get_m365appsent_client_activity_formula(optimization_details_column_mapping, o365apps_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.O365APPS}'!{o365apps_column_mapping['User Principal Name']}:{o365apps_column_mapping['User Principal Name']},'{SheetName.O365APPS}'!{o365apps_column_mapping['M365AppsEnt client activity >>']}:{o365apps_column_mapping['M365AppsEnt client activity >>']})"


def get_office_for_the_web_mobile_apps_activity_formula(optimization_details_column_mapping, o365apps_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.O365APPS}'!{o365apps_column_mapping['User Principal Name']}:{o365apps_column_mapping['User Principal Name']},'{SheetName.O365APPS}'!{o365apps_column_mapping['Office for the Web / Mobile Apps activity >>']}:{o365apps_column_mapping['Office for the Web / Mobile Apps activity >>']})"


def get_microsoft_teams_activity_formula(optimization_details_column_mapping, o365apps_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.O365APPS}'!{o365apps_column_mapping['User Principal Name']}:{o365apps_column_mapping['User Principal Name']},'{SheetName.O365APPS}'!{o365apps_column_mapping['Microsoft Teams activity']}:{o365apps_column_mapping['Microsoft Teams activity']})"


def get_exchange_online_formula(optimization_details_column_mapping, exo_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.EXO}'!{exo_column_mapping['User Principal Name']}:{exo_column_mapping['User Principal Name']},'{SheetName.EXO}'!{exo_column_mapping['Exchange Online usage']}:{exo_column_mapping['Exchange Online usage']})"


def get_exo_plan_1_eligible_formula(optimization_details_column_mapping, exo_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.EXO}'!{exo_column_mapping['User Principal Name']}:{exo_column_mapping['User Principal Name']},'{SheetName.EXO}'!{exo_column_mapping['EXO Plan 1 eligible']}:{exo_column_mapping['EXO Plan 1 eligible']})"


def get_exo_kiosk_eligible_formula(optimization_details_column_mapping, exo_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.EXO}'!{exo_column_mapping['User Principal Name']}:{exo_column_mapping['User Principal Name']},'{SheetName.EXO}'!{exo_column_mapping['EXO kiosk eligible']}:{exo_column_mapping['EXO kiosk eligible']})"


def get_onedrive_for_buss_formula(optimization_details_column_mapping, onedrive_column_mapping):
    return f"=IF(XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['User Principal Name']}:{onedrive_column_mapping['User Principal Name']},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['OneDrive for Buss. usage']}:{onedrive_column_mapping['OneDrive for Buss. usage']})=\"\",\"\",XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['User Principal Name']}:{onedrive_column_mapping['User Principal Name']},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['OneDrive for Buss. usage']}:{onedrive_column_mapping['OneDrive for Buss. usage']}))"


def get_onedrive_buss_p1_eligible_formula(optimization_details_column_mapping, onedrive_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['User Principal Name']}:{onedrive_column_mapping['User Principal Name']},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['OneDrive Buss P1 eligible']}:{onedrive_column_mapping['OneDrive Buss P1 eligible']})"


def get_onedrive_buss_kiosk_eligible_formula(optimization_details_column_mapping, onedrive_column_mapping):
    return f"=XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['User Principal Name']}:{onedrive_column_mapping['User Principal Name']},'{SheetName.ONEDRIVE}'!{onedrive_column_mapping['OneDrive Buss Kiosk eligible']}:{onedrive_column_mapping['OneDrive Buss Kiosk eligible']})"


def get_sharepoint_activity_formula(optimization_details_column_mapping, sharepoint_column_mapping):
    return f"=IF(XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.SHAREPOINT}'!{sharepoint_column_mapping['User Principal Name']}:{sharepoint_column_mapping['User Principal Name']},'{SheetName.SHAREPOINT}'!{sharepoint_column_mapping['SharePoint activity']}:{sharepoint_column_mapping['SharePoint activity']})=\"\",\"\",XLOOKUP({optimization_details_column_mapping['User Principal Name']}{{row}},'{SheetName.SHAREPOINT}'!{sharepoint_column_mapping['User Principal Name']}:{sharepoint_column_mapping['User Principal Name']},'{SheetName.SHAREPOINT}'!{sharepoint_column_mapping['SharePoint activity']}:{sharepoint_column_mapping['SharePoint activity']}))"


def get_days_no_365_activity_formula(max_report_refresh_date, optimization_details_column_mapping):
    return f'=IF({optimization_details_column_mapping["Last O365 Usage"]}{{row}}<>"",IF(DATE(LEFT("{max_report_refresh_date.date()}",4),MID("{max_report_refresh_date.date()}",6,2),RIGHT("{max_report_refresh_date.date()}",2))-DATE(RIGHT({optimization_details_column_mapping["Last O365 Usage"]}{{row}},4),MID({optimization_details_column_mapping["Last O365 Usage"]}{{row}},4,2),LEFT({optimization_details_column_mapping["Last O365 Usage"]}{{row}},2))<0,0,DATE(LEFT("{max_report_refresh_date.date()}",4),MID("{max_report_refresh_date.date()}",6,2),RIGHT("{max_report_refresh_date.date()}",2)))-DATE(RIGHT({optimization_details_column_mapping["Last O365 Usage"]}{{row}},4),MID({optimization_details_column_mapping["Last O365 Usage"]}{{row}},4,2),LEFT({optimization_details_column_mapping["Last O365 Usage"]}{{row}},2)),"")'


def get_teams_phone_oppty_formula(
    parameters_column_mapping,
    parameters_row_mapping,
    phone_column_mapping,
    user_principal_name,
):
    return f'=IF({SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameters_row_mapping["Teams Phone usage included"]}="NO","",XLOOKUP("{user_principal_name}",\'{SheetName.PHONE}\'!{phone_column_mapping["User Principal Name"]}:{phone_column_mapping["User Principal Name"]},\'{SheetName.PHONE}\'!{phone_column_mapping["Optimizing oppty"]}:{phone_column_mapping["Optimizing oppty"]},""))'


def get_power_bi_oppty_formula(
    parameters_column_mapping,
    parameters_row_mapping,
    power_bi_column_mapping,
    user_principal_name,
):
    return f'=IF({SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameters_row_mapping["Power BI usage included"]}="NO","",XLOOKUP("{user_principal_name}",\'{SheetName.POWER_BI}\'!{power_bi_column_mapping["User Principal Name"]}:{power_bi_column_mapping["User Principal Name"]},\'{SheetName.POWER_BI}\'!{power_bi_column_mapping["Optimizing oppty"]}:{power_bi_column_mapping["Optimizing oppty"]},""))'


def get_copilot_oppty_formula(
    parameters_column_mapping,
    parameters_row_mapping,
    copilot_column_mapping,
    user_principal_name,
):
    return f'=IF({SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameters_row_mapping["Copilot Phone usage included"]}="NO","",XLOOKUP("{user_principal_name}",\'{SheetName.COPILOT}\'!{copilot_column_mapping["User Principal Name"]}:{copilot_column_mapping["User Principal Name"]},\'{SheetName.COPILOT}\'!{copilot_column_mapping["Optimizing oppty"]}:{copilot_column_mapping["Optimizing oppty"]},""))'


def create_optimization_details_sheet():
    """Retrieve data for EntraIdAccount and associated Individual details."""
    path_to_online_component = paths.ConsolidatedEntraIdAccount.to_online_component
    path_to_o365_active_user = paths.ConsolidatedEntraIdAccount.to_o365_active_user
    path_to_proplus_usage_user = paths.ConsolidatedEntraIdAccount.to_proplus_usage_user
    path_to_mailbox_usage = paths.ConsolidatedEntraIdAccount.to_mailbox_usage
    path_to_onedrive_usage = paths.ConsolidatedEntraIdAccount.to_onedrive_usage

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_online_component,
            path_from_entra_id_to_products,
            path_to_o365_active_user,
            path_to_proplus_usage_user,
            path_to_mailbox_usage,
            path_to_onedrive_usage,
            path_to_o365_activation_user_detail,
        ],
    )

    max_report_refresh_date = get_max_report_refresh_date()

    recently_created_count = 90

    lines = []
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue
        account_category_information = get_account_category_information(assigned_products)
        potential_f3_account = account_category_information in [AccountType.EXO_ONLY, AccountType.F1, AccountType.F3]
        potential_f1_account = account_category_information in [
            AccountType.EXO_ONLY,
            AccountType.F3,
            AccountType.E1,
            AccountType.F1,
        ]
        potential_exo_account = account_category_information == AccountType.EXO_ONLY

        is_activated_on_shared_computer, last_activation_date = get_shared_computer_activation_values(
            entra_id_account,
            'microsoft 365 apps for enterprise',
        )

        # TODO: investigate why certain entra_id_accounts have no created datetime
        if entra_id_account.created_datetime and max_report_refresh_date:
            account_created_days_ago = max((max_report_refresh_date - entra_id_account.created_datetime).days, 0)
        else:
            account_created_days_ago = None

        if entra_id_account.last_interactive_signin and entra_id_account.last_success_non_interactive_signin:
            last_ad_login_date = max(
                entra_id_account.last_interactive_signin,
                entra_id_account.last_success_non_interactive_signin,
            )
        else:
            last_ad_login_date = (
                entra_id_account.last_interactive_signin or entra_id_account.last_success_non_interactive_signin
            )

        if last_ad_login_date is None or max_report_refresh_date is None:
            days_no_sign_in = ''
            entra_id_last_sign_in = 'no sign-ins' if entra_id_account.principal_name else ''
        else:
            days_no_sign_in = max((max_report_refresh_date - last_ad_login_date).days, 0)
            entra_id_last_sign_in = days_to_date_range(days_no_sign_in, upper_bound='1Yr+', uppercase_year=False)

        online_component = first(
            sorted(
                [
                    online_component
                    for online_component in entra_id_account._related[path_to_online_component]
                    if online_component.name == 'exchange online'
                ],
                key=attrgetter('_reliability'),
                reverse=True,
            ),
        )

        if len(entra_id_account._related[path_to_o365_active_user]) == 1:
            related_o365_active_user = first(entra_id_account._related[path_to_o365_active_user])
        else:
            related_o365_active_user = first(
                sorted(
                    [
                        related_user
                        for related_user in entra_id_account._related[path_to_o365_active_user]
                        if related_user.sharepoint_last_activity_date
                    ],
                    key=attrgetter('sharepoint_last_activity_date'),
                    reverse=True,
                ),
            )

        related_proplus_usage_user = entra_id_account._related[path_to_proplus_usage_user]
        if len(related_proplus_usage_user) == 1:
            proplus_usage_user = first(entra_id_account._related[path_to_proplus_usage_user])
        else:
            proplus_usage_user = first(
                sorted(
                    [
                        related_user
                        for related_user in entra_id_account._related[path_to_proplus_usage_user]
                        if related_user.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        related_mailbox_user = entra_id_account._related[path_to_mailbox_usage]
        if len(related_mailbox_user) == 1:
            mailbox_usage = first(entra_id_account._related[path_to_mailbox_usage])
        else:
            mailbox_usage = first(
                sorted(
                    [
                        related_user
                        for related_user in entra_id_account._related[path_to_mailbox_usage]
                        if related_user.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        related_onedrive_usage = entra_id_account._related[path_to_onedrive_usage]
        if len(related_onedrive_usage) == 1:
            onedrive_usage = first(entra_id_account._related[path_to_onedrive_usage])
        else:
            onedrive_usage = first(
                sorted(
                    [
                        related_usage
                        for related_usage in entra_id_account._related[path_to_onedrive_usage]
                        if related_usage.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        sharepoint_lastdate = (
            base_validators.parse_datetime(
                related_o365_active_user.sharepoint_last_activity_date,
                formats_to_try=DATE_TIME_FORMATS,
            )
            if getattr(related_o365_active_user, 'sharepoint_last_activity_date', None)
            else None
        )
        apps_lastdate = (
            base_validators.parse_datetime(proplus_usage_user.last_activity_date, formats_to_try=DATE_TIME_FORMATS)
            if getattr(proplus_usage_user, 'last_activity_date', None)
            else None
        )

        if apps_lastdate and is_activated_on_shared_computer and last_activation_date > apps_lastdate:
            apps_lastdate = last_activation_date

        exo_lastdate = (
            base_validators.parse_datetime(mailbox_usage.last_activity_date, formats_to_try=DATE_TIME_FORMATS)
            if getattr(mailbox_usage, 'last_activity_date', None)
            else None
        )
        onedrive_lastdate = (
            base_validators.parse_datetime(onedrive_usage.last_activity_date, formats_to_try=DATE_TIME_FORMATS)
            if getattr(onedrive_usage, 'last_activity_date', None)
            else None
        )

        valid_dates = [date for date in [sharepoint_lastdate, apps_lastdate, exo_lastdate, onedrive_lastdate] if date]
        last_activity_date = max(valid_dates, default='')

        potential_non_user = ''
        if (
            entra_id_account.principal_name
            and entra_id_account.display_name
            and (
                ' ' not in entra_id_account.display_name
                or any(search_text in entra_id_account.display_name for search_text in ACCOUNT_SEARCH_LIST)
            )
        ):
            potential_non_user = 'Yes'

        lines.append(
            [
                ReportGroup(
                    'Account Information',
                    ReportField('Display name', value=entra_id_account.display_name),
                    ReportField('User Principal Name', value=entra_id_account.principal_name),
                    ReportField(
                        'First Name',
                        value=(individual.first_name.capitalize() if individual and individual.first_name else ''),
                    ),
                    ReportField(
                        'Last Name',
                        value=(individual.last_name.capitalize() if individual and individual.last_name else ''),
                    ),
                    ReportField(
                        'Job Title',
                        value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                    ),
                    ReportField(
                        'Department',
                        value=(individual.department.capitalize() if individual and individual.department else ''),
                    ),
                    ReportField(
                        'Usage Location',
                        value=(
                            individual.country_region.capitalize() if individual and individual.country_region else ''
                        ),
                    ),
                    ReportField('Account Type', value=''),
                    ReportField(
                        'Potential Non-User',
                        value=potential_non_user,
                    ),
                    ReportField(
                        'Mailbox Type',
                        value=online_component.recipient_type
                        if online_component and online_component.recipient_type
                        else None,
                    ),
                ),
                ReportGroup(
                    'Optimization Information',
                    ReportField(
                        'Account Category',
                        value=get_account_category_formula(
                            account_category_information,
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        ),
                    ),
                    ReportField(
                        'Optimization Family',
                        value=get_opportunity_family_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Optimization Details',
                        value=get_optimization_category_name_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Advice',
                        value=get_next_step_advice_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Probability',
                        value=get_probability_category_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Current License Group',
                        value=get_active_license_product_names(assigned_products),
                    ),
                    ReportField(
                        'Optimized License Group',
                        value=get_optimized_license_group_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Current Cost',
                        value=get_current_cost_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                        ),
                    ),
                    ReportField(
                        'Optimized Cost',
                        value=get_optimized_cost_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                        ),
                    ),
                    ReportField(
                        'Monthly Savings',
                        value=get_savings_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                ),
                ReportGroup(
                    'Usage Information',
                    ReportField(
                        'Potential E1',
                        value=get_potential_e1_account_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS])
                        if not potential_f1_account
                        else '',
                    ),
                    ReportField(
                        'Potential F3',
                        value=get_potential_f3_account_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS])
                        if not potential_f3_account
                        else '',
                    ),
                    ReportField(
                        'Potential EXO-only',
                        value=get_potential_exo_only_account_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS])
                        if not potential_exo_account
                        else '',
                    ),
                    ReportField(
                        'Potential non-O365',
                        value=get_potential_non_o365_account_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'M365 AppsEnt Usage',
                        value=get_m365appsent_client_activity_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.O365APPS],
                        ),
                    ),
                    ReportField(
                        'Office Web / Mobile Apps Usage',
                        value=get_office_for_the_web_mobile_apps_activity_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.O365APPS],
                        ),
                    ),
                    ReportField(
                        'Teams Usage',
                        value=get_microsoft_teams_activity_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.O365APPS],
                        ),
                    ),
                    ReportField(
                        'EXO Usage',
                        value=get_exchange_online_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.EXO],
                        ),
                    ),
                    ReportField(
                        'EXO P1 Eligible',
                        value=get_exo_plan_1_eligible_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.EXO],
                        ),
                    ),
                    ReportField(
                        'EXO K Eligible',
                        value=get_exo_kiosk_eligible_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.EXO],
                        ),
                    ),
                    ReportField(
                        'OneDrive Usage',
                        value=get_onedrive_for_buss_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        ),
                    ),
                    ReportField(
                        'OneDrive P1 Eligible',
                        value=get_onedrive_buss_p1_eligible_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        ),
                    ),
                    ReportField(
                        'OneDrive K Eligible',
                        value=get_onedrive_buss_kiosk_eligible_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        ),
                    ),
                    ReportField(
                        'SharePoint Usage',
                        value=get_sharepoint_activity_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.SHAREPOINT],
                        ),
                    ),
                    ReportField(
                        'Account Created On',
                        value=entra_id_account.created_datetime.strftime('%d/%m/%Y')
                        if entra_id_account.created_datetime
                        else None,
                    ),
                    ReportField(
                        'Days Since Creation',
                        value=account_created_days_ago,
                    ),
                    ReportField(
                        'Last Entra Login Date',
                        value=last_ad_login_date.strftime('%d/%m/%Y') if last_ad_login_date else None,
                    ),
                    ReportField('Days Since Login', value=days_no_sign_in),
                    ReportField(
                        'Last O365 Usage',
                        value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                    ),
                    ReportField(
                        'Days Since Usage',
                        value=get_days_no_365_activity_formula(
                            max_report_refresh_date,
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        ),
                    ),
                ),
                ReportGroup(
                    'Opportunity Information',
                    ReportField(
                        'Created < 90 Days',
                        value=get_recently_created_formula(
                            recently_created_count,
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        ),
                    ),
                    ReportField('Disabled', value=convert_boolean(entra_id_account.block_credential)),
                    ReportField(
                        'O365 Usage',
                        value=get_365_inactivity_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField('Last Entra Login', value=entra_id_last_sign_in),
                    ReportField(
                        'O365 Downgrade',
                        value=get_potential_downgrade_oppty_formula(COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS]),
                    ),
                    ReportField(
                        'Phone',
                        value=get_teams_phone_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.PARAMETERS],
                            ROW_MAPPINGS[SheetName.PARAMETERS],
                            COLUMN_MAPPINGS[SheetName.PHONE],
                            entra_id_account.principal_name,
                        )
                        if entra_id_account.principal_name
                        else '',
                    ),
                    ReportField(
                        'PBI',
                        value=get_power_bi_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.PARAMETERS],
                            ROW_MAPPINGS[SheetName.PARAMETERS],
                            COLUMN_MAPPINGS[SheetName.POWER_BI],
                            entra_id_account.principal_name,
                        )
                        if entra_id_account.principal_name
                        else '',
                    ),
                    ReportField(
                        'Visio',
                        value=get_visio_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.VISIO],
                        ),
                    ),
                    ReportField(
                        'Project',
                        value=get_project_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.PROJECT],
                        ),
                    ),
                    ReportField(
                        'M365 Copilot',
                        value=get_copilot_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.PARAMETERS],
                            ROW_MAPPINGS[SheetName.PARAMETERS],
                            COLUMN_MAPPINGS[SheetName.COPILOT],
                            entra_id_account.principal_name,
                        )
                        if entra_id_account.principal_name
                        else '',
                    ),
                    ReportField(
                        'Duplicate Licensing',
                        value=get_double_licensed_oppty_formula(
                            COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                            COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                        ),
                    ),
                    ReportField('Remarks', value=''),
                ),
            ],
        )

    # Define the header for the report
    header = [
        ReportGroup(
            'Account Information',
            ReportField('Display name'),
            ReportField('User Principal Name'),
            ReportField('First Name'),
            ReportField('Last Name'),
            ReportField('Job Title'),
            ReportField('Department'),
            ReportField('Usage Location'),
            ReportField('Account Type'),
            ReportField('Potential Non-User'),
            ReportField('Mailbox Type'),
        ),
        ReportField(''),
        ReportGroup(
            'Optimization Information',
            ReportField('Account Category'),
            ReportField('Optimization Family'),
            ReportField('Optimization Details'),
            ReportField('Advice'),
            ReportField('Probability'),
            ReportField(' '),
            ReportField('Current License Group'),
            ReportField('Optimized License Group'),
            ReportField('Current Cost'),
            ReportField('Optimized Cost'),
            ReportField('Monthly Savings'),
        ),
        ReportField('  '),
        ReportGroup(
            'Usage Information',
            ReportField('Potential E1'),
            ReportField('Potential F3'),
            ReportField('Potential EXO-only'),
            ReportField('Potential non-O365'),
            ReportField('   '),
            ReportField('M365 AppsEnt Usage'),
            ReportField('Office Web / Mobile Apps Usage'),
            ReportField('Teams Usage'),
            ReportField('    '),
            ReportField('EXO Usage'),
            ReportField('EXO P1 Eligible'),
            ReportField('EXO K Eligible'),
            ReportField('     '),
            ReportField('OneDrive Usage'),
            ReportField('OneDrive P1 Eligible'),
            ReportField('OneDrive K Eligible'),
            ReportField('      '),
            ReportField('SharePoint Usage'),
            ReportField('       '),
            ReportField('Account Created On'),
            ReportField('Days Since Creation'),
            ReportField('        '),
            ReportField('Last Entra Login Date'),
            ReportField('Days Since Login'),
            ReportField('         '),
            ReportField('Last O365 Usage'),
            ReportField('Days Since Usage'),
        ),
        ReportField('          '),
        ReportGroup(
            'Opportunity Information',
            ReportField('Created < 90 Days'),
            ReportField('Disabled'),
            ReportField('O365 Usage'),
            ReportField('Last Entra Login'),
            ReportField('O365 Downgrade'),
            ReportField('Phone'),
            ReportField('PBI'),
            ReportField('Visio'),
            ReportField('Project'),
            ReportField('M365 Copilot'),
            ReportField('Duplicate Licensing'),
            ReportField('Remarks'),
        ),
    ]

    column_groups = [
        [('Account Information', 'First Name'), ('Account Information', 'Mailbox Type')],
        [('Optimization Information', 'Current License Group'), ('Optimization Information', 'Monthly Savings')],
        [('Usage Information', 'Potential E1'), ('Usage Information', 'Potential non-O365')],
        [('Usage Information', 'M365 AppsEnt Usage'), ('Usage Information', 'SharePoint Usage')],
        [('Usage Information', 'Days Since Creation'), ('Usage Information', 'Days Since Creation')],
        [('Usage Information', 'Days Since Usage'), ('Usage Information', 'Days Since Usage')],
        [('Opportunity Information', 'Created < 90 Days'), ('Opportunity Information', 'Remarks')],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_account_type_formula(o365apps_column_mapping, optimization_details_column_mapping):
    return f'=IF({o365apps_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({o365apps_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def all_attributes_are_no(proplus_usage_user, *fields):
    """Check if all given fields on the model have the value 'No'."""
    if {'No'}.issuperset({getattr(proplus_usage_user, field) for field in fields}):
        return 0
    else:
        return 1


def get_m365appsent_client_activity_usage_tab_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(
        proplus_usage_user,
        'excel_mac',
        'excel_windows',
        'onenote_mac',
        'onenote_windows',
        'outlook_mac',
        'outlook_windows',
        'powerpoint_mac',
        'powerpoint_windows',
        'word_mac',
        'word_windows',
    )
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", IF(AND({activity}=0, {o365apps_column_mapping["Activated on Shared Computer"]}{{row}}=0), 0, 1))'


def get_outlook_1_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'outlook_mac', 'outlook_windows')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_word_1_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'word_mac', 'word_windows')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_excel_1_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'excel_mac', 'excel_windows')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_powerpoint_1_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'powerpoint_mac', 'powerpoint_windows')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_onenote_1_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'onenote_mac', 'onenote_windows')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_o365_usage_office_for_the_web_mobile_apps_activity_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(
        proplus_usage_user,
        'excel_mobile',
        'excel_web',
        'onenote_mobile',
        'onenote_web',
        'powerpoint_mobile',
        'powerpoint_web',
        'word_mobile',
        'word_web',
    )

    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_word_2_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'word_mobile', 'word_web')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_excel_2_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'excel_mobile', 'excel_web')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_powerpoint_2_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'powerpoint_mobile', 'powerpoint_web')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_onenote_2_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'onenote_mobile', 'onenote_web')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_o365_usage_microsoft_teams_activity_formula(proplus_usage_user, o365apps_column_mapping):
    activity = all_attributes_are_no(proplus_usage_user, 'teams')
    return f'=IF({o365apps_column_mapping["365 Productivity Suite"]}{{row}}="", "", {activity})'


def get_last_activity_date_formula(last_activity_date, o365apps_column_mapping):
    return f'=IF({o365apps_column_mapping["User Principal Name"]}{{row}}="","",IF("{last_activity_date}"="", "", "{last_activity_date}"))'


def get_shared_computer_activation_values(
    entra_id_account: infrastructure.ConsolidatedEntraIdAccount,
    software_name: str,
) -> tuple[bool | None, datetime | None]:
    path_to_usage = paths.ConsolidatedEntraIdAccount.to_usage
    path_to_software_component_name = paths.ConsolidatedEntraIdAccount.to_software_component_name

    is_activated_on_shared_computer = None
    last_activation_date = None

    # It's allowed to not exist, but if it exists there should be only one
    with suppress(ObjectDoesNotExist):
        shared_computer_activation_usage = db.get_one_related(
            entra_id_account,
            path_to_usage,
            name='shared computer activation',
            **{
                path_to_software_component_name: software_name,
            },
        )

        is_activated_on_shared_computer = shared_computer_activation_usage.shared_computer_activation
        if shared_computer_activation_usage.last_activation_date is not None:
            last_activation_date = shared_computer_activation_usage.last_activation_date

    return is_activated_on_shared_computer, last_activation_date


def create_o365_apps_sheet():
    lines = []

    path_to_proplus_usage_user = paths.ConsolidatedEntraIdAccount.to_proplus_usage_user

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_from_entra_id_to_products,
            path_to_individual,
            path_to_proplus_usage_user,
            path_to_o365_activation_user_detail,
        ],
    )
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)
        proplus_usage_user = first(entra_id_account._related[path_to_proplus_usage_user])
        o365_activation_user_detail = first(entra_id_account._related[path_to_o365_activation_user_detail])
        report_refresh_date = None
        if o365_activation_user_detail:
            report_refresh_date = transform_date(
                o365_activation_user_detail.report_refresh_date,
                None,
                'report_refresh_date',
            )['report_refresh_date']

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue

        last_activity_date = (
            base_validators.parse_datetime(
                proplus_usage_user.last_activity_date,
                formats_to_try=DATE_TIME_FORMATS,
            )
            if getattr(proplus_usage_user, 'last_activity_date', None)
            else None
        )

        is_activated_on_shared_computer, last_activation_date = get_shared_computer_activation_values(
            entra_id_account,
            'microsoft 365 apps for enterprise',
        )

        if last_activation_date and report_refresh_date:
            if (report_refresh_date - last_activation_date).days <= 180 and is_activated_on_shared_computer:
                shared_computer_activation_used = 1
            else:
                shared_computer_activation_used = 0
        else:
            shared_computer_activation_used = None

        account_category_information = get_account_category_information(assigned_products)

        if last_activity_date and shared_computer_activation_used and last_activation_date > last_activity_date:
            last_activity_date = last_activation_date
        elif not last_activity_date and shared_computer_activation_used:
            last_activity_date = last_activation_date

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    '365 Productivity Suite',
                    value=account_category_information,
                ),
                ReportField(
                    'M365AppsEnt client activity >>',
                    value=get_m365appsent_client_activity_usage_tab_formula(
                        proplus_usage_user,
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                    )
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Outlook 1',
                    value=get_outlook_1_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Word 1',
                    value=get_word_1_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Excel 1',
                    value=get_excel_1_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'PowerPoint 1',
                    value=get_powerpoint_1_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'OneNote 1',
                    value=get_onenote_1_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Activated on Shared Computer',
                    value=shared_computer_activation_used,
                ),
                ReportField(
                    'Office for the Web / Mobile Apps activity >>',
                    value=get_o365_usage_office_for_the_web_mobile_apps_activity_formula(
                        proplus_usage_user,
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                    )
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Word 2',
                    value=get_word_2_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Excel 2',
                    value=get_excel_2_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'PowerPoint 2',
                    value=get_powerpoint_2_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'OneNote 2',
                    value=get_onenote_2_formula(proplus_usage_user, COLUMN_MAPPINGS[SheetName.O365APPS])
                    if proplus_usage_user
                    else None,
                ),
                ReportField(
                    'Microsoft Teams activity',
                    value=None
                    if not proplus_usage_user
                    else get_o365_usage_microsoft_teams_activity_formula(
                        proplus_usage_user,
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                    )
                    if proplus_usage_user.teams
                    else '0',
                ),
                ReportField(
                    'Last activity date',
                    value=get_last_activity_date_formula(
                        last_activity_date.strftime('%d/%m/%Y'),
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                    )
                    if last_activity_date
                    else 'not in report',
                ),
                ReportField(
                    'Last activation date',
                    value=last_activation_date.strftime('%d/%m/%Y') if last_activation_date else None,
                ),
                ReportField(
                    '# of days since last activation',
                    value=report_refresh_date - last_activation_date
                    if report_refresh_date is not None and last_activation_date is not None
                    else None,
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('365 Productivity Suite'),
        ReportField(''),
        ReportField('M365AppsEnt client activity >>'),
        ReportField('Outlook 1'),
        ReportField('Word 1'),
        ReportField('Excel 1'),
        ReportField('PowerPoint 1'),
        ReportField('OneNote 1'),
        ReportField('Activated on Shared Computer'),
        ReportField(' '),
        ReportField('Office for the Web / Mobile Apps activity >>'),
        ReportField('Word 2'),
        ReportField('Excel 2'),
        ReportField('PowerPoint 2'),
        ReportField('OneNote 2'),
        ReportField('  '),
        ReportField('Microsoft Teams activity'),
        ReportField('   '),
        ReportField('Last activity date'),
        ReportField('    '),
        ReportField('Last activation date'),
        ReportField('# of days since last activation'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
        [('Outlook 1',), ('OneNote 1',)],
        [('Word 2',), ('OneNote 2',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_exo_account_type_formula(exo_column_mapping, optimization_details_column_mapping):
    return f'=IF({exo_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def get_exchange_online_plan_formula(exo_column_mapping, optimization_details_column_mapping):
    return f'=IF(ISNUMBER(SEARCH("365E5",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_2}",IF(ISNUMBER(SEARCH("365E3",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_2}",IF(ISNUMBER(SEARCH("EXOP2",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_2}",IF(ISNUMBER(SEARCH("365E1",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_1}",IF(ISNUMBER(SEARCH("EXOP1",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_1}",IF(ISNUMBER(SEARCH("365F3",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_KIOSK}",IF(ISNUMBER(SEARCH("EXOKiosk",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]}))),"{ExchangeOnlinePlan.EXCHANGE_ONLINE_KIOSK}","")))))))'


def get_max_mailbox_storage_formula(exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_2}",100,IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="{ExchangeOnlinePlan.EXCHANGE_ONLINE_PLAN_1}",50,IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="{ExchangeOnlinePlan.EXCHANGE_ONLINE_KIOSK}",2,"-"))))'


def get_current_mailbox_storage_usage_gb_formula(current_storage_usage_gb, exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="-","-",{current_storage_usage_gb}))'


def get_current_mailbox_storage_usage_percentage_formula(exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="-","-",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}="not in report","not in report",{exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}/{exo_column_mapping["Max mailbox storage (GB)"]}{{row}})))'


def get_exo_p1_storage_usage_fictive_formula(
    exo_column_mapping,
    parameters_column_mapping,
    parameter_row_mapping,
):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="-","-",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}="not in report","not in report",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="{ExchangeOnlinePlan.EXCHANGE_ONLINE_KIOSK}","",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}/50>{SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameter_row_mapping["Maximum storage % threshold for downgrade (EXO tab)"]},"not eligible",{exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}/50)))))'


def get_exo_k_storage_usage_fictive_formula(exo_column_mapping, parameters_column_mapping, parameter_row_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="-","-",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}="not in report","not in report",IF(OR({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}/2>{SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameter_row_mapping["Maximum storage % threshold for downgrade (EXO tab)"]},{exo_column_mapping["Outlook Client used?"]}{{row}}=1),"not eligible",{exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}/2))))'


def get_outlook_client_used_formula(exo_column_mapping, o365apps_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",XLOOKUP({exo_column_mapping["User Principal Name"]}{{row}},\'{SheetName.O365APPS}\'!{o365apps_column_mapping["User Principal Name"]}:{o365apps_column_mapping["User Principal Name"]},\'{SheetName.O365APPS}\'!{o365apps_column_mapping["Outlook 1"]}:{o365apps_column_mapping["Outlook 1"]}))'


def get_exo_last_activity_date_formula(last_activity_date, exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}="not in report","not in report",IF({exo_column_mapping["User Principal Name"]}{{row}}<>"",IF("{last_activity_date}"="","","{last_activity_date}"),"not in report")))'


def get_exo_exchange_online_usage_formula(exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}="not in report",0,IF({exo_column_mapping["Current mailbox storage usage (GB)"]}{{row}}=0,0,1)))'


def get_exo_exo_plan_1_eligible_formula(exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online usage"]}{{row}}=0,1,IF({exo_column_mapping["EXO P1 storage usage (%) -fictive"]}{{row}}<>"not eligible",1,0)))'


def get_exo_exo_kiosk_eligible_formula(exo_column_mapping):
    return f'=IF({exo_column_mapping["Exchange Online Plan"]}{{row}}="","",IF({exo_column_mapping["Exchange Online usage"]}{{row}}=0,1,IF({exo_column_mapping["EXO K storage usage (%) - fictive"]}{{row}}<>"not eligible",1,0)))'


def create_exo_sheet():
    lines = []

    path_to_mailbox_usage = paths.ConsolidatedEntraIdAccount.to_mailbox_usage
    path_to_online_component = paths.ConsolidatedEntraIdAccount.to_online_component

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_mailbox_usage,
            path_to_online_component,
            path_from_entra_id_to_products,
        ],
    )

    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)
        related_mailbox_usage = entra_id_account._related[path_to_mailbox_usage]
        if len(related_mailbox_usage) == 1:
            mailbox_usage = first(entra_id_account._related[path_to_mailbox_usage])
        else:
            mailbox_usage = first(
                sorted(
                    [
                        related_usage
                        for related_usage in entra_id_account._related[path_to_mailbox_usage]
                        if related_usage.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        online_component = first(
            sorted(
                [
                    online_component
                    for online_component in entra_id_account._related[path_to_online_component]
                    if online_component.name == 'exchange online'
                ],
                key=attrgetter('_reliability'),
                reverse=True,
            ),
        )

        if not active_license_exists(entra_id_account._related[path_from_entra_id_to_products]):
            continue

        current_storage_usage_gb = (
            online_component.used_storage_bytes / 1_000_000_000
            if getattr(online_component, 'used_storage_bytes', None)
            else None
        )

        last_activity_date = (
            base_validators.parse_datetime(mailbox_usage.last_activity_date, formats_to_try=DATE_TIME_FORMATS).strftime(
                '%d/%m/%Y',
            )
            if getattr(mailbox_usage, 'last_activity_date', None)
            else ''
        )

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_exo_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.EXO],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'Mailbox type',
                    value=online_component.recipient_type if online_component else None,
                ),
                ReportField(
                    'Exchange Online Plan',
                    value=get_exchange_online_plan_formula(
                        COLUMN_MAPPINGS[SheetName.EXO],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'Max mailbox storage (GB)',
                    value=get_max_mailbox_storage_formula(COLUMN_MAPPINGS[SheetName.EXO]),
                ),
                ReportField(
                    'Current mailbox storage usage (GB)',
                    value=get_current_mailbox_storage_usage_gb_formula(
                        current_storage_usage_gb,
                        COLUMN_MAPPINGS[SheetName.EXO],
                    )
                    if current_storage_usage_gb is not None
                    else 'not in report',
                    num_format=NumFormat.TWO_DECIMALS,
                ),
                ReportField(
                    'Current mailbox storage usage (%)',
                    value=get_current_mailbox_storage_usage_percentage_formula(COLUMN_MAPPINGS[SheetName.EXO]),
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(
                    'EXO P1 storage usage (%) -fictive',
                    value=get_exo_p1_storage_usage_fictive_formula(
                        COLUMN_MAPPINGS[SheetName.EXO],
                        COLUMN_MAPPINGS[SheetName.PARAMETERS],
                        ROW_MAPPINGS[SheetName.PARAMETERS],
                    ),
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(
                    'EXO K storage usage (%) - fictive',
                    value=get_exo_k_storage_usage_fictive_formula(
                        COLUMN_MAPPINGS[SheetName.EXO],
                        COLUMN_MAPPINGS[SheetName.PARAMETERS],
                        ROW_MAPPINGS[SheetName.PARAMETERS],
                    ),
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(
                    'Outlook Client used?',
                    value=get_outlook_client_used_formula(
                        COLUMN_MAPPINGS[SheetName.EXO],
                        COLUMN_MAPPINGS[SheetName.O365APPS],
                    ),
                ),
                ReportField(
                    'Last activity date',
                    value=get_exo_last_activity_date_formula(
                        last_activity_date,
                        COLUMN_MAPPINGS[SheetName.EXO],
                    ),
                ),
                ReportField(
                    'Exchange Online usage',
                    value=get_exo_exchange_online_usage_formula(COLUMN_MAPPINGS[SheetName.EXO]),
                ),
                ReportField(
                    'EXO Plan 1 eligible',
                    value=get_exo_exo_plan_1_eligible_formula(COLUMN_MAPPINGS[SheetName.EXO]),
                ),
                ReportField(
                    'EXO kiosk eligible',
                    value=get_exo_exo_kiosk_eligible_formula(COLUMN_MAPPINGS[SheetName.EXO]),
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('Mailbox type'),
        ReportField('Exchange Online Plan'),
        ReportField('Max mailbox storage (GB)'),
        ReportField('Current mailbox storage usage (GB)'),
        ReportField('Current mailbox storage usage (%)'),
        ReportField('EXO P1 storage usage (%) -fictive'),
        ReportField('EXO K storage usage (%) - fictive'),
        ReportField('Outlook Client used?'),
        ReportField(''),
        ReportField('Last activity date'),
        ReportField(' '),
        ReportField('Exchange Online usage'),
        ReportField('EXO Plan 1 eligible'),
        ReportField('EXO kiosk eligible'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_onedrive_account_type_formula(onedrive_column_mapping, optimization_details_column_mapping):
    return f'=IF({onedrive_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({onedrive_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def get_onedrive_buss_p1_storage_usage_fictive_formula(
    onedrive_column_mapping,
    parameters_column_mapping,
    parameters_row_mapping,
):
    return f'=IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="","",IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="-","-",IF({onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}="not in report","not in report",IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="{OneDriveBusinessPlan.ONEDRIVE_BUSS_KIOSK}","",IF({onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}/1000>{SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameters_row_mapping["Maximum storage % threshold for downgrade (OneDrive tab)"]},"not eligible",{onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}/1000)))))'


def get_onedrive_b_kiosk_storage_usage_fictive_formula(
    onedrive_column_mapping,
    parameters_column_mapping,
    parameters_row_mapping,
):
    return f'=IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="","",IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="-","-",IF({onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}="not in report","not in report",IF({onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}/2>{SheetName.PARAMETERS}!${parameters_column_mapping["Parameter value"]}${parameters_row_mapping["Maximum storage % threshold for downgrade (OneDrive tab)"]},"not eligible",{onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}/2))))'


def get_onedrive_last_activity_date_formula(last_activity_date, onedrive_column_mapping):
    return f'=IF({onedrive_column_mapping["User Principal Name"]}{{row}}="","",IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="-","-",IF({onedrive_column_mapping["Current OneDrive storage usage (GB)"]}{{row}}="not in report","not in report",IF({onedrive_column_mapping["User Principal Name"]}{{row}}<>"",IF("{last_activity_date}"="","","{last_activity_date}"),"not in report"))))'


def get_onedrive_onedrive_buss_p1_eligible_formula(onedrive_column_mapping):
    return f'=IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="","",IF({onedrive_column_mapping["OneDrive for Buss. usage"]}{{row}}=0,1,IF({onedrive_column_mapping["OneDrive Buss P1 storage usage (%) -fictive"]}{{row}}<>"not eligible",1,0)))'


def get_onedrive_onedrive_buss_kiosk_eligible_formula(onedrive_column_mapping):
    return f'=IF({onedrive_column_mapping["OneDrive for Business Plan"]}{{row}}="","",IF({onedrive_column_mapping["OneDrive for Buss. usage"]}{{row}}=0,1,IF({onedrive_column_mapping["OneDrive B Kiosk storage usage (%) -fictive"]}{{row}}<>"not eligible",1,0)))'


def create_onedrive_sheet():
    path_to_onedrive_usage = paths.ConsolidatedEntraIdAccount.to_onedrive_usage
    path_to_online_component = paths.ConsolidatedEntraIdAccount.to_online_component

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_onedrive_usage,
            path_to_online_component,
            path_from_entra_id_to_products,
        ],
    )

    lines = []
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)
        related_onedrive_usage = entra_id_account._related[path_to_onedrive_usage]
        if len(related_onedrive_usage) == 1:
            onedrive_usage = first(
                related_onedrive_usage,
            )
        else:
            onedrive_usage = first(
                sorted(
                    [
                        related_usage
                        for related_usage in entra_id_account._related[path_to_onedrive_usage]
                        if related_usage.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue

        one_drive_business_plan = None
        max_file_storage_gb = '-'
        for product in assigned_products:
            if (
                ('365E5' in product.name)
                or ('365E3' in product.name)
                or ('OneDriveP2' in product.name)
                or ('SPPlan2' in product.name)
            ):
                one_drive_business_plan = OneDriveBusinessPlan.ONEDRIVE_BUSS_PLAN_2
                max_file_storage_gb = 5000
            elif (
                ('365E1' in product.name)
                or ('M365AppsEnt' in product.name)
                or ('OneDriveP1' in product.name)
                or ('SPPlan1' in product.name)
            ):
                one_drive_business_plan = OneDriveBusinessPlan.ONEDRIVE_BUSS_PLAN_1
                max_file_storage_gb = 1000
            elif ('365F' in product.name) or ('EXOKiosk' in product.name):
                one_drive_business_plan = OneDriveBusinessPlan.ONEDRIVE_BUSS_KIOSK
                max_file_storage_gb = 2

        online_component = first(
            sorted(
                [
                    online_component
                    for online_component in entra_id_account._related[path_to_online_component]
                    if online_component.name == 'onedrive'
                ],
                key=attrgetter('_reliability'),
                reverse=True,
            ),
        )

        if one_drive_business_plan is None:
            current_onedrive_storage_usage_gb = ''
            current_file_storage_usage_percent = ''
            onedrive_for_buss_usage = ''
        elif not online_component:
            current_onedrive_storage_usage_gb = 'not in report'
            current_file_storage_usage_percent = 'not in report'
            onedrive_for_buss_usage = 0
        else:
            current_onedrive_storage_usage_gb = online_component.used_storage_bytes / 1_000_000_000
            current_file_storage_usage_percent = f'{(current_onedrive_storage_usage_gb / max_file_storage_gb):.2%}'
            onedrive_for_buss_usage = 0 if online_component.used_storage_bytes == 0 else 1

        last_activity_date = (
            base_validators.parse_datetime(
                onedrive_usage.last_activity_date,
                formats_to_try=DATE_TIME_FORMATS,
            ).strftime('%d/%m/%Y')
            if onedrive_usage and onedrive_usage.last_activity_date is not None
            else ''
        )

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_onedrive_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField('OneDrive for Business Plan', value=one_drive_business_plan or ''),
                ReportField('max file storage (GB)', value=max_file_storage_gb),
                ReportField(
                    'Current OneDrive storage usage (GB)',
                    value=current_onedrive_storage_usage_gb,
                    num_format=NumFormat.TWO_DECIMALS,
                ),
                ReportField(
                    'Current file storage usage (%)',
                    value=current_file_storage_usage_percent,
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(
                    'OneDrive Buss P1 storage usage (%) -fictive',
                    value=get_onedrive_buss_p1_storage_usage_fictive_formula(
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        COLUMN_MAPPINGS[SheetName.PARAMETERS],
                        ROW_MAPPINGS[SheetName.PARAMETERS],
                    ),
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(
                    'OneDrive B Kiosk storage usage (%) -fictive',
                    value=get_onedrive_b_kiosk_storage_usage_fictive_formula(
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                        COLUMN_MAPPINGS[SheetName.PARAMETERS],
                        ROW_MAPPINGS[SheetName.PARAMETERS],
                    ),
                    num_format=NumFormat.PERCENTAGE,
                ),
                ReportField(''),
                ReportField(
                    'Last activity date',
                    value=get_onedrive_last_activity_date_formula(
                        last_activity_date,
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                    ),
                ),
                ReportField('OneDrive for Buss. usage', value=onedrive_for_buss_usage),
                ReportField(
                    'OneDrive Buss P1 eligible',
                    value=get_onedrive_onedrive_buss_p1_eligible_formula(
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                    ),
                ),
                ReportField(
                    'OneDrive Buss Kiosk eligible',
                    value=get_onedrive_onedrive_buss_kiosk_eligible_formula(
                        COLUMN_MAPPINGS[SheetName.ONEDRIVE],
                    ),
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('OneDrive for Business Plan'),
        ReportField('max file storage (GB)'),
        ReportField('Current OneDrive storage usage (GB)'),
        ReportField('Current file storage usage (%)'),
        ReportField('OneDrive Buss P1 storage usage (%) -fictive'),
        ReportField('OneDrive B Kiosk storage usage (%) -fictive'),
        ReportField(''),
        ReportField('Last activity date'),
        ReportField(' '),
        ReportField('OneDrive for Buss. usage'),
        ReportField('OneDrive Buss P1 eligible'),
        ReportField('OneDrive Buss Kiosk eligible'),
    ]

    return {'header': header, 'data': lines}


# %%
def get_sharepoint_account_type_formula(sharepoint_column_mapping, optimization_details_column_mapping):
    return f'=IF({sharepoint_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({sharepoint_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def get_sharepoint_online_licensed_formula(sharepoint_column_mapping, optimization_details_column_mapping):
    return f"=IF({sharepoint_column_mapping['User Principal Name']}{{row}}=\"\",\"\",IF(OR(ISNUMBER(SEARCH(\"{AccountType.E5}\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Account Category']}:{optimization_details_column_mapping['Account Category']}))),ISNUMBER(SEARCH(\"{AccountType.E3}\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Account Category']}:{optimization_details_column_mapping['Account Category']}))),ISNUMBER(SEARCH(\"{AccountType.E1}\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Account Category']}:{optimization_details_column_mapping['Account Category']}))),ISNUMBER(SEARCH(\"{AccountType.F3}\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Account Category']}:{optimization_details_column_mapping['Account Category']}))),ISNUMBER(SEARCH(\"{AccountType.F1}\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Account Category']}:{optimization_details_column_mapping['Account Category']}))),ISNUMBER(SEARCH(\"SPP\",XLOOKUP({sharepoint_column_mapping['User Principal Name']}{{row}},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['User Principal Name']}:{optimization_details_column_mapping['User Principal Name']},'{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Current License Group']}:{optimization_details_column_mapping['Current License Group']})))),1,0))"


def get_sharepoint_sharepoint_activity_formula(sharepoint_column_mapping):
    return f'=IF({sharepoint_column_mapping["SharePoint Online licensed"]}{{row}}="","",IF(OR({sharepoint_column_mapping["Last activity date"]}{{row}}="",{sharepoint_column_mapping["Last activity date"]}{{row}}="not in report"),0,1))'


def create_sharepoint_sheet():
    lines = []

    path_to_online_component = paths.ConsolidatedEntraIdAccount.to_online_component
    path_to_microsoft_user = paths.ConsolidatedEntraIdAccount.to_microsoft_user
    path_to_o365_active_user = paths.ConsolidatedEntraIdAccount.to_o365_active_user

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_microsoft_user,
            path_to_o365_active_user,
            path_to_online_component,
            path_from_entra_id_to_products,
        ],
    )

    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)
        related_o365_active_user = first(entra_id_account._related[path_to_o365_active_user])

        if not active_license_exists(entra_id_account._related[path_from_entra_id_to_products]):
            continue

        last_activity_date = (
            base_validators.parse_datetime(
                related_o365_active_user.sharepoint_last_activity_date,
                formats_to_try=DATE_TIME_FORMATS,
            ).strftime('%d/%m/%Y')
            if getattr(related_o365_active_user, 'sharepoint_last_activity_date', None)
            else None
        )

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_sharepoint_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.SHAREPOINT],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'SharePoint Online licensed',
                    value=get_sharepoint_online_licensed_formula(
                        COLUMN_MAPPINGS[SheetName.SHAREPOINT],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'Last activity date',
                    value=last_activity_date,
                ),
                ReportField(
                    'SharePoint activity',
                    value=get_sharepoint_sharepoint_activity_formula(
                        COLUMN_MAPPINGS[SheetName.SHAREPOINT],
                    ),
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('SharePoint Online licensed'),
        ReportField(''),
        ReportField('Last activity date'),
        ReportField(' '),
        ReportField('SharePoint activity'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_project_account_type_formula(project_column_mapping, optimization_details_column_mapping):
    return f'=IF({project_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def get_project_license_formula(project_column_mapping, optimization_details_column_mapping):
    return (
        f'=IF(ISNUMBER(SEARCH("ProjP5",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"ProjP5",'
        f'IF(ISNUMBER(SEARCH("Planner&ProjectP5",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"Planner&ProjectP5",'
        f'IF(ISNUMBER(SEARCH("ProjP3",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"ProjP3",'
        f'IF(ISNUMBER(SEARCH("Planner&ProjectP3",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"Planner&ProjectP3",'
        f'IF(ISNUMBER(SEARCH("ProjP1",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"ProjP1",'
        f'IF(ISNUMBER(SEARCH("ProjEss",XLOOKUP({project_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Current License Group"]}:{optimization_details_column_mapping["Current License Group"]})))=TRUE,"ProjEss",'
        '""))))))'
    )


def get_project_optimizing_oppty_formula(optimizing_comment, project_column_mapping):
    return f'=IF({project_column_mapping["Project license"]}{{row}}="","","{optimizing_comment}")'


def get_project_optimizing_oppty_no_comment_formula(project_column_mapping):
    return f'=IF({project_column_mapping["Project license"]}{{row}}="","",IF(AND({project_column_mapping["Projects visited (desktop)"]}{{row}}=0,{project_column_mapping["Project license"]}{{row}}<>"ProjP1",@{project_column_mapping["Project license"]}{{row}}<>"ProjEss"),"{Opportunity.PROJ_P3_P5_TO_P1_OPPTY}",""))'


def create_project_sheet():
    lines = []

    path_to_project_activity_user = paths.ConsolidatedEntraIdAccount.to_project_activity_user
    path_to_online_component = paths.ConsolidatedEntraIdAccount.to_online_component
    path_to_web_component = paths.ConsolidatedEntraIdAccount.to_web_component

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_project_activity_user,
            path_to_online_component,
            path_to_web_component,
            path_from_entra_id_to_products,
        ],
    )

    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)
        related_project_activity = entra_id_account._related[path_to_project_activity_user]
        if len(related_project_activity) == 1:
            project_activity = first(related_project_activity)
        else:
            project_activity = first(
                sorted(
                    [
                        related_activity
                        for related_activity in entra_id_account._related[path_to_project_activity_user]
                        if related_activity.last_activity_date
                    ],
                    key=attrgetter('last_activity_date'),
                    reverse=True,
                ),
            )

        if not active_license_exists(entra_id_account._related[path_from_entra_id_to_products]):
            continue

        last_activity_date = (
            base_validators.parse_datetime(project_activity.last_activity_date, formats_to_try=DATE_TIME_FORMATS)
            if getattr(project_activity, 'last_activity_date', None)
            else None
        )
        report_refresh_date = (
            base_validators.parse_datetime(project_activity.report_refresh_date, formats_to_try=DATE_TIME_FORMATS)
            if getattr(project_activity, 'report_refresh_date', None)
            else None
        )
        is_activated_on_shared_computer, last_activation_date = get_shared_computer_activation_values(
            entra_id_account,
            'project online desktop client',
        )

        if last_activation_date and report_refresh_date:
            if (report_refresh_date - last_activation_date).days <= 180 and is_activated_on_shared_computer:
                shared_computer_activation_used = 1
            else:
                shared_computer_activation_used = 0
        else:
            shared_computer_activation_used = None

        if last_activity_date and shared_computer_activation_used and last_activation_date > last_activity_date:
            last_activity_date = last_activation_date
        elif not last_activity_date and shared_computer_activation_used:
            last_activity_date = last_activation_date

        if last_activity_date and report_refresh_date:
            delta = (report_refresh_date - last_activity_date).days
            optimizing_comment = f'last activity: {days_to_date_range(delta)}' if delta >= 90 else None
        else:
            delta = None
            optimizing_comment = 'last activity: none'

        online_component = first(
            sorted(
                [
                    online_component
                    for online_component in entra_id_account._related[path_to_online_component]
                    if online_component.name == 'project'
                ],
                key=attrgetter('_reliability'),
                reverse=True,
            ),
        )
        web_component = first(entra_id_account._related[path_to_web_component])

        if not online_component:
            projects_visited_desktop_value = None
            projects_visited_web_value = None
            other_activity_value = None
        else:
            has_project_license_formula = (
                f'=IF({COLUMN_MAPPINGS[SheetName.PROJECT]["Project license"]}{{row}}<>"",0,"")'
            )
            projects_visited_desktop_value = (
                '1'
                if (online_component.projects_visited or shared_computer_activation_used == 1)
                else has_project_license_formula
            )
            projects_visited_web_value = '1' if web_component.projects_visited else has_project_license_formula
            other_activity_value = '1' if online_component.other_activity else '0'

        if not web_component:
            task_create_and_edit_value = None
        elif web_component.tasks_created or web_component.tasks_edited:
            task_create_and_edit_value = '1'
        else:
            task_create_and_edit_value = f'=IF({COLUMN_MAPPINGS[SheetName.PROJECT]["Project license"]}{{row}}="","",0)'

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_project_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.PROJECT],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'Project license',
                    value=get_project_license_formula(
                        COLUMN_MAPPINGS[SheetName.PROJECT],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField(
                    'Projects visited (desktop)',
                    value=projects_visited_desktop_value,
                ),
                ReportField(
                    'Projects visited (web)',
                    value=projects_visited_web_value,
                ),
                ReportField(
                    'Tasks created/edited (web)',
                    value=task_create_and_edit_value,
                ),
                ReportField(
                    'Other Project activity',
                    value=other_activity_value,
                ),
                ReportField(
                    'Project optimizing oppty',
                    value=get_project_optimizing_oppty_formula(
                        optimizing_comment,
                        COLUMN_MAPPINGS[SheetName.PROJECT],
                    )
                    if optimizing_comment
                    else get_project_optimizing_oppty_no_comment_formula(COLUMN_MAPPINGS[SheetName.PROJECT]),
                ),
                ReportField(
                    'Last activity date',
                    value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                ),
                ReportField(
                    'Days no activity Project Plan',
                    value=delta,
                ),
                ReportField(
                    'Activated on Shared Computer',
                    value=shared_computer_activation_used,
                ),
                ReportField(
                    'Last activation date',
                    value=last_activation_date.strftime('%d/%m/%Y') if last_activation_date else None,
                ),
                ReportField(
                    '# of days since last activation',
                    value=report_refresh_date - last_activation_date
                    if report_refresh_date is not None and last_activation_date is not None
                    else None,
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('Project license'),
        ReportField('Projects visited (desktop)'),
        ReportField('Projects visited (web)'),
        ReportField('Activated on Shared Computer'),
        ReportField(''),
        ReportField('Tasks created/edited (web)'),
        ReportField('Other Project activity'),
        ReportField(' '),
        ReportField('Project optimizing oppty'),
        ReportField('  '),
        ReportField('Last activity date'),
        ReportField('Days no activity Project Plan'),
        ReportField('    '),
        ReportField('Last activation date'),
        ReportField('# of days since last activation'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_account_category_information(assigned_products):
    """Get the account category information for each product of the sorted list of assigned_products.

    The sorted list is needed, since in assigned_products we need to loop from largest product bundle to the smallest product bundle.
    """
    for assigned_product in sorted((product.name for product in assigned_products), key=get_sort_key_by_product_name):
        if '365E5' in assigned_product:
            return AccountType.E5
        elif '365E3' in assigned_product:
            return AccountType.E3
        elif '365F3' in assigned_product:
            return AccountType.F3
        elif '365F1' in assigned_product:
            return AccountType.F1
        elif '365E1' in assigned_product:
            return AccountType.E1
        elif 'EXO' in assigned_product:
            return AccountType.EXO_ONLY
    return 'other'


def check_visio_license(assigned_products):
    for assigned_product in assigned_products:
        if 'VisioP2' in assigned_product.name:
            return 'VisioP2'
        elif 'VisioP1' in assigned_product.name:
            return 'VisioP1'

    return ''


def check_usage_visio_desktop_client_activity(
    visio_license,
    usage,
    shared_computer_activation_used,
    last_activation_date,
):
    if not visio_license:
        return ''
    return 1 if (usage == 'True' or shared_computer_activation_used == 1) else 0


def check_usage_visio_web_activity(visio_license, usage):
    if not visio_license:
        return ''
    return 1 if usage == 'True' else 0


def categorize_activity(visio_license, last_activity_date, days_no_activity_visio_plan, visio_desktop_client_activity):
    if visio_license == '':
        return ''

    if not last_activity_date:
        return 'last activity: none'

    if days_no_activity_visio_plan and days_no_activity_visio_plan > 89:
        return f'last activity: {days_to_date_range(days_no_activity_visio_plan)}'

    if visio_desktop_client_activity == 0 and visio_license != 'VisioP1':
        return Opportunity.VISIO_P2_TO_P1_OPPTY

    return ''


def get_visio_account_type_formula(visio_column_mapping, optimization_details_column_mapping):
    return f'=IF({visio_column_mapping["User Principal Name"]}{{row}}="","",XLOOKUP({visio_column_mapping["User Principal Name"]}{{row}},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},""))'


def create_visio_sheet():
    lines = []

    path_to_visio_usage_active_user = paths.ConsolidatedEntraIdAccount.to_visio_usage

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_to_individual,
            path_to_visio_usage_active_user,
            path_from_entra_id_to_products,
        ],
    )

    for entra_id_account in entra_id_accounts:
        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue

        individual = get_individual_from_account(entra_id_account)
        visio_usage_active_user = first(entra_id_account._related[path_to_visio_usage_active_user])

        report_refresh_date = (
            base_validators.parse_datetime(
                visio_usage_active_user.report_refresh_date,
                formats_to_try=DATE_TIME_FORMATS,
            )
            if getattr(visio_usage_active_user, 'report_refresh_date', None)
            else None
        )

        visio_license = check_visio_license(assigned_products)

        last_activity_date = (
            base_validators.parse_datetime(
                visio_usage_active_user.last_activity_date,
                formats_to_try=DATE_TIME_FORMATS,
            )
            if visio_usage_active_user and getattr(visio_usage_active_user, 'last_activity_date', None)
            else None
        )

        is_activated_on_shared_computer, last_activation_date = get_shared_computer_activation_values(
            entra_id_account,
            'visio desktop app',
        )

        if last_activation_date and report_refresh_date:
            if (report_refresh_date - last_activation_date).days <= 180 and is_activated_on_shared_computer:
                shared_computer_activation_used = 1
            else:
                shared_computer_activation_used = 0
        else:
            shared_computer_activation_used = None

        if last_activity_date and shared_computer_activation_used and last_activation_date > last_activity_date:
            last_activity_date = last_activation_date
        elif not last_activity_date and shared_computer_activation_used:
            last_activity_date = last_activation_date

        days_no_activity_visio_plan = (
            (
                datetime.strptime(visio_usage_active_user.report_refresh_date, '%Y-%m-%d')
                - last_activity_date.replace(tzinfo=None)
            ).days
            if last_activity_date and getattr(visio_usage_active_user, 'report_refresh_date', None)
            else None
        )
        visio_desktop_client_activity = check_usage_visio_desktop_client_activity(
            visio_license,
            getattr(visio_usage_active_user, 'desktop', None),
            shared_computer_activation_used,
            last_activation_date,
        )
        visio_web_activity = check_usage_visio_web_activity(
            visio_license,
            getattr(visio_usage_active_user, 'web', None),
        )
        visio_optimizing_oppty = categorize_activity(
            visio_license,
            last_activity_date,
            days_no_activity_visio_plan,
            visio_desktop_client_activity,
        )

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=(individual.job_title.capitalize() if individual and individual.job_title else ''),
                ),
                ReportField(
                    'Department',
                    value=(individual.department.capitalize() if individual and individual.department else ''),
                ),
                ReportField(
                    'Usage Location',
                    value=(individual.country_region.capitalize() if individual and individual.country_region else ''),
                ),
                ReportField(
                    'Account Type',
                    value=get_visio_account_type_formula(
                        COLUMN_MAPPINGS[SheetName.VISIO],
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    ),
                ),
                ReportField('Visio license', value=visio_license),
                ReportField('Visio desktop client activity', value=visio_desktop_client_activity),
                ReportField('Visio for the Web activity', value=visio_web_activity),
                ReportField('Visio optimizing oppty', value=visio_optimizing_oppty),
                ReportField(
                    'Last activity date',
                    value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                ),
                ReportField('Days no activity Visio Plan', value=days_no_activity_visio_plan),
                ReportField(
                    'Activated on Shared Computer',
                    value=shared_computer_activation_used,
                ),
                ReportField(
                    'Last activation date',
                    value=last_activation_date.strftime('%d/%m/%Y') if last_activation_date else None,
                ),
                ReportField(
                    '# of days since last activation',
                    value=report_refresh_date - last_activation_date
                    if report_refresh_date is not None and last_activation_date is not None
                    else None,
                ),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('Visio license'),
        ReportField(''),
        ReportField('Visio desktop client activity'),
        ReportField('Visio for the Web activity'),
        ReportField('Activated on Shared Computer'),
        ReportField(' '),
        ReportField('Visio optimizing oppty'),
        ReportField('   '),
        ReportField('Last activity date'),
        ReportField('Days no activity Visio Plan'),
        ReportField('    '),
        ReportField('Last activation date'),
        ReportField('# of days since last activation'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_account_type_from_optimization_details_formula(optimization_details_column_mapping, user_principal_name):
    return f'=XLOOKUP("{user_principal_name}",\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["User Principal Name"]}:{optimization_details_column_mapping["User Principal Name"]},\'{SheetName.OPTIMIZATION_DETAILS}\'!{optimization_details_column_mapping["Account Type"]}:{optimization_details_column_mapping["Account Type"]},"")'


def create_phone_sheet():
    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[path_from_entra_id_to_products, path_to_individual],
    )

    max_report_refresh_date = get_max_report_refresh_date()

    lines = []
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue

        active_license_product_names = get_active_license_product_names(assigned_products)

        if not active_license_exists(assigned_products):
            continue

        if '365E5' in active_license_product_names:
            license_type = 'E5'
        elif 'TeamsPhone' in active_license_product_names:
            license_type = 'standalone'
        else:
            license_type = None

        direct_routing_usages = db.get_related(
            entra_id_account,
            path_to_usage,
            **{path_to_feature_name: 'teams phone direct routing call'},
        )
        pstn_usages = db.get_related(entra_id_account, path_to_usage, **{path_to_feature_name: 'teams phone pstn'})

        n_direct_calls = len(direct_routing_usages)
        n_direct_calls_inbound = len(
            [usage for usage in direct_routing_usages if usage.call_direction == CallDirection.INBOUND],
        )
        n_direct_calls_outbound = n_direct_calls - n_direct_calls_inbound

        n_pstn_calls = len(pstn_usages)
        n_pstn_calls_inbound = len(
            [usage for usage in pstn_usages if usage.call_direction == CallDirection.INBOUND],
        )
        n_pstn_calls_outbound = n_pstn_calls - n_pstn_calls_inbound

        teams_phone_activity = 1 if n_direct_calls + n_pstn_calls else 0

        all_usages = [*direct_routing_usages, *pstn_usages]
        last_activity_date = max((usage.last_activity_date for usage in all_usages), default=None)

        optimizing_oppty = None

        if license_type in ('E5', 'standalone'):
            if not n_direct_calls and not n_pstn_calls and not last_activity_date:
                optimizing_oppty = 'inactive'
            elif max_report_refresh_date and last_activity_date:
                delta = (max_report_refresh_date - last_activity_date).days
                optimizing_oppty = days_to_date_range(delta) if delta >= 90 else None
        else:
            optimizing_oppty = None

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=individual.job_title.capitalize() if individual and individual.job_title else '',
                ),
                ReportField(
                    'Department',
                    value=individual.department.capitalize() if individual and individual.department else '',
                ),
                ReportField(
                    'Usage Location',
                    value=individual.country_region.capitalize() if individual and individual.country_region else '',
                ),
                ReportField(
                    'Account Type',
                    value=get_account_type_from_optimization_details_formula(
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        entra_id_account.principal_name,
                    )
                    if entra_id_account.principal_name
                    else '',
                ),
                ReportField('License Type', value=license_type),
                ReportField('# Direct Routing calls', value=n_direct_calls),
                ReportField('# Direct Routing inbound calls', value=n_direct_calls_inbound),
                ReportField('# Direct Routing outbound calls', value=n_direct_calls_outbound),
                ReportField('# PSTN calls', value=n_pstn_calls),
                ReportField('# PSTN inbound calls', value=n_pstn_calls_inbound),
                ReportField('# PSTN outbound calls', value=n_pstn_calls_outbound),
                ReportField('Teams Phone activity', value=teams_phone_activity),
                ReportField(
                    'Last activity date',
                    value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                ),
                ReportField('Optimizing oppty', value=optimizing_oppty),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('License Type'),
        ReportField('# Direct Routing calls'),
        ReportField('# Direct Routing inbound calls'),
        ReportField('# Direct Routing outbound calls'),
        ReportField('# PSTN calls'),
        ReportField('# PSTN inbound calls'),
        ReportField('# PSTN outbound calls'),
        ReportField('Teams Phone activity'),
        ReportField('Last activity date'),
        ReportField('Optimizing oppty'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
        [('# Direct Routing inbound calls',), ('# Direct Routing outbound calls',)],
        [('# PSTN inbound calls',), ('# PSTN outbound calls',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def create_power_bi_sheet():
    path_to_software_name = paths.ConsolidatedEntraIdAccount.to_software_component_name
    path_to_raw_data = paths.TO_RAW_DATA

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[path_from_entra_id_to_products, path_to_individual],
    )

    max_report_refresh_date = get_max_report_refresh_date()

    lines = []
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        if not active_license_exists(assigned_products):
            continue

        active_license_product_names = get_active_license_product_names(assigned_products)

        if '365E5' in active_license_product_names:
            license_type = 'E5'
        elif 'PwrBi' in active_license_product_names:
            license_type = 'standalone'
        else:
            license_type = None

        power_bi_usages = db.get_related(
            entra_id_account,
            path_to_usage,
            select_related=[path_to_raw_data],
            **{path_to_software_name: 'powerbi'},
        )

        power_bi_last_activity_usages = [
            (power_bi_usage, raw_data)
            for power_bi_usage in power_bi_usages
            for raw_data in power_bi_usage._related[path_to_raw_data]
            if raw_data.__table__ == 'power_bi_last_activity'
        ]

        if power_bi_last_activity_usages:
            power_bi_last_activity_usage, power_bi_last_activity_raw_data = first(
                power_bi_last_activity_usages,
            )
            n_activities = power_bi_last_activity_raw_data.records_sampled
            last_activity_date = power_bi_last_activity_usage.last_activity_date
        else:
            n_activities = len(power_bi_usages)
            last_activity_date = max(
                (usage.last_activity_date for usage in power_bi_usages),
                default=None,
            )

        optimizing_oppty = None
        if license_type in ('E5', 'standalone'):
            if not n_activities and not last_activity_date:
                optimizing_oppty = 'inactive'
            elif max_report_refresh_date and last_activity_date:
                delta = (max_report_refresh_date - last_activity_date).days
                optimizing_oppty = days_to_date_range(delta) if delta >= 90 else None
        else:
            optimizing_oppty = None

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=individual.job_title.capitalize() if individual and individual.job_title else '',
                ),
                ReportField(
                    'Department',
                    value=individual.department.capitalize() if individual and individual.department else '',
                ),
                ReportField(
                    'Usage Location',
                    value=individual.country_region.capitalize() if individual and individual.country_region else '',
                ),
                ReportField(
                    'Account Type',
                    value=get_account_type_from_optimization_details_formula(
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        entra_id_account.principal_name,
                    )
                    if entra_id_account.principal_name
                    else '',
                ),
                ReportField('License Type', value=license_type),
                ReportField('# Activities', value=n_activities),
                ReportField('Power BI activity', value=1 if n_activities else 0),
                ReportField(
                    'Last activity date',
                    value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                ),
                ReportField('Optimizing oppty', value=optimizing_oppty),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('License Type'),
        ReportField('# Activities'),
        ReportField('Power BI activity'),
        ReportField('Last activity date'),
        ReportField('Optimizing oppty'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def create_copilot_sheet():
    path_to_copilot_activity = paths.ConsolidatedEntraIdAccount.to_copilot_activity

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[path_from_entra_id_to_products, path_to_individual],
    )

    max_report_refresh_date = get_max_report_refresh_date()

    copilot_activity_headers_and_attributes = [
        ('Copilot Chat (Web)', 'last_activity_date_copilot_chat_web_utc'),
        ('Copilot Chat (Work)', 'last_activity_date_copilot_chat_work_utc'),
        ('Copilot in Teams', 'last_activity_date_teams_copilot_utc'),
        ('Copilot in Word', 'last_activity_date_word_copilot_utc'),
        ('Copilot in Excel', 'last_activity_date_excel_copilot_utc'),
        ('Copilot in PwrPoint', 'last_activity_date_powerpoint_copilot_utc'),
        ('Copilot in Outlook', 'last_activity_date_outlook_copilot_utc'),
        ('Copilot in OneNote', 'last_activity_date_onenote_copilot_utc'),
        ('Copilot in Loop', 'last_activity_date_loop_copilot_utc'),
        ('Copilot Agent', 'last_activity_date_copilot_agent_utc'),
        ('Copilot in Edge', 'last_activity_date_edge_utc'),
        ('Copilot in Copilot App', 'last_activity_date_m365_copilot_app_utc'),
    ]

    lines = []
    for entra_id_account in entra_id_accounts:
        individual = get_individual_from_account(entra_id_account)

        assigned_products = entra_id_account._related[path_from_entra_id_to_products]

        active_license_product_names = get_active_license_product_names(assigned_products)

        if not active_license_exists(assigned_products):
            continue

        if 'CopilotM365' in active_license_product_names:
            license_type = 'CopilotM365'
        else:
            license_type = None

        try:
            copilot_usage = db.get_one_related(
                entra_id_account,
                path_to_usage,
                **{path_to_feature_name: 'copilot'},
                select_related=[path_to_copilot_activity],
            )
        except ObjectDoesNotExist:
            copilot_usage = None
            copilot_activity = None
        else:
            [copilot_activity] = copilot_usage._related[path_to_copilot_activity]

        any_activity = any(
            getattr(copilot_activity, attribute, None) for _, attribute in copilot_activity_headers_and_attributes
        )

        last_activity_date = getattr(copilot_usage, 'last_activity_date', None)

        optimizing_oppty = None
        if any_activity and license_type is None:
            optimizing_oppty = None
        elif not any_activity and not last_activity_date and license_type:
            optimizing_oppty = 'inactive'
        elif max_report_refresh_date and last_activity_date:
            delta = (max_report_refresh_date - last_activity_date).days
            optimizing_oppty = days_to_date_range(delta) if delta >= 90 else None

        lines.append(
            [
                ReportField('Display name', value=entra_id_account.display_name),
                ReportField('User Principal Name', value=entra_id_account.principal_name),
                ReportField(
                    'Job Title',
                    value=individual.job_title.capitalize() if individual and individual.job_title else '',
                ),
                ReportField(
                    'Department',
                    value=individual.department.capitalize() if individual and individual.department else '',
                ),
                ReportField(
                    'Usage Location',
                    value=individual.country_region.capitalize() if individual and individual.country_region else '',
                ),
                ReportField(
                    'Account Type',
                    value=get_account_type_from_optimization_details_formula(
                        COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                        entra_id_account.principal_name,
                    )
                    if entra_id_account.principal_name
                    else '',
                ),
                ReportField('License Type', value=license_type),
                ReportField('Copilot M365 usage', value=1 if any_activity else 0),
                *[
                    ReportField(header, value=1 if getattr(copilot_activity, attribute, None) else 0)
                    for header, attribute in copilot_activity_headers_and_attributes
                ],
                ReportField(
                    'Last activity date',
                    value=last_activity_date.strftime('%d/%m/%Y') if last_activity_date else None,
                ),
                ReportField('Optimizing oppty', value=optimizing_oppty),
            ],
        )

    header = [
        ReportField('Display name'),
        ReportField('User Principal Name'),
        ReportField('Job Title'),
        ReportField('Department'),
        ReportField('Usage Location'),
        ReportField('Account Type'),
        ReportField('License Type'),
        ReportField('Copilot M365 usage'),
        *[ReportField(header) for header, _ in copilot_activity_headers_and_attributes],
        ReportField('Last activity date'),
        ReportField('Optimizing oppty'),
    ]

    column_groups = [
        [('Job Title',), ('Usage Location',)],
        [('Copilot Chat (Web)',), ('Copilot in Copilot App',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def create_optimization_overview_sheet(optimization_details_sheet):
    pivot_table_row_names = ['Optimization Family', 'Probability']
    pivot_table_fields = [
        PivotTableField(
            source_column_name='User Principal Name',
            pivot_table_column_name='Target Identities',
            summarise_by=SummarisationMethod.COUNT,
        ),
        PivotTableField(
            source_column_name='Current Cost',
            pivot_table_column_name='Current cost (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
        PivotTableField(
            source_column_name='Optimized Cost',
            pivot_table_column_name='Optimized cost (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
        PivotTableField(
            source_column_name='Monthly Savings',
            pivot_table_column_name='Potential Savings (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
    ]

    return create_pivot_table(
        optimization_details_sheet,
        'Optimization Opportunities',
        pivot_table_row_names,
        pivot_table_fields,
        n_extra_rows=100,
    )


# %%
def create_optimization_probability_sheet(optimization_details_sheet):
    pivot_table_row_names = ['Probability']
    pivot_table_fields = [
        PivotTableField(
            source_column_name='User Principal Name',
            pivot_table_column_name='Target Identities',
            summarise_by=SummarisationMethod.COUNT,
        ),
        PivotTableField(
            source_column_name='Current Cost',
            pivot_table_column_name='Current cost (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
        PivotTableField(
            source_column_name='Optimized Cost',
            pivot_table_column_name='Optimized cost (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
        PivotTableField(
            source_column_name='Monthly Savings',
            pivot_table_column_name='Potential Savings (yearly)',
            summarise_by=SummarisationMethod.SUM,
            extra_calculation='{summarisation}*12',
        ),
    ]

    return create_pivot_table(
        optimization_details_sheet,
        'Optimization Probability',
        pivot_table_row_names,
        pivot_table_fields,
        n_extra_rows=len(ProbabilityCategory),
    )


# %%
def get_in_license_group_formula(license_group_pricing_column_mapping, license_prices_column_mapping):
    return f'=IF(COUNTIF(\'{SheetName.LICENSE_GROUP_PRICING}\'!{license_group_pricing_column_mapping["License Group"]}:{license_group_pricing_column_mapping["License Group"]},"*"&{license_prices_column_mapping["License Name"]}{{row}}&"*")>0,"Yes","")'


def create_pricing_sheet():
    licenses_short_names = sorted(
        {value['short_license_name'] for value in M365.values() if 'short_license_name' in value},
    )

    lines = [
        [
            ReportField(
                'In License Group',
                value=get_in_license_group_formula(
                    COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                    COLUMN_MAPPINGS[SheetName.LICENSE_PRICES],
                ),
            ),
            ReportField('License Name', value=license),
            ReportField('Monthly Price', value=0),
        ]
        for license in licenses_short_names
    ]

    header = [
        ReportField('In License Group'),
        ReportField('License Name'),
        ReportField('Monthly Price'),
    ]

    return {
        'data': lines,
        'header': header,
    }


def get_license_group_price_monthly_formula(license_group_pricing_column_mapping, license_prices_column_mapping):
    return f'=IF(OR(INDIRECT("{license_group_pricing_column_mapping["License Group"]}"&ROW())="Use this row to add more groups...",INDIRECT("{license_group_pricing_column_mapping["License Group"]}"&ROW())="remove subs"),0,IFERROR(IF(INDIRECT("{license_group_pricing_column_mapping["1"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["1"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["2"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["2"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["3"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["3"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["4"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["4"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["5"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["5"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["6"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["6"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["7"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["7"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["8"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["8"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["9"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["9"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]}))+IF(INDIRECT("{license_group_pricing_column_mapping["10"]}"&ROW())="",0,XLOOKUP(INDIRECT("{license_group_pricing_column_mapping["10"]}"&ROW()),\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["License Name"]}:{license_prices_column_mapping["License Name"]},\'{SheetName.LICENSE_PRICES}\'!{license_prices_column_mapping["Monthly Price"]}:{license_prices_column_mapping["Monthly Price"]})),"miss sub(s) in {SheetName.LICENSE_PRICES} column {license_prices_column_mapping["License Name"]}."))'


def get_license_group_pricing_count_formula(optimization_details_column_mapping, license_group_pricing_column_mapping):
    return f"=COUNTIF('{SheetName.OPTIMIZATION_DETAILS}'!{optimization_details_column_mapping['Current License Group']}:{optimization_details_column_mapping['Current License Group']},{license_group_pricing_column_mapping['License Group']}{{row}})"


def create_license_group_pricing_sheet():
    lines = []

    # the amount of split columns also determines the column mapping for this sheet
    amount_of_split_columns = 10

    entra_id_accounts = db.all_iter(
        infrastructure.ConsolidatedEntraIdAccount,
        select_related=[
            path_from_entra_id_to_products,
        ],
    )

    unique_license_groups = {
        get_active_license_product_names(entra_id_account._related[path_from_entra_id_to_products])
        for entra_id_account in entra_id_accounts
    }
    unique_license_groups.discard('')

    lines = [
        [
            ReportField(
                'License Group',
                value=license_group,
            ),
            ReportField(
                'License Group Price (monthly)',
                value=get_license_group_price_monthly_formula(
                    COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                    COLUMN_MAPPINGS[SheetName.LICENSE_PRICES],
                ),
            ),
            ReportField(
                '#',
                value=get_license_group_pricing_count_formula(
                    COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                ),
            ),
            *[
                ReportField(f'{index}', value=generate_license_split_formula(index))
                for index in range(1, amount_of_split_columns + 1)
            ],
        ]
        for license_group in unique_license_groups
    ]

    lines.append(
        [
            ReportField(
                'License Group',
                value='remove subs',
            ),
            ReportField(
                'License Group Price (monthly)',
                value=get_license_group_price_monthly_formula(
                    COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                    COLUMN_MAPPINGS[SheetName.LICENSE_PRICES],
                ),
            ),
            ReportField(
                '#',
                value=get_license_group_pricing_count_formula(
                    COLUMN_MAPPINGS[SheetName.OPTIMIZATION_DETAILS],
                    COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING],
                ),
            ),
        ],
    )

    header = [
        ReportField('Possible Double licensed?(YES)'),
        ReportField('License Group'),
        ReportField('License Group Price (monthly)'),
        ReportField('#'),
        *[ReportField(f'{index}') for index in range(1, amount_of_split_columns + 1)],
    ]

    # group other columns
    column_groups = [
        [('1',), (f'{amount_of_split_columns}',)],
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def generate_license_split_formula(n):
    if n == 1:
        return (
            f'=IF(ISNUMBER(SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ")), '
            f'TRIM(LEFT({COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}}, SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ") - 1)), '
            f'{COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}})'
        )

    search_terms = f'SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ")'
    for _ in range(1, n - 1):  # Generate search terms up to n-1
        search_terms = f'SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ", {search_terms} + 1)'

    # Check if this is the last segment by verifying if another delimiter exists
    last_segment_check = f'ISNUMBER(SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ", {search_terms} + 1))'

    return (
        f'=IFERROR(IF({last_segment_check}, '
        f'TRIM(MID({COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}}, {search_terms} + 3, '
        f'SEARCH(" + ", {COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}} & " + ", {search_terms} + 1) - {search_terms} - 3)), '
        f'TRIM(MID({COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}}, {search_terms} + 3, LEN({COLUMN_MAPPINGS[SheetName.LICENSE_GROUP_PRICING]["License Group"]}{{row}})))),"")'
    )


def create_parameter_sheet():
    header = [
        ReportField('Parameter name'),
        ReportField('Parameter value'),
    ]

    lines = [
        [
            ReportField('Parameter name', value='Maximum storage % threshold for downgrade (EXO tab)'),
            ReportField('Parameter value', value=0.6, num_format=NumFormat.PERCENTAGE),
        ],
        [
            ReportField('Parameter name', value='Maximum storage % threshold for downgrade (OneDrive tab)'),
            ReportField('Parameter value', value=0.6, num_format=NumFormat.PERCENTAGE),
        ],
        [
            ReportField('Parameter name', value='Teams Phone usage included'),
            ReportField('Parameter value', value='YES'),
        ],
        [
            ReportField('Parameter name', value='Power BI usage included'),
            ReportField('Parameter value', value='YES'),
        ],
        [
            ReportField('Parameter name', value='Copilot usage included'),
            ReportField('Parameter value', value='YES'),
        ],
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
# Function to generate the report
def generate_entra_id_user_report():
    with ExcelReport('5_entra_id_user_report.xlsx') as report:
        cover = report.add_cover_sheet(show_index=True)
        optimization_details_sheet = report.add_styled_data_sheet(
            **create_optimization_details_sheet(),
            name=SheetName.OPTIMIZATION_DETAILS,
            show_branding=False,
            index_description='',
        )
        ao_account_sheet = report.add_styled_data_sheet(
            **create_ao_accounts_sheet(optimization_details_sheet),
            name=SheetName.AO_ACCOUNTS,
            show_branding=False,
            index_description='',
        )
        ao_user_functional_sheet = report.add_styled_data_sheet(
            **create_ao_user_functional_sheet(ao_account_sheet),
            name=SheetName.AO_USER_FUNCTIONAL,
            show_branding=False,
            index_description='',
        )
        add_ratio_pie_chart(report, ao_user_functional_sheet)
        report.add_styled_data_sheet(
            **create_ao_365_distribution_sheet(optimization_details_sheet),
            name=SheetName.AO_365_DISTRIBUTION,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_licenses_sheet(),
            name=SheetName.LICENSES,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_o365_apps_sheet(),
            name=SheetName.O365APPS,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_exo_sheet(),
            name=SheetName.EXO,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_onedrive_sheet(),
            name=SheetName.ONEDRIVE,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_sharepoint_sheet(),
            name=SheetName.SHAREPOINT,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_project_sheet(),
            name=SheetName.PROJECT,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_visio_sheet(),
            name=SheetName.VISIO,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_phone_sheet(),
            name=SheetName.PHONE,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_power_bi_sheet(),
            name=SheetName.POWER_BI,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_copilot_sheet(),
            name=SheetName.COPILOT,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_optimization_probability_sheet(optimization_details_sheet),
            name=SheetName.OPTIMIZATION_PROBABILITY,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_optimization_overview_sheet(optimization_details_sheet),
            name=SheetName.OPTIMIZATION_OVERVIEW,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_parameter_sheet(),
            name=SheetName.PARAMETERS,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_pricing_sheet(),
            name=SheetName.LICENSE_PRICES,
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **create_license_group_pricing_sheet(),
            name=SheetName.LICENSE_GROUP_PRICING,
            show_branding=False,
            index_description='',
        )

        # Keep the overview immediately after the cover.
        worksheets = report._workbook.worksheets_objs
        overview = next(ws for ws in worksheets if ws.name == SheetName.OPTIMIZATION_OVERVIEW)
        worksheets.remove(overview)
        worksheets.insert(1, overview)
        for index, worksheet in enumerate(worksheets):
            worksheet.index = index
        cover.activate()


def run(*args):
    generate_entra_id_user_report()

    return {'file~5_entra_id_user_report.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
