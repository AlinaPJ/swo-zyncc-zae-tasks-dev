"""Excel formulas of the Microsoft SDD report, shared by every technology that builds its lines.

Each formula is written once here, in the same style as the report; the technologies (VMware, Hyper-V,
cloud, physical, unclassified) only choose which groups to add for their line type.
"""

from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reports.microsoft_sdd_report_utils.mappings import COLUMN_MAPPINGS, ROW_MAPPINGS, SheetName

pricing_column_mapping = COLUMN_MAPPINGS[SheetName.PRICING]
pricing_row_mapping = ROW_MAPPINGS[SheetName.PRICING]
sql_server_mapping = COLUMN_MAPPINGS[SheetName.SQL_SERVER]
windows_mapping = COLUMN_MAPPINGS[SheetName.WINDOWS]


def _count_in_review_formula(last_successful_discovery_cell):
    """Count in Review buckets, same as the SNOW logic in sdd_report_utils, from the Last Successful Discovery cell.

    The discovery date is read from the 'YYYY-MM-DD' text the report writes, or used as is when the cell holds a date.
    """
    cell = last_successful_discovery_cell
    days_since_discovery = f'(TODAY()-IF(ISNUMBER({cell}),{cell},DATE(LEFT({cell},4),MID({cell},6,2),MID({cell},9,2))))'
    return (
        f'=IF({cell}="","",IFERROR('
        f'IF({days_since_discovery}>90,"No, > 90 days",'
        f'IF({days_since_discovery}<=30,"Yes, 00-30 days",'
        f'IF({days_since_discovery}<=60,"Yes, 31-60 days","Yes, 61-90 days"))),""))'
    )


# Last Successful Discovery is in the same column on the Windows Server, Windows Client and SQL Server sheets
COUNT_IN_REVIEW_FROM_LAST_DISCOVERY = _count_in_review_formula(
    f'INDIRECT("{windows_mapping["Last Successful Discovery"]}"&ROW())',
)
# In the data layer hardware infrastructure report Last Successful Discovery is the column right of Count in Review
COUNT_IN_REVIEW_FROM_NEXT_COLUMN = _count_in_review_formula('INDIRECT("RC[1]",FALSE)')


# Formulas used on more than one line type
PER_VM_COST = f'=IFERROR((INDIRECT("{windows_mapping["Per VM"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr DC 2-Core"]},"")'
PER_VM_ALL_VMS_COST = f'=IFERROR((INDIRECT("{windows_mapping["Per VM - All VMs"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr Std 2-Core"]},"")'
PER_VM_PRODUCTION_VMS_COST = f'=IFERROR((INDIRECT("{windows_mapping["Per VM - Production VMs"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr Std 2-Core"]},"")'
PER_VM_NON_PRODUCTION_VMS_COST = f'=IFERROR((INDIRECT("{windows_mapping["Per VM - Non-Production VMs"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr Std 2-Core"]},"")'


# STD costs are only calculated if the Product Type has SQL_STD and not SQL_EE, EE costs only if it has SQL_EE
SQL_COST_PER_VM_STD = f'=IF(AND(ISNUMBER(SEARCH("SQL_STD",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("SQL_EE",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per VM"]}"&ROW())<>""), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per VM"]}"&ROW())*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["SQL Server STD"]}, "")'
SQL_COST_PER_VM_EE = f'=IF(AND(ISNUMBER(SEARCH("SQL_EE",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per VM"]}"&ROW())<>""), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per VM"]}"&ROW())*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["SQL Server EE"]}, "")'
SQL_PHYSICAL_COST_PER_HOST_STD = f'=IF(AND(ISNUMBER(SEARCH("SQL_STD",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("SQL_EE",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())<>""), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["SQL Server STD"]}, "")'
SQL_PHYSICAL_COST_PER_HOST_EE = f'=IF(AND(ISNUMBER(SEARCH("SQL_EE",INDIRECT("{sql_server_mapping["Product Type"]}"&ROW()))), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())<>""), INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["SQL Server EE"]}, "")'
# Used on virtualization hosts, which have no SQL Server Product Type of their own
SQL_TOTAL_PHYSICAL_COST_PER_HOST_EE = f'=IF(INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())<>"", INDIRECT("{sql_server_mapping["Proc/Core Requirement - per Host"]}"&ROW())*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["SQL Server EE"]}, "")'
SQL_NUMBER_OF_PRODUCTION_VMS_IN_SCOPE = f'=IF(INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW())>0, COUNTIFS(INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"<>""",INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"=In Scope",INDIRECT("{sql_server_mapping["Environment Designation"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["Environment Designation"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"=Production"), 0)'


