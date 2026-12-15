# %%
from functools import partial

import regex as re

from zae_data_models import ebs, oracle_db

from raw_data_loading.ebs.lst_usage_based import processors, regexes

SECTIONS = [
    {
        'name': 'Usage Based Query - LMS',
        'regex': regexes.USAGE_BASED_QUERY_LMS,
        'matchers': [
            {
                'name': section,
                'regex': regexes.SECTION_LMS.format(section=re.escape(section)),
                'processor': processor,
            }
            for section, processor in [
                (
                    'E-Business Suite Version',
                    partial(
                        processors.process_single_value,
                        model=ebs.FndProductGroups,
                        field='release_name',
                        strip_value=True,
                    ),
                ),
                (
                    'Instance name and Host name',
                    processors.process_instance_name_and_hostname,
                ),
                (
                    'E-Business Suite Application Servers',
                    processors.process_ebs_application_servers,
                ),
                (
                    'Database Version',
                    partial(
                        processors.process_single_value,
                        model=oracle_db.VVersion,
                        field='banner',
                    ),
                ),
                (
                    'Collection Tool version',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.EbsCollectionScriptInfo,
                        mapping={'version': 2},
                    ),
                ),
                (
                    'Advanced Pricing installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.AdvancedPricingInstallation,
                        mapping={'installation_status': 2},
                    ),
                ),
                (
                    'Total number of Compensated Individuals, measured for Incentive Compensation product',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.IncentiveCompensation,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of Expense Reports processed by Internet Expenses for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateExpenseReports,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by iProcurement, for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateIProcurementPurchaseLines,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by the Purchasing Intelligence application, during last 12 months, measured for version >= 11i',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of active employees and contractors, recorded by the OTL system, measured for version > 11.5',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of trainees, both internal and external, recorded by the system',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.OtaTotalTrainees,
                        mapping={'internal_learners': 2, 'external_learners': 3},
                    ),
                ),
                (
                    'Total number of employees, measured for version 10.7',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version 11.0 AND 11i(< 11.5.7)',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version >= 11.5.7 including R12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of ex-employees with active benefits in the system, measured for version 11.0, 11i and 12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HrpTotalExEmployees,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12. Old HR Types script',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'HR User Types - Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'People with Datetrack history',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.DatetrackHistory,
                        mapping={'business_group_id': 1, 'count': 2},
                    ),
                ),
                (
                    'People with Legislative Data',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.LegislativeData,
                        mapping={'per_information_category': 1, 'business_group_id': 2, 'count': 3},
                    ),
                ),
                (
                    'Human Resources installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.FndProductInstallations,
                        mapping={'status': 0},
                        known_values={'application_id': '800'},
                    ),
                ),
                (
                    'Support for Applicants or Contacts in HR (user person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Support for Applicants in HR (system person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Country specific address layout check',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.PerAddresses,
                        mapping={'style': 0},
                    ),
                ),
                (
                    'Datetrack - Profile Option Value check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_PROFILE_OPTION_CHECK,
                        model=ebs.FndProfileOptionValues,
                    ),
                ),
                (
                    'Datetrack - Legislation installation check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_LEGISLATION_INSTALLATION_CHECK,
                        model=ebs.HrLegislationInstallations,
                    ),
                ),
            ]
        ],
    },
    {
        'name': 'Usage Based Query - SWO',
        'regex': regexes.USAGE_BASED_QUERY_SWO,
        'matchers': [
            {
                'name': section,
                'regex': regexes.SECTION_SWO.format(section=re.escape(section)),
                'processor': processor,
            }
            for section, processor in [
                (
                    'E-Business Suite Version',
                    partial(
                        processors.process_single_value,
                        model=ebs.FndProductGroups,
                        field='release_name',
                        strip_value=True,
                    ),
                ),
                (
                    'Instance name and Host name',
                    processors.process_instance_name_and_hostname,
                ),
                (
                    'E-Business Suite Application Servers',
                    processors.process_ebs_application_servers,
                ),
                (
                    'Database Version',
                    partial(
                        processors.process_single_value,
                        model=oracle_db.VVersion,
                        field='banner',
                    ),
                ),
                (
                    'Collection Tool version',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.EbsCollectionScriptInfo,
                        mapping={'version': 2},
                    ),
                ),
                (
                    'Advanced Pricing installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.AdvancedPricingInstallation,
                        mapping={'installation_status': 2},
                    ),
                ),
                (
                    'Total number of Compensated Individuals, measured for Incentive Compensation product',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.IncentiveCompensation,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of Expense Reports processed by Internet Expenses for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateExpenseReports,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by iProcurement, for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateIProcurementPurchaseLines,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by the Purchasing Intelligence application, during last 12 months, measured for version >= 11i',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of active employees and contractors, recorded by the OTL system, measured for version > 11.5',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of trainees, both internal and external, recorded by the system',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.OtaTotalTrainees,
                        mapping={'internal_learners': 2, 'external_learners': 3},
                    ),
                ),
                (
                    'Total number of employees, measured for version 10.7',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version 11.0 AND 11i(< 11.5.7)',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version >= 11.5.7 including R12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of ex-employees with active benefits in the system, measured for version 11.0, 11i and 12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HrpTotalExEmployees,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12. Old HR Types script',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'HR User Types - Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'People with Datetrack history',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.DatetrackHistory,
                        mapping={'business_group_id': 1, 'count': 2},
                    ),
                ),
                (
                    'People with Legislative Data',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.LegislativeData,
                        mapping={'per_information_category': 1, 'business_group_id': 2, 'count': 3},
                    ),
                ),
                (
                    'Human Resources installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.FndProductInstallations,
                        mapping={'status': 0},
                        known_values={'application_id': '800'},
                    ),
                ),
                (
                    'Support for Applicants or Contacts in HR (user person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Support for Applicants in HR (system person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Country specific address layout check',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.PerAddresses,
                        mapping={'style': 0},
                    ),
                ),
                (
                    'Datetrack - Profile Option Value check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_PROFILE_OPTION_CHECK,
                        model=ebs.FndProfileOptionValues,
                    ),
                ),
                (
                    'Datetrack - Legislation installation check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_LEGISLATION_INSTALLATION_CHECK,
                        model=ebs.HrLegislationInstallations,
                    ),
                ),
            ]
        ],
    },
    {
        'name': 'Usage Based Query - No Separators',
        'regex': regexes.USAGE_BASED_QUERY_NO_SEPARATORS,
        'matchers': [
            {
                'name': section,
                'regex': regexes.SECTION_NO_SEPARATORS.format(section=re.escape(section)),
                'processor': processor,
            }
            for section, processor in [
                (
                    'E-Business Suite Version',
                    partial(
                        processors.process_single_value,
                        model=ebs.FndProductGroups,
                        field='release_name',
                        strip_value=True,
                    ),
                ),
                (
                    'Instance name and Host name',
                    processors.process_instance_name_and_hostname,
                ),
                (
                    'E-Business Suite Application Servers',
                    processors.process_ebs_application_servers,
                ),
                (
                    'Database Version',
                    partial(
                        processors.process_single_value,
                        model=oracle_db.VVersion,
                        field='banner',
                    ),
                ),
                (
                    'Collection Tool version',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.EbsCollectionScriptInfo,
                        mapping={'version': 2},
                    ),
                ),
                (
                    'Advanced Pricing installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.AdvancedPricingInstallation,
                        mapping={'installation_status': 2},
                    ),
                ),
                (
                    'Total number of Compensated Individuals, measured for Incentive Compensation product',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.IncentiveCompensation,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of Expense Reports processed by Internet Expenses for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateExpenseReports,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by iProcurement, for each month (last 24 months of usage)',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.AggregateIProcurementPurchaseLines,
                        mapping={'month': 2, 'count': 3},
                    ),
                ),
                (
                    'Total number of purchase line items processed by the Purchasing Intelligence application, during last 12 months, measured for version >= 11i',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of active employees and contractors, recorded by the OTL system, measured for version > 11.5',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.PurchaseIntelligencePurchaseLines,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of trainees, both internal and external, recorded by the system',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.OtaTotalTrainees,
                        mapping={'internal_learners': 2, 'external_learners': 3},
                    ),
                ),
                (
                    'Total number of employees, measured for version 10.7',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version 11.0 AND 11i(< 11.5.7)',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of employees, measured for version >= 11.5.7 including R12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HreTotalEmployees,
                        mapping={'version_measured': 1, 'count': 2},
                    ),
                ),
                (
                    'Total number of ex-employees with active benefits in the system, measured for version 11.0, 11i and 12',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.HrpTotalExEmployees,
                        mapping={'count': 2},
                    ),
                ),
                (
                    'Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12. Old HR Types script',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'HR User Types - Total number of persons per each system_person_type and user_person_type, measured for version 11i(11.5.x) to 12',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.HrPersonsPerSystemPersonType,
                        mapping={'version_measured': 1, 'system_person_type': 2, 'user_person_type': 3, 'count': 4},
                    ),
                ),
                (
                    'People with Datetrack history',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.DatetrackHistory,
                        mapping={'business_group_id': 1, 'count': 2},
                    ),
                ),
                (
                    'People with Legislative Data',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.LegislativeData,
                        mapping={'per_information_category': 1, 'business_group_id': 2, 'count': 3},
                    ),
                ),
                (
                    'Human Resources installation status',
                    partial(
                        processors.process_comma_separated_line,
                        model=ebs.FndProductInstallations,
                        mapping={'status': 0},
                        known_values={'application_id': '800'},
                    ),
                ),
                (
                    'Support for Applicants or Contacts in HR (user person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Support for Applicants in HR (system person)',
                    processors.raise_error_if_unknown_output,
                ),
                (
                    'Country specific address layout check',
                    partial(
                        processors.process_comma_separated_lines,
                        model=ebs.PerAddresses,
                        mapping={'style': 0},
                    ),
                ),
                (
                    'Datetrack - Profile Option Value check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_PROFILE_OPTION_CHECK,
                        model=ebs.FndProfileOptionValues,
                    ),
                ),
                (
                    'Datetrack - Legislation installation check',
                    partial(
                        processors.process_whitespace_separated_lines,
                        values_regex=regexes.DATETRACK_LEGISLATION_INSTALLATION_CHECK,
                        model=ebs.HrLegislationInstallations,
                    ),
                ),
            ]
        ],
    },
]