# Shared
def windows_sa_required_group():
    return ReportGroup(
        'Assigned Licenses',
        ReportField(
            'SA Required',
            value=f'=IF(INDIRECT("{windows_mapping["Environment Designation"]}"&(ROW()))="Non-Production", "MSDN", IF(AND(INDIRECT("{windows_mapping["Environment Designation"]}"&(ROW()))="Production", INDIRECT("{windows_mapping["Machine Type"]}"&(ROW()))="Microsoft Azure instance"), "Yes", ""))',
        ),
    )


def sql_sa_required_field(sheet_related_lines):
    return ReportField(
        'SA Required',
        value=f'=IF(INDIRECT("{sql_server_mapping["Environment Designation"]}"&(ROW()))="Non-Production", "MSDN", IF(AND(INDIRECT("{sql_server_mapping["Environment Designation"]}"&(ROW()))="Production", INDIRECT("{sql_server_mapping["Machine Type"]}"&(ROW()))="Microsoft Azure instance"), "Yes", ""))'
        if sheet_related_lines
        else '',
    )


def _azure_sa_required_formula(mapping):
    environment = f'INDIRECT("{mapping["Environment Designation"]}"&(ROW()))'
    machine_type = f'INDIRECT("{mapping["Machine Type"]}"&(ROW()))'
    offer_type = f'INDIRECT("{mapping["Offer Type"]}"&(ROW()))'
    # Same keywords as computations.is_non_production_offer_type
    non_production_offer = f'OR(ISNUMBER(SEARCH("msdn",{offer_type})),ISNUMBER(SEARCH("dev",{offer_type})),ISNUMBER(SEARCH("test",{offer_type})))'
    is_azure = f'{machine_type}="Microsoft Azure instance"'
    # Without an Offer Type (no Azure export for the machine) it can't be said that the offer is not MSDN/Dev/Test
    has_offer_type = f'{offer_type}<>""'
    return (
        f'=IF({environment}="Non-Production", IF(AND({is_azure}, {has_offer_type}, NOT({non_production_offer})), "Yes", "MSDN"), '
        f'IF(AND({environment}="Production", {is_azure}), "Yes", ""))'
    )


def azure_windows_sa_required_group():
    return ReportGroup(
        'Assigned Licenses',
        ReportField('SA Required', value=_azure_sa_required_formula(windows_mapping)),
    )


def azure_sql_sa_required_field(sheet_related_lines):
    return ReportField(
        'SA Required',
        value=_azure_sa_required_formula(sql_server_mapping) if sheet_related_lines else '',
    )


def sql_in_scope_groups(sheet_related_lines):
    if sheet_related_lines:
        return []
    return [ReportGroup('Machine Scope', ReportField('In/out of Scope', value='In Scope'))]


# Virtual machines (VMware, Hyper-V, unclassified)
def vm_windows_groups():
    return [
        ReportGroup(
            'Windows Standard Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM - All VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - All VMs - Cost', value=PER_VM_ALL_VMS_COST),
            ReportField(
                'Per VM - Production VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))),INDIRECT("{windows_mapping["Environment Designation"]}"&ROW())="Production", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Production VMs - Cost', value=PER_VM_PRODUCTION_VMS_COST),
            ReportField(
                'Per VM - Non-Production VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))),INDIRECT("{windows_mapping["Environment Designation"]}"&ROW())<>"Production", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Non-Production VMs - Cost', value=PER_VM_NON_PRODUCTION_VMS_COST),
        ),
        ReportGroup(
            'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope",ISNUMBER(SEARCH("WIN_SVR_DC", INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Cost', value=PER_VM_COST),
        ),
        windows_sa_required_group(),
    ]


def vm_sql_groups(sheet_related_lines):
    return [
        ReportGroup('Non System Data', ReportField('Licensable', value='Yes')),
        ReportGroup(
            'License Requirements',
            ReportField(
                'Proc/Core Requirement - per VM',
                value=f'=IF(AND(INDIRECT("{sql_server_mapping["In/out of Scope"]}"&ROW())="In Scope", INDIRECT("{sql_server_mapping["Licensable"]}"&ROW())="Yes", INDIRECT("{sql_server_mapping["Powerstate"]}"&ROW())<>"off"), MAX(4, INDIRECT("{sql_server_mapping["vCPUs"]}"&ROW())), "")',
            ),
            ReportField('Cost Proc/Core Requirement - per VMs (STD)', value=SQL_COST_PER_VM_STD),
            ReportField('Cost Proc/Core Requirement - per VMs (EE)', value=SQL_COST_PER_VM_EE),
            sql_sa_required_field(sheet_related_lines),
        ),
    ]


# Cloud virtual machines
def cloud_vm_windows_groups():
    return [
        ReportGroup(
            'Windows Standard Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM - All VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", OR(AND(ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW())))), AND(ISNUMBER(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Machine Type"]}"&ROW())="Microsoft Azure instance")), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"deallocated (azure)"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - All VMs - Cost', value=PER_VM_ALL_VMS_COST),
            ReportField(
                'Per VM - Production VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", OR(AND(ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW())))), AND(ISNUMBER(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Machine Type"]}"&ROW())="Microsoft Azure instance")),INDIRECT("{windows_mapping["Environment Designation"]}"&ROW())="Production", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"deallocated (azure)"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Production VMs - Cost', value=PER_VM_PRODUCTION_VMS_COST),
            ReportField(
                'Per VM - Non-Production VMs',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope", OR(AND(ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW())))), AND(ISNUMBER(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Machine Type"]}"&ROW())="Microsoft Azure instance")),INDIRECT("{windows_mapping["Environment Designation"]}"&ROW())<>"Production", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"deallocated (azure)"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Non-Production VMs - Cost', value=PER_VM_NON_PRODUCTION_VMS_COST),
        ),
        ReportGroup(
            'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM',
                value=f'=IF(AND(INDIRECT("{windows_mapping["In/out of Scope"]}"&ROW())="In Scope",ISNUMBER(SEARCH("WIN_SVR_DC", INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off", INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"deallocated (azure)"),MAX(INDIRECT("{windows_mapping["vCPUs"]}"&ROW()),8),"")',
            ),
            ReportField('Per VM - Cost', value=PER_VM_COST),
        ),
        azure_windows_sa_required_group(),
    ]


def cloud_vm_sql_groups(sheet_related_lines):
    return [
        ReportGroup('Non System Data', ReportField('Licensable', value='Yes')),
        ReportGroup(
            'License Requirements',
            ReportField(
                'Proc/Core Requirement - per VM',
                value=f'=IF(AND(INDIRECT("{sql_server_mapping["In/out of Scope"]}"&ROW())="In Scope", INDIRECT("{sql_server_mapping["Licensable"]}"&ROW())="Yes", INDIRECT("{sql_server_mapping["Powerstate"]}"&ROW())<>"off", INDIRECT("{sql_server_mapping["Powerstate"]}"&ROW())<>"deallocated (azure)"), MAX(4, INDIRECT("{sql_server_mapping["vCPUs"]}"&ROW())), "")',
            ),
            ReportField('Cost Proc/Core Requirement - per VMs (STD)', value=SQL_COST_PER_VM_STD),
            ReportField('Cost Proc/Core Requirement - per VMs (EE)', value=SQL_COST_PER_VM_EE),
            azure_sql_sa_required_field(sheet_related_lines),
        ),
    ]


# Virtualization hosts (VMware ESXi, Hyper-V); `number_of_vms` are the ReportField kwargs for 'Number of VMs'
def host_windows_groups(number_of_vms):
    return [
        ReportGroup(
            'Hardware License Calculations',
            ReportField('Number of VMs', **number_of_vms),
            ReportField(
                'Number of VMs in scope',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())>0, COUNTIFS(INDIRECT("{windows_mapping["Virtual Machine L1"]}"&(ROW()+1)):INDIRECT("{windows_mapping["Virtual Machine L1"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()))),"<>""",INDIRECT("{windows_mapping["In/out of Scope"]}"&(ROW()+1)):INDIRECT("{windows_mapping["In/out of Scope"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()))),"=In Scope"), 0)',
            ),
            ReportField(
                'Number of Production VMs in scope',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())>0, COUNTIFS(INDIRECT("{windows_mapping["Virtual Machine L1"]}"&(ROW()+1)):INDIRECT("{windows_mapping["Virtual Machine L1"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()))),"<>""",INDIRECT("{windows_mapping["In/out of Scope"]}"&(ROW()+1)):INDIRECT("{windows_mapping["In/out of Scope"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()))),"=In Scope",INDIRECT("{windows_mapping["Environment Designation"]}"&(ROW()+1)):INDIRECT("{windows_mapping["Environment Designation"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()))),"=Production"), 0)',
            ),
        ),
        ReportGroup(
            'Windows Standard Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM - All VMs',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())=0,"",SUM(OFFSET({windows_mapping["Per VM - All VMs"]}1,ROW(),0,INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()),1)))',
            ),
            ReportField('Per VM - All VMs - Cost', value=PER_VM_ALL_VMS_COST),
            ReportField(
                'Per VM - Production VMs',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())=0,"",SUM(OFFSET({windows_mapping["Per VM - Production VMs"]}1,ROW(),0,INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()),1)))',
            ),
            ReportField('Per VM - Production VMs - Cost', value=PER_VM_PRODUCTION_VMS_COST),
            ReportField(
                'Per VM - Non-Production VMs',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())=0,"",SUM(OFFSET({windows_mapping["Per VM - Non-Production VMs"]}1,ROW(),0,INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()),1)))',
            ),
            ReportField('Per VM - Non-Production VMs - Cost', value=PER_VM_NON_PRODUCTION_VMS_COST),
        ),
        ReportGroup(
            'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per VM',
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())=0,"",SUM(OFFSET({windows_mapping["Per VM"]}1,ROW(),0,INDIRECT("{windows_mapping["Number of VMs"]}"&ROW()),1)))',
            ),
            ReportField('Per VM - Cost', value=PER_VM_COST),
            ReportField(
                'Per Host',  # this needs to be calculated, regardless of whether WIN DC is on the VMs
                value=f'=IF(INDIRECT("{windows_mapping["Number of VMs"]}"&ROW())<>0,MAX(INDIRECT("{windows_mapping["Number of Processors"]}"&ROW())*MAX(INDIRECT("{windows_mapping["Cores per CPU"]}"&ROW()),8),16),"")',
            ),
            ReportField(
                'Per Host - Cost',
                value=f'=IFERROR((INDIRECT("{windows_mapping["Per Host"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr DC 2-Core"]},"")',
            ),
        ),
        ReportGroup(
            'Cost Comparison',
            ReportField(
                'Per Host - Cost (DC)',
                value=f'=IF(INDIRECT("{windows_mapping["Per Host - Cost"]}"&ROW())<>"",INDIRECT("{windows_mapping["Per Host - Cost"]}"&ROW()),"")',
            ),
            ReportField(
                'Per VM - Cost (STD + DC)',
                value=f'=IF(INDIRECT("{windows_mapping["Per VM - Cost"]}"&ROW())<>"",IFERROR(IF(INDIRECT("{windows_mapping["Per VM - Cost"]}"&ROW())<>"",INDIRECT("{windows_mapping["Per VM - Cost"]}"&ROW()),0)+IF(INDIRECT("{windows_mapping["Per VM - All VMs - Cost"]}"&ROW())<>"",INDIRECT("{windows_mapping["Per VM - All VMs - Cost"]}"&ROW()),0),""),"")',
            ),
        ),
        windows_sa_required_group(),
    ]


def host_sql_groups(number_of_vms, sheet_related_lines):
    return [
        *sql_in_scope_groups(sheet_related_lines),
        ReportGroup(
            'Hardware License Calculations',
            ReportField('Number of VMs', **number_of_vms),
            ReportField(
                'Number of VMs in scope',
                value=f'=IF(INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW())>0, COUNTIFS(INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"<>""",INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"=In Scope"), 0)',
            ),
            ReportField('Number of Production VMs in scope', value=SQL_NUMBER_OF_PRODUCTION_VMS_IN_SCOPE),
        ),
        ReportGroup('Non System Data', ReportField('Licensable', value='Yes')),
        ReportGroup(
            'License Requirements',
            ReportField(
                'Proc/Core Requirement - per VM',
                value=f'=IF(INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW())>0,SUM(INDIRECT("{sql_server_mapping["Proc/Core Requirement - per VM"]}"&(ROW()+1)&":"&"{sql_server_mapping["Proc/Core Requirement - per VM"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&(ROW()))))),0)',
            ),
            ReportField(
                'Proc/Core Requirement - per Host',
                value=f'=IF(AND(INDIRECT("{sql_server_mapping["In/out of Scope"]}"&ROW())="In Scope", INDIRECT("{sql_server_mapping["Licensable"]}"&ROW())="Yes"), MAX(4*INDIRECT("{sql_server_mapping["Number of Processors"]}"&ROW()), INDIRECT("{sql_server_mapping["Total Cores"]}"&ROW())), "0")',
            ),
            ReportField(
                # only calculated if ALL instances on the VM are STD
                'Cost Proc/Core Requirement - per VMs (STD)',
                value=f'=SUM(INDIRECT("{sql_server_mapping["Cost Proc/Core Requirement - per VMs (STD)"]}"&(ROW()+1)&":"&"{sql_server_mapping["Cost Proc/Core Requirement - per VMs (STD)"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&(ROW())))))',
            ),
            ReportField(
                # only calculated if ANY instance is EE
                'Cost Proc/Core Requirement - per VMs (EE)',
                value=f'=SUM(INDIRECT("{sql_server_mapping["Cost Proc/Core Requirement - per VMs (EE)"]}"&(ROW()+1)&":"&"{sql_server_mapping["Cost Proc/Core Requirement - per VMs (EE)"]}"&(ROW()+INDIRECT("{sql_server_mapping["Number of VMs"]}"&(ROW())))))',
            ),
            ReportField(
                'TOTAL per VM Cost Proc/Core Requirement - per Host',
                value=f'=INDIRECT("{sql_server_mapping["Cost Proc/Core Requirement - per VMs (STD)"]}"&ROW())+INDIRECT("{sql_server_mapping["Cost Proc/Core Requirement - per VMs (EE)"]}"&ROW())',
            ),
            ReportField(
                # SQL STD is not licensed at physical cores level
                'TOTAL Physical Cost Proc/Core Requirement - per Host (STD)',
                value='',
            ),
            ReportField(
                'TOTAL Physical Cost Proc/Core Requirement - per Host (EE)',
                value=SQL_TOTAL_PHYSICAL_COST_PER_HOST_EE,
            ),
            sql_sa_required_field(sheet_related_lines),
        ),
    ]


# Clusters
def cluster_windows_groups(number_of_vms, number_of_hosts):
    return [
        ReportGroup(
            'Hardware License Calculations',
            ReportField(
                'Number of VMs in scope',
                value=f'=SUM(INDIRECT("{windows_mapping["Number of VMs in scope"]}"&(ROW()+1)&":"&"{windows_mapping["Number of VMs in scope"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&(ROW()))+INDIRECT("{windows_mapping["Number of hosts in cluster"]}"&(ROW())))))',
            ),
            ReportField(
                'Number of Production VMs in scope',
                value=f'=SUM(INDIRECT("{windows_mapping["Number of Production VMs in scope"]}"&(ROW()+1)&":"&"{windows_mapping["Number of Production VMs in scope"]}"&(ROW()+INDIRECT("{windows_mapping["Number of VMs"]}"&(ROW()))+INDIRECT("{windows_mapping["Number of hosts in cluster"]}"&(ROW())))))',
            ),
            ReportField('Number of VMs', **number_of_vms),
            ReportField('Number of hosts in cluster', value=number_of_hosts),
        ),
        windows_sa_required_group(),
    ]


def cluster_sql_groups(number_of_vms, number_of_hosts):
    return [
        ReportGroup(
            'Hardware License Calculations',
            ReportField(
                'Number of VMs in scope',
                value=f'=IF(@INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW())>0, COUNTIFS(INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["Virtual Machine L1"]}"&(ROW()+@INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"<>""",INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+1)):INDIRECT("{sql_server_mapping["In/out of Scope"]}"&(ROW()+@INDIRECT("{sql_server_mapping["Number of VMs"]}"&ROW()))),"=In Scope"), 0)',
            ),
            ReportField('Number of Production VMs in scope', value=SQL_NUMBER_OF_PRODUCTION_VMS_IN_SCOPE),
            ReportField('Number of VMs', **number_of_vms),
            ReportField('Number of hosts in cluster', value=number_of_hosts),
        ),
    ]


# Stand-alone physical machines
def physical_windows_groups():
    return [
        ReportGroup(
            'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per Stand-alone Physical',
                value=f'=IF(AND(ISNUMBER(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"), MAX(INDIRECT("{windows_mapping["Number of Processors"]}"&ROW()) * MAX(INDIRECT("{windows_mapping["Cores per CPU"]}"&ROW()), 8), 16), "")',
            ),
            ReportField(
                'Per Stand-alone Physical - Cost',
                value=f'=IFERROR((INDIRECT("{windows_mapping["Per Stand-alone Physical - Datacenter"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr DC 2-Core"]},"")',
            ),
        ),
        ReportGroup(
            'Windows Standard Licensing Scenarios (core licenses per host/physical)',
            ReportField(
                'Per Stand-alone Physical',
                value=f'=IF(AND(ISNUMBER(SEARCH("WIN_SVR",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), ISERROR(SEARCH("WIN_SVR_DC",INDIRECT("{windows_mapping["Product Type"]}"&ROW()))), INDIRECT("{windows_mapping["Powerstate"]}"&ROW())<>"off"), MAX(INDIRECT("{windows_mapping["Number of Processors"]}"&ROW()) * MAX(INDIRECT("{windows_mapping["Cores per CPU"]}"&ROW()), 8), 16), "")',
            ),
            ReportField(
                'Per Stand-alone Physical - Cost',
                value=f'=IFERROR((INDIRECT("{windows_mapping["Per Stand-alone Physical - Windows standard"]}"&ROW())/2)*\'{SheetName.PRICING}\'!{pricing_column_mapping["Price (1 Yr)"]}{pricing_row_mapping["Win Svr Std 2-Core"]},"")',
            ),
        ),
        windows_sa_required_group(),
    ]


def physical_sql_groups(sheet_related_lines):
    return [
        *sql_in_scope_groups(sheet_related_lines),
        ReportGroup('Non System Data', ReportField('Licensable', value='Yes')),
        ReportGroup(
            'License Requirements',
            ReportField(
                'Proc/Core Requirement - per Host',
                value=f'=IF(AND(INDIRECT("{sql_server_mapping["In/out of Scope"]}"&ROW())="In Scope", INDIRECT("{sql_server_mapping["Licensable"]}"&ROW())="Yes", INDIRECT("{sql_server_mapping["Powerstate"]}"&ROW())<>"off"), MAX(4*INDIRECT("{sql_server_mapping["Number of Processors"]}"&ROW()), INDIRECT("{sql_server_mapping["Total Cores"]}"&ROW())), "0")',
            ),
            ReportField(
                'TOTAL Physical Cost Proc/Core Requirement - per Host (STD)',
                value=SQL_PHYSICAL_COST_PER_HOST_STD,
            ),
            ReportField(
                'TOTAL Physical Cost Proc/Core Requirement - per Host (EE)',
                value=SQL_PHYSICAL_COST_PER_HOST_EE,
            ),
            sql_sa_required_field(sheet_related_lines),
        ),
    ]
