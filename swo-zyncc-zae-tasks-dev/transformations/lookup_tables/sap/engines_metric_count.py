# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.18.1
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %%
from enum import StrEnum, unique
from textwrap import dedent


# %%
@unique
class MetricCount(StrEnum):
    RELEVANT_ENGINES_TERMS_COMPLIANCE_CASES_CONTRACT = """These engines are not relevant in terms of compliance - they are only relevant in cases where the contract is based on Software Component Price list."""
    EMPLOYEE_PA_MASTER_RECORDS_ACCOUNTED_EMPLOYEES = dedent("""\
        For Engine Payroll Processing, the measurement program displays the number of PA master records – employee accounted (ID 0157).
        All contracts from employees for whom a payroll was run at least once in the month before last (depending on system date) are displayed as PA master records - employee accounted (1). You should note here that employees with more than one contract are counted and calculated multiple times and that the status of an employee (e.g. pensioner) has influence on the counting of the payroll runs.""")
    FIELD_PERNR_TIME_EVALUATION_DATE_RPTIME00 = """Employees/assignments (field PERNR) for which time evaluation (RPTIME00) has been run. A PERNR is only counted if it has is a time evaluation result in cluster B2 and that is active or inactive (i.e., that have a value equal to 3 or 1 in the STAT2 field of infotype 0000 (Actions)) in the determined month. This is: 2 months before the execution date (system date) of the function module"""
    DATE_FIELD_KEY_PERNR_ACTIVE_INACTIVE = dedent("""\
        Employees/assignments (field PERNR) that are active or inactive on the key date (i.e., that have a
        value equal to 3 or 1 in the STAT2 field of infotype 0000 (Actions)).
        PERNRs that are maintained in Employee Central or that are only using the HR Minimaster are not
        selected.
        The key date is determined as the first day of the month of the execution date (system date) of the
        function module""")
    DATE_PERNRS_KEY_RESULT_FUNCTION_COMPANY = dedent("""\
        All PERNRs for which there is a payroll result on the key date (current result with key date in the FOR
        period) are selected. The key date is determined as the first day of the month two months before the
        execution date (system date) of the function module.
        All PERNRs that have master data for the company pension scheme (CPS) or for pension
        administration (PAdm) for HCM Localization 01 (Germany) are selected for the same key date if
        they have not left the company. If you run payroll in the same system, this does not result in any
        additional selection.
        For more information, see the documentation for the function
        modules HRPAYDE_AUDIT_GET_BAV_LIST and HRPAYDE_AUDIT_GET_VADM_LIST. Note that
        function module HRPAYDE_AUDIT_GET_BAV_LIST will select also PERNRs that left the company.
        Those PERNRs are removed in an additional step afterwards.""")
    PAYROLL_SYSTEMS_RUNNING_SAP_TAXES_CALCULATED = dedent("""\
        Employees/assignments for that the following conditions apply:
        • For payroll systems running on SAP S/4HANA Cloud, private edition the U.S. payroll taxes have
        been calculated by BSI TaxFactory SaaS.
        • For payroll systems running on SAP S/4 on premise the U.S. payroll taxes have been calculated by
        BSI TaxFactory on-premise.
        • A productive payroll result exists on the key date. The key date is the first of the month before the
        previous month.
        • The PERNR is active or inactive (i.e., that have a value equal to 3 or 1 in the STAT2 field of
        infotype 0000 (Actions))""")
    COUNTED_APPLICANT_APPLICANTS_INTERNAL_EXTERNAL_CANDIDATES = dedent("""\
        Each applicant can register in the Talent Warehouse. All applicants are saved in a central table. The applicant can apply via registration, and each applicant is counted only once. The applicants are differentiated according to whether they are internal or external candidates.
        Job postings are only counted once regardless of how many times they are posted.
        The number of internal and external candidates registered themselves is counted. Additionally, the number of requisitions is all counted (job postings).
        Count is a threshold value and is considered in use if threshold is reached.""")
    NUMBERS_INFO_TYPE_STATUS_CPS_TIME = """All those inactive or active personnel numbers and all pensioners/retirees, who have a record in the info type 0203 (pension/evaluation status CPS) at a specific time (system date), are counted. Personnel numbers where the person has left the company at the time of evaluation (system date) are also counted for those who have a non-lapsable entitlement to the CPS (info type 0202, status field = 2)."""
    PENSION_PENSION_INFO_TYPE_ACTIVE_RECIPIENTS = dedent("""\
        First, a check is carried out to establish whether Pension Administration is active. If it is active, a distinction is
        made between pension recipients and surviving dependents / persons entitled to a pension equalization
        payment. If Pension Administration is not active, personnel cases are not counted.
        The status of employment is also checked (info type 0000 Measures) for both groups. Personnel cases with
        status “0” (inactive) are not included in the calculation.
        The following technical evaluation takes place:
         0195: HR-VADM: Pension recipients (holders)
        All pension recipients with an employment status other than “0” (info type 0000 Measures), an info
        type of 0322 (Pension), and sub-type 01 (holder) are counted.

         0196: HR-VADM: Surviving dependents / persons entitled to a pension equalization payment
        All pension recipients with an employment status other than “0” (info type 0000 Measures), an info
        type of 0322 (Pension), and a sub-type of 02, 03, 04, 05, 06, or 09 (widows, orphans, persons
        entitled to pension equalization payment) are counted.

        The check to determine whether Pension Administration is active takes place by reading the VADM sub_x0002_application in the V_T596D view.
        The key criterion is the system date at the time of the evaluation.""")
    FINANCIAL_OBJECTS_CREDIT_LIMIT_RISK_CLR = dedent("""\
        For Credit Limit Risk (CLR), the following are measured:
         All financial objects in the system (200)
         Active financial objects (201)""")
    OBJECTS_RM_FINANCIAL_FLAG_ACTIVE_SET = dedent("""\
        Market Risk Management (RM), the following are measured:
         All financial objects in the system (210)
         Financial objects where the flag "RM active" is set (211)
         Financial objects that are valid at the time the program is executed (212)
         Financial objects where the flag "RM active" is set and that are valid at the time the program is
        executed (213)""")
    OBJECTS_ALM_FINANCIAL_FLAG_ACTIVE_SET = dedent("""\
        Asset Liability Management (ALM)
         All financial objects in the system (220)
         Financial objects where the flag "ALM active" is set (221)
         Financial objects that are valid at the time the program is executed (222)
         Financial objects where the flag "ALM active" is set and that are valid at the time the program is
        executed (223)""")
    OBJECTS_FINANCIAL_STC_FINANCIAL_FLAG_ACTIVE = dedent("""\
        Single Transaction Costing (STC)
         All financial objects in the system (230)
         Financial objects where the flag "STC active" is set (231)
         Financial objects that are valid at the time the program is executed (232)
         Financial objects where the flag "STC active" is set and that are valid at the time the program is
        executed (233)
         Financial objects that were calculated in the last closed period during single-transaction
        costing (234)
         Line items without a financial object that were calculated in the last closed period during single-transaction costing (235)""")
    DETERMINED_PER_ACCOUNTS_BANK_CUSTOMER_ACCOUNTING = dedent("""\
        Short Definition
        All Accounts and all postings are determined per day.
        The accounts from the Bank Customer Accounting (BCA) can be used also as Indicator for Deposits Management.
        2. Description of Metric
        For Bank Customer Accounting (BCA) all accounts are determined. The measurement is carried out per client.""")
    CML_LOANS_FOLLOWING_OBJECTS_COUNTED_MORTGAGES = dedent("""\
        The following objects are counted:
        • CML: mortgages
        • CML: borrower’s notes
        • CML: policies
        • CML: loans
        • CML: consumer loans
        • CML: investor contracts""")
    SAP_PRICE_METRIC_USE_LICENSE_DIFFERENT = dedent("""\
        SAP Landscape Transformation 1.0 is an SAP add-on based on SAP Solution Manager. It requires a license and is part of the standard SAP price list.
        The metric for calculating the license costs is based on the different price engines and depends on the database size of the affected live systems.
        The minimum sales unit is one Landscape Transformation (LT) basic engine and database size. If you use a different price engine, you must have a license for the LT basic engine (for details, see 3. Notes on Measurement). The database size metric (for example, up t1.5 TB) applies tall LT price engines that you use.
        This product is sold according to different metrics. It is therefore possible that more than one metric is indicated in the measurement. However, only the metric licensed in your contract is used for the assessment.
        Engine 0350 is considered relevant
        Engine 0351 – 0354 Indicator of use, if count is made, it is considered in use.""")
    NUMBER_YEAR_PERIOD_MEASUREMENT_ENGINES_RELEVANT = dedent("""\
        These engines are not relevant in terms of compliance
        The number of users and the number of calls per year and system client are measured for the period(s) specified. A period is always a calendar year. The measurement model reads the aggregation generated in end-of-day processing for every measurement unit and returns the values""")
    NUMBER_YEAR_MEASURED_PERIOD_MEASUREMENT_USERS = """The number of users and the number of calls per year and system client are measured for the period(s) specified. A period is always a calendar year. The measurement model reads the aggregation generated in end-of-day processing for every measurement unit and returns the values. This is an indicator value, which if measured then the engine is considered in use."""
    NUMBER_SAP_HANA_PLANNING_USERS_CLIENT = dedent("""\
        The indicator specifies the number of completed storage jobs for SAP HANA Planning and number of distinct users which used SAP HANA Planning. The measurement is independent of period and client and only indicates the use of SAP HANA Planning in each client. The table RSPLS_AUDIT is used as the basis for the evaluation; for more detailed evaluations, the table additionally records the client, the date, the user, and the info provider. The sum of the NO_OF_RECORDS and the number of distinct users is output as the OBJ_COUNT.
        Only users that are active in system, unlocked and with a current VALID_TO_DATE are counted in metric 0382.""")
    OBJECTS_AMDPS_LOCATIONS_PRODUCTS_SYSTEMS_METRIC = dedent("""\
        For SCM APO systems the metric has 2 different variants to be used:
        For SCM APO systems supporting so called “ABAP Managed Database Procedures (AMDPs)” the metric logic delivers the following:
        • Number of PP/DS-planned locations and products.
        • Planning objects (pegging areas) exist for the relevant locations and products.
        • Planning objects are determined for all product-location combinations that are not marked for deletion. All products and locations that are listed in the planning objects are relevant for PP/DS.
        • Duplicates are removed.
        • Metric did use AMDPs to use an improved data selection and comprehension algorithm directly processed by HANA database.
        2/ 3
        For SCM APO systems not supporting so called “ABAP Managed Database Procedures (AMDPs)”, the following will be delivered as a result from the metric:
        • The same objects and their numbers as described above with the major difference that the determination of the numbers is limited by a max. counter value of 250.000. The result can only be used as an indicator and does not reflect the exact number of objects given in the clients.
        • The data selection and comprehension algorithm is based in classical ABAP source code.
        AMDPs are available with SAP NetWeaver AS ABAP 7.4 SP5. Currently AMDPs are only available with SAP HANA as primary persistence and can only be written in SQLScript.
        For S/4 HANA systems with Advanced Planning included the metric delivers the following:
        • Number of PP/DS-planned locations and products.
        • Planning objects (pegging areas) exist for the relevant locations and products.
        • Planning objects are determined for all product-location combinations that are not marked for deletion. All products and locations that are listed in the planning objects are relevant for PP/DS.
        • Duplicates are removed.
        • The data selection and comprehension algorithm is based on AMDPs which get processed directly from HANA database.
        • The metric does not determine a number in the meaning of “Cost of Goods sold”.
        In S/4 HANA systems the DB table /SAPAPO/MATLOC (as mentioned below in the document) is replaced by the so called “Proxy Object” P_PRDSCM_MATLOC.""")
    CUSTOMER_METRIC_VALUE_CALCULATING_LICENSE_COST = dedent("""\
        The metric for calculating the license cost is the number of company employees of the customer. This metric indicates the size of a customer and is a good estimate of the value of SAP Financial Closing cockpit for the customer.
        Threshold value.""")
    PLANTS_MODEL_WCM_METRIC_PLANNING_COUNTED = dedent("""\
        Original metric: number of planning plants in the system for which a model has been created in Work
        Clearance Management (WCM).
        Alternative metric: number of resources assigned to and configured for WCM plants.

        For the original metric, all planning plants are counted for which a model has been created in Work
        Clearance Management (WCM), that is, either the standard model or the extended model of WCM,
        irrespective of the temporal period involved. For the alternative license model all technical objects within
        relevant asset structures, technical places and their implemented equipment, are counted. Only technical
        objects in planning plants are counted, which are configured as WCM-planning plants.""")
    AMOUNTS_METRIC_VALUES_LAST_12_MONTHS = dedent("""\
        Billed amounts: The metric adds up the absolute values of all of the billing documents in the system that were created using the FI-CA billing process in the last 12 months, and returns these averaged over the number of days in that 12-month period. Results are returned in eur values.
        To calculate the last 12 months in question, the metric deducts 14 calendar days from the current calendar day and then counts backwards for the last full 12 calendar months.
        The metric adds up the positive amounts (receivables) and the absolute values of the negative amounts (payables) to return a eur amount.""")
    NUMBER_RELATIONSHIPS_KEY_DATE_MEASUREMENT_RELATIONSHIP = dedent("""\
        Number of account-partner relationships on the key date of the measurement. An account-partner relationship between "Contract account" and "Business partner" master data.
        This is an Indicator Value, it can only be""")
    DATABASE_MEMORY_SYSTEM_TENANT_SAP_HANA = dedent("""\
        The maximum amount of main memory a SAP HANA database used at any time during the past 12 months or since its installation, if the installation happened within the last 12 months. A SAP HANA database’s main memory usage is the sum of the main memory usage of the individual server processes.
        In a SAP HANA Multi-Database Container (MDC) system, the main memory usage is captured both for the whole system (global usage) and for individual tenant databases (local usage).

        The amount of main memory used by all service processes on all the SAP HANA database hardware nodes is measured every hour. The amount of memory used by code, heap memory and shared memory is to totalled and expressed in gigabytes (GB) for all service instances on all nodes.
        For a tenant database in an MDC system, only service processes related to this tenant database are considered.
        The hourly measurements are displayed in the system view SYS.M_LICENSE_MEASUREMENTS.
        • Based on these hourly measurements, the peak value for each month, including the current month, are determined.
        • SAP HANA displays at most twelve values for the twelve-previous consecutive, completed months in the system view SYS.M_LICENSE_USAGE_HISTORY.
        In an SAP HANA Multi-Database Container (MDC) system, the system views
        SYS.M_LICENSE_MEASUREMENTS and SYS.M_LICENSE_USAGE_HISTORY exist in the System
        database and in individual tenant databases. While the system views in the System database show the global values, the system views in a tenant database show the local values of this tenant database.
        Furthermore, the system view SYS_DATABASES. M_LICENSE_MEASUREMENTS in the System database includes both global values from the System database and local values from all tenant databases.

        5. MEASUREMENT REPORT
        An authorized user in SAP HANA Studio can use the License System Properties page and choose Export System Measurement to create a measurement report. Thereby, the overall peak value and the values for the months to date, including the value for the current month, are exported to a XML file, which is the file that
        need to be send to SAP License Audit.
        In an MDC system, the export will contain values for the entire system including all tenant databases when performed on the System database. If performed on a tenant database, the export will only contain the values of this tenant database.
        Relevant for measurement is the System Database report, including all tenant data and tenant specific information

        6. TECHNICAL DETAILS
        The current main memory utilization for a SAP HANA system can be computed from the system view _HOST_RESOURCE_UTILIZATION.
        • The column INSTANCE_TOTAL_MEMORY_USED_SIZE shows the maximum main memory utilization of the individual system nodes since the last restart.
        • The license main memory utilization is the sum of the values of
        INSTANCE_TOTAL_MEMORY_USED_SIZE for all nodes that are active.
        • Nodes in standby role are not considered. The system view M_LANDSCAPE_HOST_CONFIGURATION can be used to determine if a node is active or in standby role.

        A snapshot measurement of license memory utilization (in GB) can be reproduced with the following SQL
        statement, either using the SQL editor in SAP HANA Studio, or the hdb sql command-line utility:
        SELECT ROUND(SUM(INSTANCE_TOTAL_MEMORY_USED_SIZE) / 1024 / 1024 / 1024, 0) AS
        DATABASE_MEMORY_USED_IN_GIGABYTES
        FROM
        M_HOST_RESOURCE_UTILIZATION RU, M_LANDSCAPE_HOST_CONFIGURATION HC
        WHERE
        RU.HOST = HC.HOST AND HC.INDEXSERVER_ACTUAL_ROLE IN ('MASTER','SLAVE')
        Note that this snapshot measurement shows only the current value of the SAP HANA database, whereas the
        measurement takes the peak values for each month over the last 12 months or since the installation of the
        database, if it was installed within the last 12 months.
        In an MDC system, the SQL statement above returns the global current license memory utilization of the
        entire system. To obtain the current local license memory utilization for a particular tenant database, the
        following SQL statement can be executed using a SQL connection to this tenant database:
        SELECT ROUND((SUM(SM.HEAP_MEMORY_USED_SIZE) + SUM(SM.SHARED_MEMORY_USED_SIZE)) / 1024 / 1024 / 1024,
        0) +
        ROUND(MAX(SM.CODE_SIZE) / 1024 / 1024 / 1024, 0) AS DATABASE_MEMORY_USED_IN_GIGABYTES
        FROM
        SYS.M_SERVICE_MEMORY SM JOIN SYS.M_SERVICES S
        ON SM.HOST = S.HOST AND SM.PORT = S.PORT
        WHERE
        S.COORDINATOR_TYPE != 'STANDBY'
        Note that the sum of memory utilization of all tenant databases is not necessarily equal to the global memory
        utilization. The reason is that the service processes of tenant databases might share resources (shared
        memory and code) with each other. While the shared resources are counted for each tenant database, they
        are considered only once in the global memory utilization measurement.
        SAP HANA database differentiates memory used in BW scenarios and memory used in non-BW scenarios
        for license audit purposes. During the hourly measurements, SAP HANA database first computes the license
        memory utilization as stated above. In a next step, system computes the ratio of the size of the persistent
        data used for BW versus the size of all data stored in the database.
        The value of the license memory measurement is subsequently split in a BW and a non-BW part according
        to this ratio. The computed value for the non-BW part is reported as part of ID 0672 (overall peak) and 0673
        (monthly peak). The computed value for the BW part is reported as part of ID H010 (overall peak) and H011
        (monthly peak).
        • A BW system always stores database content in non-BW schemas, e.g. system information such as
        catalogue tables and statistics information stored by the SAP HANA internal statistics server. As a
        result, even on a pure BW system, license measurement will always report some non-BW usage.""")
    SYSTEMS_NUMBER_NUMBER_USED_METRIC_DEFINED = dedent("""\
        Number of used systems
        The metric is defined as the number of connected active systems to SAP QIM.
        So, the provided measurement module is counting this number for a given period in time.""")
    PUBLIC_SECTOR_CONTRACT_ACCOUNTS_ACCOUNTING_PRODUCT = dedent("""\
        These engines are not relevant in terms of compliance
        The Public Sector Contract Accounting component is the basis for the Public Sector Collection and Disbursement (PSCD) product and the Campus Management (IS-HER-CM) product.
        The number of contract accounts for IS Public Sector is the total number of contract accounts. Contract accounts assigned one or multiple business partners are counted in the same way.
        Number of business partners that, at the time of measurement, have been created in the system and assigned the "Business Partner" role and where the so called blocked-flag for Data Privacy and Protection is not set, so that they can be processed in Public Sector Contract Accounting (IS-PS-CA).""")
    NUMBERS_MEASUREMENT_DATA_SYSTEM_EXTRACTED_VOLUME = dedent("""\
        Extracted data volume (in numbers of NF-e) (NFE Inbound)
        The target information is extracted in numbers of issued and/or received NF-e (Nota Fiscal Eletrônica) in the system. During the system measurement, the data is aggregated over the measurement logic for each unit and entered in the measurement output as numbers of NF-e.
        Threshold value""")
    NUMBER_NOMINATIONS_CORRESPONDING_TRANSPORTATION_PLANNING_DOCUMENTS = dedent("""\
        The number of nominations (transportation planning documents) saved by users in the corresponding system, or the number of HPM quantity conversions related to material movements (since not all Fuel Supply Chain Management Utilities customers use TSW nominations) is counted. A prerequisite for this is the activation of the corresponding business function (COMMODITY_MGMT_&_BULK_ LOGISTIC).
        2. Description of Metric
        The metric from the price list (GW installed capacity -> max. output) cannot be measured (it is a key figure of the power plant), therefore an indicator is used based on the above criteria.""")
    SAP_SINGLE_AUTHENTICATION_METRIC_NETWEAVER_SIGN = dedent("""\
        The metric for SAP NetWeaver Single Sign On is the number of ABAP users who can use one of the authentication methods provided by SAP Single Sign-On.
        When measurement is started, the program checks whether the product (or library) has been activated for Secure Network Communication (SNC) or the Simple and Protected GSSAPI Negotiation Mechanism (SPNego) authentication method, or both.
        Threshold value""")
    LOAN_PRODUCT_CML_CATEGORY_CONTRACTS_NOTE = dedent("""\
        All loan contracts as master data in CML have to be counted. New metrics have to be introduced.
        Requirements
        • Selection of loan contracts used in CML with the internal master data status
        31- application
        32- application withdrawal or Reduction
        33- contract offer
        34- contract offer completed
        35- contract
        37- contract Withdrawal / Application
        38- Planned completed
        12- order (specific to CML product category ‘borrower’s note loan’)
        14- order execution (specific to CML product category ‘borrower’s note loan’)
        16- order settlement (specific to CML product category ‘borrower’s note loan’)
        41- reservation (specific to CML product category ‘borrower’s note loan’)
        42- offer completed (specific to CML product category ‘borrower’s note loan’)
        • Migrated contracts will only be considered if the migration was completed
        • Archived contracts and contracts with the status ‘actually completed’ shall not be counted
        • Selection of the related business partner for the contract (account holder). It shall be the role TR0150 “issuer” for Borrower’s note loan product category and role TR0100 “Main Loan Partner” for all other product categories
        Person => Retail customer
        Organization => Commercial customer
        Group => Retail customer
        • Selection of German mortgage loan contracts by
        A German account identification
        ▪ Company code = DE
        AND Product Category “Mortgage Loan”
        ▪ Mortgage loan product category = 300
        • Audit tool should prepare data for the integrated license audit infrastructure""")
    RECORDS_DELETION_NUMBER_SPARE_PARTS_ELIGIBLE = """Number of spare parts records eligible for processing with SAP SPEC 2000. All material master records with a manufacturer part number maintained on the ‘Basic Data 1’ view and not marked for deletion (no deletion flag set) are counted"""
    CALLS_JIT_NEW_CALL_COMPONENTS_COUNTED = dedent("""\
        The module ISA_AUDIT measures JIT calls within a requested time. Both summarized JIT calls (MABs) and sequenced JIT calls (PABs) are measured.

        Description of Metric
        Sequenced JIT calls are counted every time a new call is created; summarized JIT calls are counted whenever a new components group is added. This does not take into account whether the call is created using EDI or by hand (with transaction JIT1). Creating calls externally (BAPIs) is also evaluated. Whether the table is updated with the calls depends on whether a new number has been fetched from the number range.
        Changes to the call are not counted if no new calls and no new components groups are created. For example, for every sequenced JIT call forecast signal, there is usually a production go-ahead signal. The call is counted when the forecast signal is received; however, the actual go-ahead signal is not counted since it only represents a change to the existing call. Adding components does not cause any changes either (exception: with summarized JIT calls, a new components group is generated, and the number of component groups is updated), and when calls, components groups, and components are cancelled, the corresponding key figure is not reduced.""")
    VEHICLES_MANAGEMENT_VEHICLE_SYSTEM_CREATED_VEHICLE = dedent("""\
        Number of vehicles created in period (regardless of particular process a vehicle goes through):
        1. In the Vehicle Management System (except vehicles created from Dealer Business Management (unit 1112))
        2. In the Dealer Business Management System (1113) or
        3. In the Dealer Business Management System or Vehicle Management System (1111), or both.
        Counted are all vehicles which have been used in any kind of action within the last calendar year. Each vehicle is counted only once per year even if it has been subject of multiple actions during that calendar year.

        In the Vehicle Management System (VMS) vehicles can be searched/created and actions can be used on vehicles. Examples of actions are: Create customer’s orders, Create orders, Sort final customer, and Create vehicles. When a vehicle is created, a GUID appears and the new vehicle with the GUID as its key is written in the vehicle table VLCVEHICLE. It is also possible to create several vehicles in one dialog step.""")
    VEHICLE_MANAGEMENT_VEHICLES_SYSTEM_CREATED_DEALER = dedent("""\
        Number of vehicles created in period (regardless of particular process a vehicle goes through):
        1. In the Vehicle Management System (except vehicles created from Dealer Business Management (unit 1112))
        2. In the Dealer Business Management System (1113) or
        3. In the Dealer Business Management System or Vehicle Management System (1111), or both.
        Counted are all vehicles which have been used in any kind of action within the last calendar year. Each vehicle is counted only once per year even if it has been subject of multiple actions during that calendar year.

        In the Dealer Business Management System (DBM) vehicles can be searched/created and actions can be used on vehicles. Examples of actions are: Assign customer, Create order, and Create vehicle. When a vehicle is created, a GUID appears, the new vehicle with the GUID as its key is written in the vehicle table VLCVEHICLE, and new iObject vehicle data is created.""")
    USER_EMPLOYEE_ESS_DESCRIPTION_METRIC_TWO = dedent("""\
        Description of Metric
        There are two named user types
         Business Expert, Limited Professional User
        o unlimited access to full functionality
         Employee, ESS User
        o restricted to usage within the Employee or ESS User definition""")
    USER_EMPLOYEE_ESS_TWO_NAMED_USER = dedent("""\
        There are two named user types
         Business Expert, Limited Professional User
        o unlimited access to full functionality
         Employee, ESS User
        o restricted to usage within the Employee or ESS User definition""")
    INVOICES_LAST_NOTE_CALENDAR_YEAR_INVOICE = dedent("""\
        Number of invoices processed within the last calendar year with the solution. There are separate counts for invoices in SAP Invoice Management by OpenText and invoices in the OCR add-on Invoice Capture Centre.
        Please implement the note 2397425 to get the new IDs (1175/1176) with more stable results due to change of measurement period from last 12 months to last full calendar year. If you implemented the note already with the version of 2017-04-28, please pay attention to note 2503173.""")
    EMPLOYEE_FILES_MASTER_RECORDS_EMPLOYEES_ACCORDING = dedent("""\
        According to the price list the metric is called employee files. In the measurement module, the number of employee master records is determined and grouped by:
         Active employees
         Inactive employees
        The terms employee files and employee master records are used synonymously.""")
    INVOICES_INVOICE_DOCUMENTS_VIM_WORKFLOW_NUMBER = dedent("""\
        Documents with VIM Workflow
        Number of invoices processed within the last calendar year with the solution. There are separate counts for invoices in SAP Invoice Management by OpenText and invoices in the OCR add-on Invoice Capture Centre.""")
    CUSTOMER_BUSINESS_WEB_USER_BILLER_DIRECT = dedent("""\
        Number of customer account, business partners used by web user logging on to Biller Direct.

        Any web user accessing Biller Direct application, based on the type of backend to be used, there should be customer accounts (for FIAR) or business partner(for FICA) assigned. Each time web user logon Biller Direct to access his assigned customer accounts or business partner, a flag will be set to the accounts.""")
    DISPUTE_SAP_MANAGEMENT_ACTIVE_CUSTOMER_EVERY = dedent("""\
        Every time the measurement module is called it calculates the result from the SAP Dispute Management data on the database.

        The number of active customers is calculated using the database-tables of the SAP Dispute Management.
        An active customer is a customer for whom at least one Dispute Case was created within the last two years.""")
    CREDIT_YEAR_MEASUREMENT_B_NUMBER_PARTNERS = dedent("""\
        Active Credit Accounts
        Every time the measurement module is called it calculates the result from the partner data on the database.

        3. Definition of objects
        The algorithm for the measurement in the credit management
        The number of monitored customers is supposed to be determined, where the nominal members should no longer be taken into account for example after a year.

        Number= Maximum(a, b);
        a = Number of partners which have a creditworthiness or risk class which is not initial with a change date that is in the current or previous year
        b = Number of partners which have a credit limit in at least one credit segment, which is still valid or which has a validity that expires in the current year.

        Name of the function unit FSCM_CR_AUDIT_2""")
    CREDIT_NUMBER_YEAR_PARTNERS_LIMIT_CREDIT = dedent("""\
        Number of active Credit Accounts or business partner in the SAP Credit Management of the last 2 years.
        The algorithm for the measurement in the credit management
        The number of monitored customers is supposed to be determined, where the nominal members should no longer be taken into account for example after a year.
        Number= Maximum (a, b, c);
        a = Number of partners which have a creditworthiness or risk class which is not initial with a change date that is in the current or previous year and has calculated creditworthiness or risk class.
        b = Number of partners which have a credit limit in at least one credit segment, which is still valid or which has a validity that expires in the current year and has a calculated credit limit.
        c = Number of partners for which have a credit limit change request has been created or changed within the last 2 years.""")
    CUSTOMER_DISPUTE_SAP_MANAGEMENT_ACTIVE_ACTIVE = dedent("""\
        Active customer.
        Every time the measurement module is called it calculates the result from the SAP Dispute Management data on the database.
        The number of active customers is calculated using the database-tables of the SAP Dispute Management.
        An active customer is a customer for whom at least one Dispute Case was created within the last two years.""")
    ACTIVE_BUSINESS_WITHIN_SAP_COLLECTIONS_MANAGEMENT = dedent("""\
        Every time the measurement module is called it calculates the result from the SAP Collections Management data on the database.

        The number of active business partners is calculated using the database-tables of the SAP Collections Management.
        For the releases FINBASIS 200 and FINBASIS 300 the active customers within SAP Collections Management are measured.
        An active customer is a customer for whom at least one Promise to Pay was created within the last two years.

        As of release FINBASIS 600 the active business partners within SAP Collections Management are measured. An active business partner is a business partner who has a collection profile assigned, which has a validity period within the last two years. Additionally the business partner has collection items within the last two years.""")
    SOLUTION_ALLOCATION_PLANS_FUNCTION_MODULE_NUMBER = dedent("""\
        When using the solution, so called “Allocation Plans” will be created. The implemented measurement function module /AMR/LICENSE_AUDIT counts the number of “Allocation Plans” per client of a system. Therefore, this number is a good indicator to find out if the solution is in use.
        The solution is counted as “used” if the function module delivers a value >= 100 plans.""")
    MANAGEMENT_ADDITIONAL_LICENSE_WAREHOUSE_WAREHOUSE_PART = dedent("""\
        Warehouse management is part of the standard software; additional license fees are not payable.
        Measurement of warehouse management was implemented at a time when the pricing had not been finalized. The decision to not make an additional license necessary for warehouse management means measurement of the metrics above is obsolete""")
    SMALL_WAREHOUSE = dedent("""\
        Small warehouse (ID 1480/1310): ‘number of deliver items per day’ > 0 and lower or equal 5.000""")
    CHANNEL_NUMBER_TABLE_COMMUNICATION_TIMESTAMP_CLIENTS = dedent("""\
        For all clients of the system the number of warehouses actively using SAP Material Flow System Control is determined based on the telegram exchange/communication channel status. As basis for the determination the table for communication channels per programmable logic controller (PLC) is evaluated. This table contains a timestamp for the last channel start or stop action. If the timestamp field is not empty, then the warehouse number the communication channel belongs to will be considered as being active.
        The measurement does not consider periods.""")
    YEAR_ACTIVE_CUSTOMERS_VENDORS_TABLE_MANY = dedent("""\
        In the period (calendar year or current year), all active customers and vendors are determined and saved in a table.
        The measurement program then calculates how many different customers and vendors are contained in this table. This means that each active customer or vendor is counted only once per year, regardless of how many transactions they have.""")
    ACTIVE_CUSTOMERS_VENDORS_TWO_YEARS_MEANS = dedent("""\
        Number of active customers and vendors paid by means of bank communication within the last two years.
        In the period (last two years), all active customers and vendors are determined and saved in a table.
        The measurement program then calculates how many different customers and vendors are contained in this table. This means that each active customer or vendor is counted only once per two years, regardless of how many transactions they have.""")
    SAP_CHECKS_WHETHER_EXTENDED_PROCUREMENT_FORMERLY = dedent("""\
        Checks whether SAP Extended Procurement (formerly SAP Supplier Relationship Management) is in use or
        not by checking if any of the following Business Objects are created/changed during the last calendar year:""")
    ITEMS_COUNTED_DELIVERY_CATEGORY_ITEM_SEE = dedent("""\
        The number of warehouse request items and material document items for synchronous goods movements (herein: items) processed each working day is counted for the past 12 months. The system counts the number of items or shipments (in the transit warehouse) and the number of active days to calculate the average value per day and warehouse. The sum of all average values from all warehouses divided by 5,000 is the result of the measurement.
        The number of items is determined as follows:
        • All items of item category Standard Item (DLV), Returns Item (RET), and Component (CMP) are counted; Text Items, Value Items, and Packaging Items (item categories TXT, VAL, and PAC) are not counted.
        In the case of hierarchies (such as batch split, kit) only the main items, and not the subitems, are
        counted.
        In delivery groups, the highest items of category DLV / RET count as main items.
        • Outbound delivery items (document category FDO) are counted depending on the item category –
        see above.
        The following processes are regarded as internal processes and therefore not counted:
        o Outbound correction delivery (see the Correction Delivery field on the outbound delivery
        header)
        o Kit creation (see the Production/Production Supply field on the outbound delivery header)
        o Consumption for production (see the Production/Production Supply1 field on the outbound
        delivery header)
        • Consumption posting (outbound delivery) is not counted since payment already occurs at the time of
        staging.
        • Inbound delivery items (document category PDI) are counted depending on the item category – see
        above.
        The following processes are deemed internal processes and are therefore not counted:
        o Inbound correction delivery (see the Correction Delivery field on the inbound delivery
        header)
        o Kit creation (see the Production/Production Supply field on the inbound delivery header)
        o Staging for production (see the Production/Production Supply field on the inbound delivery
        header)
        • Posting change items (document category SPC) are counted depending on the item category – see
        above – provided they were staged for production (see the Production/Production Supply field on the
        posting change header).
        • Production material request items are counted for item category CMP – as described above. The
        item category Component Outbound (OCP) is not counted.
        • Material document items resulting from synchronous goods movements are counted.
        In the transit warehouse process, the number of packages passing through the warehouse is counted by
        adding up the number of inbound items of item category Transit Item (CGO). Outbound delivery items are
        not counted.
        Time period of items and number of active days
        • The time at which the items are moved, such as the goods issue date/time (outbound delivery), the
        initial goods receipt (inbound delivery), or the initial goods movement (posting change), determines
        which time period they belong to.
        • For production material request items, the time at which the items are created determines which time
        period they belong to.
        • An active day/working day is a day on which at least one item is counted.
        1 When counting the number of warehouse request items for production, the system as a rule counts one
        EWM component per request. This is done as described above:
        • Production material request items (item category CMP) are counted.
        • Items staged by means of posting change are counted.
        • Items staged by means of outbound delivery are counted. This corresponds to the following
        processes:
        o Staging of items from an EWM storage location to an ERP storage location
        o Staging of items from an EWM storage location to a different EWM storage location by
        means of outbound delivery and inbound delivery (the inbound delivery is no longer counted)""")
    CALENDAR_NUMBER_DELIVERY_DAY_ITEMS_PER = dedent("""\
        Measurement of use of the SAP Extended Warehouse Management (SAP EWM) application, based on the number of delivery items per warehouse number and per calendar day, averaged over a calendar month.
        The number of small, medium-sized, and large warehouses the customer operates in its EWM system is counted
        for the past 12 months (IDs 1310-1312 counted for the last calendar year). For each warehouse:
        •	All delivery items (that is, outbound and inbound delivery items) in the system are counted.
        •	The time of the goods movement determines the time of a delivery item; that is, the time at which the item is posted as goods issued or goods fully received.
        •	The highest number of delivery items per calendar day is determined for each calendar month in the analysis period, with each active calendar day in the calendar month being analysed. A day with at least one delivery item is considered to be an active calendar day. For each warehouse number, the calendar days are defined by their time zone.
        •	Based on the highest number of delivery items per calendar day counted this way in the analysis period, each warehouse number is classified as small, midsize, or large.
        •	For each client, the number of warehouses in each category that are active in the system is determined.""")
    NUMBER_ARTICLE_RECORDS_SOLUTION_COUNTED_VALUE = """The number of relevant article master records for an ‘SAP Merchandising for Retail’ solution is counted in the system. The number of MAW1 article records whose corresponding MARA-ATTYP value is not SPACE is counted. If this value is greater than 1000, the solution is deemed to be in use. The metric from the price list (customer’s sales) cannot be measured, therefore the above criteria are used as indicator."""
    BLADES_ID_SAP_NETWEAVER_ACCELERATOR_TOTAL = dedent("""\
        ID 1550: The number of blades encompasses all blades in operation that are managed by SAP NetWeaver Business Intelligence Accelerator (SAP NetWeaver BI Accelerator).
        ID 1551: The total main memory of all the blades is added up. The value is measured in gigabytes.
        ID 1552: The total main memory of all the blades (but not the backup blades) is added up. The value is measured in gigabytes.""")
    MEASUREMENT_BW_VOLUME_DATA_OPEN_HUB = dedent("""\
        The function module measures the volume of the data that the BW Open Hub Service and the BW Open Hub Destination extract and transfer between the SAP NetWeaver BW system and third-party systems.
        The affected extractors log the extracted data volume in bytes on a daily basis. During the system measurement, it is aggregated over the measurement period for each client and entered in the measurement log rounded to the nearest megabyte. Relevant for the measurement is the last complete calendar year.""")
    FORMS_CUSTOMER_VALUE_DEVELOPED_DELIVERED_SAP = dedent("""\
        Interactive forms that were either developed by the customer or delivered by SAP and then modified by the customer.
        All interactive forms are counted that were developed or modified by the customer. Only the forms that are used live are counted, which means that forms marked as a “draft” are excluded from the count, as are forms delivered by SAP.
        We use the value of the productive system with the largest number of forms determine the scope of the license. This ensures that the value we use for the evaluation cannot be greater than the actual number of different forms. => The system does not add up the values.
        Threshold value.""")
    ID_METRIC_REPLACED_1843 = """This metric ID has been replaced with ID 1843"""
    ONLINE_ACTIVE_MULTICHANNEL_USERS_COUNTED_NETWEAVER = """Active online multichannel users are counted in the Netweaver Gateway system. Each active online user has at least one corresponding business partner in IS-U & CRM. The default calculation period is ‘C’ (Last calendar year)."""
    VALUES_MANAGEMENT_MEASUREMENT_RECORDS_CUSTOMIZING_ID = dedent("""\
        All records in the system are determined. Records can be assigned tan application such as Public Sector, Financial Services or Case Management if the records model is customized accordingly. This customizing step is optional. If the records model is not customized, “Other” is the default value and ID 2105 contains incorrect values.
        The use of other applications (for example, Dispute, Collections Management) can wrongly generate entries in the tables if customizing was not carried out. Consequently, measurement values with ID 2105 can be created even if Folders Management is not used.

        The values from the measurement with IDs 2101 – 2104 & 2106 are not included in the evaluation of the system measurement, because these are specific values from applications that only reuse SAP Folders Management and do not have to be separately licensed.
        The problem described above regarding missing customizing and incorrect measurement values in ID 2105 was resolved in Note 1798129.""")
    MEASURED_LICENSING_PRODUCT_USED_RESULTS_METRIC = dedent("""\
        ICM Commission on Contract Partners
        There are different licensing models for this product. The licensing model used in your contract determines how the measured results are evaluated. Only if the measured metric is the same as the licensed metric will the measured numbers be used for the evaluation. Otherwise the results will merely be regarded as an indicator that the product is in use.""")
    MESSAGE_SIZE_CALENDAR_MEASUREMENT_MB_PER = dedent("""\
        Measurement of MB Per calendar month over past year (12 calendar months.)
        The message size is determined by the payload size of each message that is successfully processed by the Integration Server (IS) and, in synchronous cases, the size of the response. This also includes the attachments. Mapping steps can cause the message size to vary significantly during the processing of the message in the integration server.""")
    ACTIVE_CAPACITIVE_ID_NUMBERS_RESOURCES_MANAGED = dedent("""\
        The numbers of active and capacitive resources managed with SAP Multi-resource Scheduling within the last calendar year are measured.
        If both, capacitive and active resource planning is in use, the results of ID 2405 and ID 2406 are being summed up.
        Otherwise the count logic would be incorrect due to a program error.""")
    RELEVANT_ENGINES_TERMS_COMPLIANCE_ADAPTERS_INCLUDED = dedent("""\
        These engines are not relevant in terms of compliance - the adapters are included in the standard and are not relevant for measurement.
        According to the SAP Engine Information sheet for this product, these engines are not relevant in terms of compliance.""")
    REQUEST_SIZE_INTEGRATION_SERVER_PAYLOAD_PROCESSED = dedent("""\
        The request size is determined by the payload size of each request that is successfully processed by the integration server (IS) and, in synchronous cases, the size of the response. This also includes the attachments. Mapping steps can cause the request size to vary significantly during the processing of the message in the integration server.
        The request size processed using a particular adapter is determined by the payload size of an XI/PI request in the integration server at the time of the measurement. The size of the request is measured four times while the request is processed in the integration server.
        The measured values are stored in the XI/PI message object. After the request has been successfully sent using the aforementioned metric, the measured values are combined to give the total value of the payload size. These values are then saved specifically for each adapter and used for the system measurement.""")
    SLT_DETECTED_LICENSE_NUMBER_CONFIGURATIONS_DATA = dedent("""\
        If one or many SLT configuration(s) has/have been detected, the function module analyses the type of the connection to determine the appropriate license model for the detected configurations.
        There are basically two options: SLT data transfer scenario usage is covered by a SAP HANA License model, or customer is using a SLT scenario, which requires a full (dedicated) SLT License.
        The Metric will give back two values: The first value reflects the number of scenarios detected which are related ta SAP HANA target DB use case (ID2850), the second value shows the number of detected scenarios, which require a full (dedicated) SLT license to run (ID2851).

        The license measurement function module calculates the number of SLT configurations which deliver data to SAP HANA databases, as well as the number of SLT configurations which deliver data to destination, which require a SLT full license.""")
    RELEVANT_PRODUCTS_PLANNING_SNP_ACTIVE_NUMBER = dedent("""\
        The relevant number of locations is determined in the following way:
        - only liveCache-relevant clients are considered
        - location is assigned to the active model (“000”)
        - not marked for deletion
        - location is a plant, DC, customer
        The relevant number of products is the maximum of used products in Supply Network Planning (SNP) and Demand Planning DP. The number of products is determined in the following way:
        Supply Network Planning (SNP) relevant products:
        - assigned to the active model („000“)
        - not marked for deletion
        - marked as SNP relevant
        - at least one of the „Demand Profile“, „Supply Profile“ or „Deployment Profile“ fields are not empty.
        Note: Supply Network Planning is count only if you have at least one SNP relevant active order in the system. (It is checked via table /SAPAPO/ORDKEY for an entry which is active and SNP relevant.)
        Demand Planning (DP) relevant products:
        The number of different products which are used in not SNP relevant active basis type Planning Object Structures.""")
    SYSTEM_ILM_RETENTION_USED_OBJECT_DATA = dedent("""\
        Retention Management
        The measurement takes place in the live system in which SAP ILM is used, for example, in an SAP ERP 6.0 EHP6 system. The measurement is done in the productive system which uses ILM. Checks are carried out to
        determine whether ILM functions were used actively. If at least one ILM-enabled archiving object is in use, the ILM audit measurement function determines the database size in gigabyte. During the license calculation, this gets converted into terabyte.

        Note: The license fee for some legacy contracts is calculated based on the system database size in gigabytes.

        2.2 System Decommissioning
        The measurement takes place in the ILM Retention Warehouse System. Data that was transferred from a decommissioned system to the ILM Retention Warehouse using transaction ILM_TRANS_ADMIN is taken into account.

        2.3 ILM-Managed Objects
        Irrespective of the ILM scenario used, the measurement module always also determines the number of data objects that were managed using SAP ILM.
        Note: This criterion is only analysed for existing contracts in which only the number of ILM-managed objects is used to calculate the license fee.

        For clarification: Metric “Managed Items” synonyms with the metric “Managed Objects”.

        Definition of ILM-Managed Objects
        All objects of each client in the system are counted that were managed using SAP ILM within the last three complete calendar years and that therefore meet at least one of the following criteria:
        • The data object (document) was archived using an archiving object that is registered in the Information
        Retention Manager (IRM) and for which a complete rule set with live rules is available.
        • The data object was included in a snapshot that was generated using an archiving object that is registered in the Information Retention Manager (IRM) and for which a complete rule set with live rules is available.
        • The data object was destroyed using the corresponding ILM function.
        • The object is a reference to a document or print list that was stored using Archive Link. In addition, a complete rule set exists in the IRM with live rules for the object type to which the reference belongs.

        When SAP ILM is used, the number of ILM-managed objects can vary from year to year. For example, SAP ILM processes a huge volume of data at once when a system is decommissioned. To even out these variations, the system calculates the average objects over the last three complete years. This value is then returned as the number of ILM-managed data objects per client.

        The measurement program calculates the amount of “ILM-managed objects” incorrectly. Please implement the note 2272617.

        Retention Warehouse System or not
        To identify the system is used as Retention Warehouse system to load the extracted data and use reporting capabilities. This would also help us to identify that it is not a Retention Manager system used for legal compliance requirements. A check on the number of systems decommissioned is measured. Even 1 system is extracted into this system, this system would be categorized as Retention Warehouse system.

        2. 6 Data Controller Rule Framework (Rule Generator)
        To identify if data controller rule framework is actively used in the system. A check on number of active
        business rules is considered.""")
    ENGINE_RELEVANT_TERMS_COMPLIANCE_USED_INDICATOR = """This engine is not relevant in terms of compliance - it can only be used as an indicator of possible use."""
    USERS_NUMBER_STANDARD_ENVIRONMENTS_USING_BW = dedent("""\
        The measurement covers ‘standard’ and ‘embedded’ models respectively.
        • Measurement of the Standard model provides:
            number of Standard environments
            number of all users that access Standard environments (whether professional or standard user)
            number of users using consolidation functionalities
            number of users using general planning functionalities
            list of distinct users who accessed standard environments in the ways mentioned above
        • Measurement of the Embedded models provides:
            Total number of Embedded environments plus the number of BW workspaces that contain a plannable provider and are not authored by any environment
            Total number of all users who access BW via the INA-protocol (i.e. users using the EPM add-in or web client either during planning or reporting), plus those who access BW   via BICS referring to a modelled environment and those who open a planning session on BW workspaces
            number of users using consolidation functionalities
            number of users using general planning functionalities
            list of the distinct users who accessed BW in the way mentioned above

        The function module RSBPCA_NW_AUDIT will return the sum of ‘standard’ and ‘embedded’ environments and the distinct count of the collected list of standard users and professional users from standard model and embedded model.""")
    SERVICE_CRM_COUNTING_SAP_TRANSACTIONS_CUSTOMER = dedent("""\
        The service business is being documented in the SAP CRM system with so called service transactions or inquiries. Each of them is representing a single process step or a complete process depending on the customer’s configuration.
        The idea is to measure the usage of the SAP CRM Service, which is easiest modelled by counting the number of service transactions per year.
        Technically all service transactions except the CRM Case are based on the so called “One Order” framework. Therefore, all Service related units counting is being done with the same function call, except for the CRM Case.
        The counting is based on the criteria of SAP delivered object types defined in the business object repository (aka “BOR objects”); in practice these BOR objects are not touched or modified during customer implementation projects. Therefore, the counting results are reliable and can be easily verified by the customer.""")
    METRIC_NOTE_MEASUREMENT_CURRENCY_VALUES_SALES = dedent("""\
        The measurement in the CRM Sales area is divided into two main blocks: opportunity management and sales order processing.
        Opportunities offer the possibility to enter an estimated value of the potential deal together with a currency unit. The measurement adds up all the values grouped by currency and then looks up the conversion rates as defined in the system settings (e.g. table TCURR). All values are then converted to currency Eur[EUR]. Values without valid currencies are ignored by measurement. So are values in currencies with missing conversion rates. For technical data type reasons, the maximum value of metric ID 3181 being measured per year is 2.1 billion EUR.
        The metric 3181 will be replaced by the metric 3182 with note 2137366.
        The second building block is the sales orders. These are counted per year. Sales quotes are not considered.
        The metric 3180 will be replaced by the metric 3183 with note 2240629. It is important to implement note 2224433 first and then note 2240629.""")
    MARKETING_AREA_NUMBER_CAMPAIGNS_PER_YEAR = dedent("""\
        In the Marketing area there are also three building blocks, one being the marketing transactions, the
        second being the customers marketed to and the third being the contacts (BPs) who didn’t reject
        marketing permissions.
        The first one counts the number of marketing campaigns and market development funds created per
        year. These are two different types of the same core object “marketing project”, i.e. marketing campaigns type and market development funds type.
        The second area measures the number of customers that are assigned to the marketing objects campaigns and loyalty programs per year.
        The third area measures the number of contacts (Business Partners) per year, who didn’t reject marketing permissions""")
    INTERACTION_EVERY_PHONE_CALLS_INCOMING_EMAILS = dedent("""\
        Every interaction, e.g. phone calls or incoming emails in the SAP CRM Interaction centre is automatically documented in a so-called interaction record. The metric counts the number of interaction records per year.""")
    USERS_ID_NUMBER_FUNCTIONALITIES_STANDARD_3157 = dedent("""\
        The measurement covers ‘standard’ and ‘embedded’ models respectively.
        • Measurement of the Standard model provides:
        o number of Standard environments
        o number of all users that access Standard environments (whether professional or standard user)
        o number of users using consolidation functionalities
        o number of users using general planning functionalities
        o list of distinct users who accessed standard environments in the ways mentioned above
        • Measurement of the Embedded models provides:
        o Total number of Embedded environments plus the number of BW workspaces that contain a plannable provider and are not authored by any environment
        o Total number of all users who access BW via the INA-protocol (i.e. users using the EPM add-in or web client either during planning or reporting), plus those who access BW via BICS referring to a modelled environment and those who open a planning session on BW workspaces
        4/ 9
        o number of users using consolidation functionalities
        o number of users using general planning functionalities
        o list of the distinct users who accessed BW in the way mentioned above
        .
        The function module RSBPCA_NW_AUDIT will return the sum of ‘standard’ and ‘embedded’ environments and the distinct count of the collected list of standard users and professional users from standard model and embedded model.
        Professional vs. Standard Use
        Metric ID 3157 and 3158 are the replacement of the ID 3156. The initial value of 3157 and 3158 is 0. As the counting of these two IDs is based on the usage of Planning and Consolidation, the values of 3157 and 3158 are not fully counted when users just start to use Planning and Consolidation. The reasonable values for 3157 and 3158 should include all the BPC users after running Planning and Consolidation for 12 months. Alternatively, whenever the sum of 3157 and 3158 is greater or equal to that of 3156, you can also consider it a start time to use metric ID 3157 and 3158.
        Examples:
        • Pricelist 2016: The two products SAP Business Plan & Cons, vers f SAP NetWeaver (BPC), Prof Ed and SAP Business Plan & Cons, vers f SAP NetWeaver (BPC), Std Ed have been licensed. In this case the metric IDs 3157 and 3158 are relevant for the evaluation.
        • Pricelist 2013: BA&T SAP Business Planning & Cons, vers f SAP NetWeaver (BPC) has been licensed. The metric ID 3155 is relevant for the evaluation
        Consolidation vs. Planning:
        Metric ID 3240 and 3241 respectively counts professional and standard users using consolidation functionalities, while metric ID 3242 and 3243 respectively counts professional and standard users using general planning functionalities. Consolidation functionalities covers all the activities you perform in Journal, Controls, Controls Monitor, Ownership Manager and Consolidation Monitor. Besides them, other functionalities in BPC are treated as planning functionalities.
        As the Planning and Consolidation Application has different licensing models, the licensing model used in your contract determines how the measurement results are evaluated. Only when the measurement metric is the same as the licensed metric, the measured numbers can be used for evaluation. Otherwise, the measurement results will only be taken as an indicator indicating that the product is in use.
        S/4HANA:
        SAP BOBJ Plan & Cons addon S/4H: Metric ID 3151 is the sum of metric IDs 3157 and 3158. It is calculated only for BPC Optimized, i.e. for a BPC embedded into S/4.
        5/ 9
        Deleted/Expired/Locked Users:
        Metric ID 3152, 3153 and 3154 count deleted/expired/locked users (generally called “inactive users”) who have an access log record during the past 12 months. For the Planning and Consolidation users, ID 3154 counts the inactive users who have an access log record but don’t have a date stamp. ID 3152 and 3153 counts the inactive users who have both access log and date stamp entries.""")
    DEFINED_DATABASE_TABLE_CUSTOMER_AIF_DATA = dedent("""\
        AIF-Namespaces: AIF-Namespaces are used for logical structuring of objects and configurations. AIF-Namespaces are defined in database table /AIF/T_NS. A Customer AIF-Namespace is one, that is not starting with ‘/’.
        AIF-Interfaces: An AIF-Interfaces represents some entity like BAPI, WebService, qRFC etc., which is monitored/developed by/within SAP AIF. It contains all the data required for processing/monitoring a data message. On an interface level, authorization rights can be organized and performance can be measured. AIF-Interfaces are defined in database table /AIF/T_FINF.
        AIF-Message: An AIF-Message represents a specific call of an AIF-Interface, e.g. a BAPI-Call, a WebService-Call, etc. It usually contains the input/output data, when the call happened and whether it was successful or not. Each AIF-Message is recorded in a Single Index Table, which can be freely defined for each AIF-Interface and which is stored in database table /AIF/T_INF_TBL, field MSG_TBL.
        For Unit 3250 (AIF Customer Interfaces) all AIF-Interfaces, which are in a customer AIF-Namespace, are counted. For Unit 3251 (AIF Customer Messages (Monitoring only)) all AIF-Messages of AIF-Interfaces, which are in a customer AIF-Namespace, are counted.""")
    SYSTEM_NUMBER_EXISTING_CONTACT_BEST_RECORDS = dedent("""\
        The number of existing contact best records in the system.
        • A usage indicator indicates that a SAP hybris Marketing Application has been activated after the
        system installation in step ‘Post-Installation’""")
    USAGE_PRODUCTIVE_APPLICATION_NUMBER_INDICATOR_SYSTEM = dedent("""\
        A usage indicator indicates that a SAP hybris Marketing Application has been activated after the
        system installation in step ‘Post-Installation’.
        a) Data Management Application
        The usage of the Data Management Option is ascertained by default.
        b) Acquisition Application
        The productive usage of the Acquisition Option is ascertained. That is, the usage indicator is set to
        ‘1’ if the number of executed campaigns in the productive customer system that are read from
        2/3
        database table CUAN_D_MKTORC_RT, considering only campaigns with life cycle active, stopped
        or completed, is higher than 10.
        c) Segmentation Application
        The productive usage of the Segmentation Option is ascertained. That is, the usage indicator is set
        to ‘1’ if the number of non-manual target group rebuilds in the last 365 days in the productive
        customer system is higher than 500. The number is read from database table CUAN_D_TG_LOG
        considering only target group actions with attribute ACTION = ’04’ and attribute TRIGGER =
        'CUAN_INITIATIVE' OR 'CUAN_TARGET_GROUP_EXPORT' OR
        'CUAN_TARGET_GROUP_API_EXT_HUB'.
        d) Recommendation Application
        The productive usage of the Recommendation Option is ascertained. That is, the usage indicator is
        set to ‘1’ if the number of recommendation impressions read from database table
        PRECO_D_TRACK in the productive customer system is higher than 1 000.
        e) Insight Application
        The productive usage of the Insight Option is ascertained. That is the usage indicator is set to ‘1’
        if either the number of KPI values read from database tables CMO_KPI_VALUES or the number of
        flexible margin decompositions read from database table CUAND_CVI_FMD_SD in the productive
        customer system is higher than 1._x000D_""")
    FINANCIAL_OBJECTS_COUNTED_INDEPENDENTLY_PERIOD = dedent("""\
        Financial objects
        Are counted independently of the period""")
    PERIOD_MODULE_COUNTS_HEDGES_HEDGE_OVERLAPS = dedent("""\
        Hedges (B-HA) The module counts hedges by period. Each hedge is counted whose validity period overlaps with the period. The module counts all hedges that meet both the following criteria: The hedge has the status 01 Created and the time period between its planned designation date and its planned de-designation date overlaps with the period.""")
    TRANSACTIONS_FINANCIAL_MODULE_PERIOD_COUNTED_FINANCIAL = """Financial transactions The module counts financial transactions by period. Each financial transaction is counted that is active in the period. The module calculates the total number of financial transactions for all company codes. The Commodity product types are not counted."""
    SERVICE_CRM_USER_USERS_BUSINESS_OBJECTS = dedent("""\
        The time period is the last full 12 months (the 12 months preceding the current month).
        The number of distinct users is counted that have business objects saved, in other words created or changed. Each user is considered as active that has one object saved at least within the time period.
        In CRM Sales, business objects are sales orders and opportunities.

        In CRM Service, business objects are service requests, master service requests, service order quotations, service orders, service confirmations, customer complaints, returns, repairs, service contracts, service agreements, service plans, service change notifications, warranty claims, and knowledge articles.
        Objects are counted when they are saved. The counters are updated per user and calendar month and written to a table. This table is read in the license audit.

        Users can be classified by whether they have full or limited access to the applications. The classifications are taken into account when the metric ID is determined during the evaluation. Classification can be maintained by IMG activity Customer Relationship Management
         CRM Cross-Application Components
         Classify User Access for License Auditing or in maintenance view CRMV_LIC_USER.

        For users which are working exclusively with the products CRM Sales or CRM Service, no Named User license is required.
        However a Named Users has to be created in the user administration for these users. They should be classified with the user type CRM Engine User (ID 96) which is free of charge.

        The Unit IDs 3350, 3351, 3355 and 3356 might deliver incorrect results and are therefore set to “Not relevant”. Please see note 2289260 for more details. The “not relevant” IDs have been replaced, please see table below.""")
    CREATED_YEAR_OBJECTS_COUNTRY_SYSTEM_NUMBER = dedent("""\
        The function calculates the total number of created traceable objects per year. A traceable object is either a
        serialized item, a serialized container or a lot object. Additionally, the usage of country packages is
        determined based on regulatory reporting events that are created.
        The logic for the counting is as follows:
        Metric 3415: Traceable objects created in the last completed calendar year
        • If any of the above-mentioned objects are created in the system, the according additional count is
        recorded to the current year statistics.
        • Objects archived or deleted do not influence the count of created objects.
        Metric 3416: Number of Country Packages used
        • For each country package the number of created reporting events in a year are recorded. This
        allows the measurement to determine how many different country packages are used within a year.
        All clients in the system and all productively deployed systems are considered. The measurement is done
        per system.""")
    ACTIVE_ENTRY_MEASUREMENT_CALCULATES_NUMBER_ENTRIES = dedent("""\
        The measurement calculates the number of active entries in the TMVF customizing table (“Define Checking
        Groups”). An active entry is indicated as “Advanced ATP” = “Active”. At least one active entry in the
        productive customer system strongly indicates the usage of the aATP functionality.""")
    PRODUCTS_MRP_COUNTED_NUMBER_PER_PLANT = """Measurement is based on the number of products (per plant or MRP area) that are planned using the demand-driven methodology. Specifically this means all the products (per plant or MRP area) that use MRP procedure ‘C’ are counted as demand-driven products. The products which have at least one stock level entry for the last calendar year are counted with ID 3424 and additionally the overall number of products which are planned using demand-driven methodology are counted with ID 3425."""
    BW_VALUE_CALCULATED_DATA_METRIC_4003 = dedent("""\
        The metric 4003 measures the memory consumption of a BW/4HANA system in the unit GB. Consideration is given to temporary computation, column-based and row-based tables.
        This value is the same as the BW Size visible in the SAP HANA Studio
        As of initial release the value is calculated as follows:
        In a first step the disk size of BW data and non BW data is calculated with statement 1.""")
    COUNTED_TABLE_ITEMS_SAP_LINE_ORDER = dedent("""\
        METRIC DESCRIPTION
        All Digital Access Documents in the last complete calendar year will be counted. Further details can be found
        on the SAP Digital Access Help Portal.
        Sales Order Document Items (ID 4031 - 4034)
        • For sales orders, sales contracts and sales quotations, all line items (table VBAP) are counted.
        • For sales scheduling agreements, all releases are counted (table VBLB).
        Purchasing Document Items (IDs 4041 – 4043)
        • Purchase order items, that is, relevant line items in table EKPO with BSTYP = ‘F’
        • Purchase Requisition, that is relevant line items t in table EBAN
        • Purchase Schedule Agreement Item release, that is relevant line items in table EKEK
        Invoice Document Items (ID 4051 - 4053)
        • For billing documents, all billing document items created by billing document transactions are
        counted. In SAP S/4HANA, items of billing documents (table VBRP) are counted. Relevant billing
        documents are invoices, credit memos, debit memos, pro forma invoices, intercompany invoices and
        intercompany credit memos
        • For billing document requests, all billing document request items created by billing document request
        transactions are counted. In SAP S/4HANA, items of billing request documents (table VBRP) are
        counted.
        • For supplier invoices all types of items of posted invoices are counted. Preliminary invoices (e.g.
        parked, parked as completed, held invoices) are not considered. Also reversals of invoices are
        considered (items of reversed invoice are counted). Invoice items are stored in the following tables:
        • RSEG – Items with reference to a purchasing document
        • RBCO – Direct postings to a G/L account or to an asset
        • RBMA – Direct postings to a material
        Manufacturing Document Items (IDs 4061 – 4063)
        The Production Order and Process Order behave identically in regard to logging and are named
        "Manufacturing Order". Only the Manufacturing Order itself is counted, Items, Operations and Confirmations
        of the Manufacturing Order are not counted.
        In Manufacturing the following objects are counted:
        • Manufacturing Orders that were created by external interfaces or by converting a Planned Order
        which was created by external interfaces. (Table AUFK & AFKO)
        • All confirmations for Repetitive Manufacturing (REM) that were created externally are counted. It
        does not matter if they are for warehousing, Kanban, Assembly or Production Lots. (Table BLPK)
        4/9
        Material Document Items (ID 4071)
        • In SAP S/4HANA, line items of the Material Movement Document (table MATDOC) are counted.
        • In SAP ERP, line items of the Material Document are counted (table MSEG).
        • The counted material document line items will be multiplied with factor 0.2 in the evaluation (SAP
        internal) according to the pricing definition. In the measurement log (via TA USMM or LAW) the
        unweighted number of material document line items are visible.
        Quality Management Document Items (IDs 4081 – 4084)
        • All Defects are counted (table QMFE).
        • All Quality Notifications are counted regardless of the number of items, causes, tasks or activities
        included in each quality notification (table QMEL).
        • All inspected results are counted: In SAP S/4HANA and ERP, items of the QAMR and QASR (table)
        are counted.
        Service & Maintenance Document Items (IDs 4091 – 4097 and 4121 and 4123)
        • For Maintenance Orders: In SAP S/4HANA as well as in SAP ERP, line items in table ‘AUFK’ with a
        maintenance relevant order type are counted These order types can be identified in table T350:
        Order types with initial value in field ‘SERVICE’ are relevant.
        • For Maintenance Notifications: In SAP S/4HANA as well as in SAP ERP, line items in table ‘QMEL’
        with a maintenance relevant notification type are counted. These notification types can be identified
        in table TQ80: Notification types with values ‘01’ or ‘02’ or ‘03’ in field ‘HERKZ’ (Notification Origin)
        are relevant.
        • For Maintenance Confirmations: In SAP S/4HANA as well as in SAP ERP, line items in table ‘AFRU’
        for orders with a maintenance relevant order type are counted These order types can be identified in
        table T350: Order types with initial value in field ‘SERVICE’ are relevant.
        • For Service Orders: In SAP S/4HANA as well as in SAP ERP, line items in table ‘AUFK’ with a
        service relevant order type are counted These order types can be identified in table T350: Order
        types with value ‘X’ in field ‘SERVICE’ are relevant.
        • For Service Notifications: In SAP S/4HANA as well as in SAP ERP, line items in table ‘QMEL’ with a
        service relevant notification type are counted. These notification types can be identified in table
        TQ80: Notification types with values ‘04’ or ‘05’ or ‘06’ in field ‘HERKZ’ (Notification Origin) are
        relevant.
        • S/4 Service Notification, is the object where the requests for Services to be performed are stored. In
        order to execute this request, it needs to be qualified into a valid S/4 Customer Service Order. In
        SAP S/4 Customer Management, header along with line items (CRMS4D_SERV_H,
        CRMS4D_SERV_I) of the Service Notification are counted for all Order types with value of field
        OBJTYPE_H as BUS2000223 in the table CRMS4d_SERV_H
        • For Service Confirmations: In SAP S/4HANA as well as in SAP ERP, line items in table ‘AFRU’ for
        orders with a service relevant order type are counted These order types can be identified in table
        T350: Order types with value ‘X’ in field ‘SERVICE’ are relevant.
        • For Warranty Claims: In SAP S/4HANA and in SAP ERP the number of Warranty Claim headers are
        counted which can be identified by table PNWTYH.
        5/9
        • For Service Order & Confirmation transactions, the records created in the S/4 Customer
        Management by external interfaces are counted: In SAP S/4 Customer Management, header along
        with line items (CRMS4D_SERV_H, CRMS4D_SERV_I) of the Service Order and Confirmation are
        counted. These Order types can be identified in with value of field OBJTYPE_H in the table
        CRMS4d_SERV_H: BUS2000116 is for Orders and BUS2000117 for Confirmations.
        Financial Document Items (ID 4101)
        • In SAP S/4HANA, items of the Universal Journal (table ACDOCA) are counted.
        • In SAP ERP, items of the New General Ledger Accounting are counted if the New G/L is active
        (table FAGLFLEXA and other New G/L line item tables). If classic G/L is used, FI document items
        are counted instead (table BSEG)
        • The counted document items will be multiplied with factor 0.2 in the evaluation (SAP internal)
        according to the pricing definition. In the measurement log (via TA USMM or LAW) the unweighted
        number of document items are visible.
        Time Management Document Items (ID 4111 – 4112)
        • For Time Sheet documents: In SAP S/4HANA and SAP ERP, all newly created Time Sheet Records
        (table CATSDB are only counted.
        • For Time Management documents: All Time Management Records are counted in SAP ERP
        systems only. The following infotypes are counted:
        o Absences (infotype 2001) stored in table PA2001
        o Attendances (infotype 2002) stored in table PA2002
        o Subsitutions (infotype 2003) stored in table PA2003
        o Remuneration (infotype 2010) stored in table PA2010""")
    CREATED_ONE_SEVERAL_DOCUMENTS_PROVIDER_PURCHASE = dedent("""\
        When a Purchase document is created, an entry is made in the transparent table
        TUCNTRAW. In this table, an entry is created per document type, day, application server, and work process ID. This entry includes a counter for the number of documents created. The measurement program does not distinguish between externally (anonymous) or internally created sales documents. Externally created sales documents are those orders that are not entered by a Named User.
        The data from TUCNTRAW can be consolidated in table TUCNT using function
        SLIM_CNT_CONSOLIDATE_COUNTERS. In TUCNT, the documents are counted per
        document type and date.
        The following scenarios can be created:
        􀁸 Several items in one shopping basket from one provider
        􀁯 one purchase order is created
        􀁸 Several shopping baskets, each with one item, from one provider
        􀁯 several purchase orders are created
        􀁸 Shopping basket with several items from several providers
        􀁯 several purchase orders are generated for each provider. If the basket contains several products from one provider, however, these are all included in the same purchase order.""")
    INFORMATION = """No Information"""
    TYPES_DOCUMENT_SALES_ORDER_TYPE_ORDERS = """The individual document types (such as sales order and delivery schedule) are identified through the sales document type, which classifies the different types of documents. This sales document type is maintained in Customizing for order types (table TVAK, transaction VOV8), and is assigned to all order types. The count of orders is in process while creating orders."""
    EXTERNALLY_CREATED_DOCUMENTS_RELEVANT_TERMS_COMPLIANCE = dedent("""\
        Only externally created documents are relevant in terms of compliance.
        The engines are unable to distinguish between externally (anonymous) or internally (named user) created documents.
        The metrics counted can only be considered for consistency checks of the document types.""")
    TYPES_DOCUMENT_SALES_ORDER_TYPE_INDIVIDUAL = dedent("""\
        The individual document types (such as sales order and delivery schedule) are identified by the sales document type, which classifies the different types of documents. This sales document type is maintained in Customizing for order types (table TVAK, transaction VOV8), and is assigned tall order types.""")
    SALES_USE_APPLICATION_SALES_ID_BACKGROUND = dedent("""\
        The application “Sales and Service Order Processing” has application ID 5250.
        Example: In a given period, sales document types "Sales order" and "Return" are created in the background using an IDoc interface (EDI). The number (sum!) of these documents is specified using metric ID 5257. This is because sales orders and returns sales documents are relevant for compliance, and because "IDoc" is a background scenario).

        Threshold: The measurement function described serves only to ascertain whether the product is in use or not. If the measured value is equal tor greater than the threshold, then the engine is deemed in use.

        *In particular cases it might be used as an indicator (whether the product is in use or not). This would have to be handled from case to case.""")
    TRANSACTIONS_UNIQUE_NUMBER_CREATED_AGREEMENT_CONTRACT = dedent("""\
        Transactions are folders/cases with a unique number created during an Agreement contract year, under which legal content is managed
        The terms “Transactions” and “Records” are used synonymously.""")
    RECORDS_ACTIVE_LEGAL_TRANSACTIONS_STATUS_TRACK = dedent("""\
        Active Records are those legal transactions which have a status ‘On Track’, ‘Pending’ or ‘Open
        Issues’ at the current point of time.
        The terms “Transactions” and “Records” are used synonymously.""")
    USE_RENTAL_COMMERCIAL_NUMBER_PRICE_BASIS = dedent("""\
        The price basis for classic SAP Real Estate Management is rental units or area*. The price of residential rental units (residential use) is calculated per 1,000 rental units. For commercial real estate (commercial use), customers pay per 100,000 m2 or 1,000,000 ft².
        * Since 2002, Real Estate for commercial use has been sold on the basis of users. Therefore, the area value has become obsolete for measurement purposes.
        The price basis for Flexible Real Estate is the number of rental objects (residential use), the number of users (commercial use), or the number of parcels (LUM). From SAP Release ECC 6.0, it is also possible to calculate prices according to the number of system users who used RE-FX transactions.
        Since 2021 the name for the product was changed to SAP S/4HANA contract, lease and real estate management with this the price of commercial and corporate use is calculated per the numbers of objects. The object which are counted are building, land, space and contract.""")
    ACCOUNT_HOLDER_BUSINESS_ACCOUNTS_ACCOUNT_ROLE = dedent("""\
        All affiliated companies and subsidiaries that are stored in the role Account holder (business partner) are determined. The relationship table is read from current account to business partner, and the total for role type Account holder is output for all clients (total per client). This means determining how many business partners have been created for accounts in the role Account holder. If business partners run 20 accounts as an account owner, they are counted only once, so the number of accounts per account owner is irrelevant. The module counts all accounts with the role Account holder (Relationship: Current account – Business partner). Prerequisite is that the Account holder is active. The module does not include inactive, deleted or not released Account holders. Number of affiliated companies and subsidiaries that run accounts.
        All affiliated companies and subsidiaries that are stored in the subcomponent Account holder (business partner) are determined.
        The relationship table is read from current account to business partner, and the total for role type Account holder is output for all clients (total per client).
        This means determining how many business partners have been created for accounts in the role Account holder.
        If business partners run 20 accounts as an account owner, they are counted only once, so the number of accounts per account owner is irrelevant.""")
    SAP_USER_USERS_LICENSE_ID_ENGINEERING = dedent("""\
        Number of users who have logged on to the system through the relevant CAD system on at least three days in the 12 months up preceding the license audit.

        There are three different products which use a very similar license mechanism:
        2.1 CAD-Desktop
        Unit ID 7500 – 7512
        To be able to use the CAD integration, users of the CAD system as an external program have to call transaction CDESK to log on to the SAP system. The license audit program logs the date and user, and calculates the number of users who have logged on at least three different days over the last 12 months.
        2.2 SAP Engineering Control Centre
        Unit ID 7515 – 7594, 7612
        To be able to use the CAD integration, users of the CAD system as an external program have to use SAP Engineering Control Centre (ECTR) to log on to the SAP system. The license audit program logs the date and user, and calculates the number of users who have logged on at least three different days over the last 12 months.
        Rules (see also coding CAD_AUDIT, RFC_CAD_LOGIN):
        • If a user logs on, only to SAP Engineering Control Centre, unit ID 7522 (SAP Engineering Control Centre Standard) is logged.
        • If a user logs on and starts the AutoCAD-(7515) or AutoCAD-Electrical-Integration (7593), unit ID 7522 is tracked.
        • If a user uses 7516-7521, 7524 or 7580-7592 or 7594, unit ID 7523 (SAP Engineering Control Centre Professional) is logged.
        • If a user uses a CAD integration (with the ECTR Connector Interface) that is not listed above, this is also logged as unit ID 7523 (SAP Engineering Control Centre Professional).
        • Note that the license audit measures either 7522 or 7523 for each user. If there are two entries (7522 and 7523) for the same user, only 7523 (SAP Engineering Control Centre Professional) is measured.
        • The usage of the new function „Asset Browsers“ (additional window to display Asset Management Objects Functional Location and Equipment) requires the license SAP ECTR Professional.
        • The usage of the new function „Product Structure Window“ (additional window to display Product Structures) requires the license SAP ECTR Professional.
        2.3 TDM Integration
        Unit ID 7610, 7611
        7610: Each time data is transferred via the integration interface, an entry is inserted or modified in the database table /AIFECC/DB_USERS (the table with the user activities).
        7611: Each time Windchill connects to the SAP System the Function Module /AIFWT/CREATE_AUDIT_DATA is called and the concurrent and registered users in a period is inserted into the database table /AIFWT/DB_AUDIT (concurrent and registered windchill users).""")
    ID_DUE_TA_PROGRAMMING_ERROR_USE = """Due ta programming error, use of HR Organizational Management wrongly results in entries being generated in the tables. Consequently, a measurement value with ID 7551 or ID 7552 can be created even if SAP Learning Solution is not used. New metric ID 7554"""
    PERSONS_UNIQUE_COURSES_PERIOD_ASSESSMENT_LEARNER = """The audit program will calculate the total no. of unique bookings made to courses in SAP Learning Solution in the current year (period of assessment). Though a learner might have participated in several courses during the assessment period, he/ she will be counted only once. Each unique bookable object including persons, contact persons, external persons, applicants, business partners, candidates, users and any other object types that are used as learners, will be counted as one learner using the system."""
    PERSONS_CREATED_SPECIFIED_PERIOD_REPORTER_REPORTERS = dedent("""\
        In component extension for SAP EHS Management, the number of persons who created incidents within a specified period is measured.
        2. Description of Metric
        Regardless of client, all
         Incidents
         Near misses
         Safety observations
        that were created in a specified period are selected.
        For these objects, all involved persons with the “Reporter” role are determined; disjunctive Reporters are counted.
        The Reporter is a field in the application. It is not necessarily the system user who created the data set. Reporters are usually HR users or business partners; but they can also be system users or arbitrarily entered persons.""")
    USERS_CREATED_ASSESSMENTS_SPECIFIED_PERIOD_TIME = dedent("""\
        In component extension for SAP EHS Management, the number of users that have created risk assessments / risks in a specified period of time is counted.
        2. Description of Metric
        Irrespective of client, the metric selects all
         Risk assessments
         Risks
        that were created in a specified period of time.
        It determines the creator of each object and counts these users individually.""")
    MEASUREMENT_CREATED_CHANGED_MASTER_PERIOD_POSTED = dedent("""\
        Posted Specifications (Transaction CG02):
        The number of new and changed specifications is determined. If the same specification is changed in multiple database transactions, it is counted separately each time. Saving the specification triggers the count.
        The measurement program receives information about how many changes were made to specifications.
        Posted Dangerous Goods Master Records (Transaction DGP2):
        Each dangerous goods master data record that is filled, distributed, or entered manually is treated as an active dangerous goods master data record. Records are differentiated by validity period.

        All new or changed dangerous goods master data records in a period (calendar year or current year) are
        determined and stored in a table.
        The measurement program receives information about how many changes were made to the dangerous
        goods master.
        Posted Working Areas (Transaction CBIH02):
        The number of new and changed working areas is determined. If the same working area is changed in
        multiple database transactions, it is counted separately each time. Saving changes to the working area
        triggers the count.
        The measurement program receives information about how many changes were made to working areas.
        Created Disposal Documents (Transaction WAM02):
        The number of disposal documents created in a year is counted. Each document is counted when it is
        created.
        All disposal documents created in a period (calendar year or current year) are determined, for example,
        disposal documents created from other documents or documents created manually. This data is then stored
        in a table. The measurement program receives information about how many disposal documents were created,
        that is, how many disposal activities were carried out.
        Created Medical Services (Transaction EHSAMBTAET):
        A medical service must be created for every person who attends one or more health surveillance protocols
        with a specific appointment. The same applies for anyone who enters the medical centre unplanned for
        examination, treatment, or advice. The measurement program determines how many medical services were
        created.
        Posted Hazardous Substance Master Records (Transaction HSD):
        The number of new and changed hazardous substance master records is determined. If the same hazardous
        substance master record is changed in multiple database transactions, it is counted separately each time.
        Saving the record triggers the count. The measurement program receives information about how many
        changes were made to hazardous substance master records.
        Posted Specifications:
        Number of specifications created or changed during the measurement period.
        Posted Dangerous Goods Master Records:
        Number of dangerous goods master data records created or changed during the measurement period.
        Posted Working Areas:
        Number of working areas created or changed during the measurement period.
        Created Disposal Documents:
        Number of disposal documents during the measurement period.
        Created Medical Services:
        Number of medical services performed during the measurement period.
        Posted Hazardous Substance Master Records:
        Number of hazardous substance master data records created or changed during the measurement period.""")
    USER_RECIPIENTS_DATE_YEAR_SUPPORT_PACK = dedent("""\
        Number of distinct recipients for emails sent for the last 365 days.
        Since the date information is newly included in the database, the new measure will start providing the exact value one year after that the Support Pack is implemented in the customer system. In case the metric is executed a time before that year, the metric will provide the number of different recipients used in broadcasting since the date of implementation of the Support Pack.

        For both metrics the email-address cannot be validated.
        Therefore, every email-address to which it has been tried to send an email twill be counted.
        Furthermore, a user consolidation over all systems is not possible. If a user will be measured in several productive systems, this user will be counted multiple times.""")
    SYSTEM_MEASUREMENT_TDMS_USED_PERIOD_CHECKED = dedent("""\
        The function module TDMS_AUDIT provides a time-based measurement based on any TDMS usage in the previous year.
        It will first check whether the system to be checked is a Production system. If this is the case
        It is checked – whether the system has been used as TDMS sender system in the specified measurement period. (Without specification of a period the previous calendar year is checked)
        If this is the case – i.e. the system has been used as TDMS sender system, the database size is measured and the relevant Production client is returned as result. (The calculated DB size is independent from the period used in the measurement protocol.)
        If the system is not a production system or the system has not been used as TDMS sender system in the specified measurement period the function module returns 0 as database size and client as ‘000’.""")
    ID_8088_ENGINES_RELEVANT_TERMS_COMPLIANCE = dedent("""\
        These engines are not relevant in terms of compliance
        ID 8088 is replaced by ID 8093, due the fact that the values of ID 8088 are incorrect or not plausible.""")
    CRM_INTERACTION_NUMBER_REQUEST_CUSTOMER_CENTRE = dedent("""\
        When CRM Interaction Centre is used in Shared Services Centre scenarios we would like to be able to count the number of service request created by call centre agents in a given period.
        An example of service request is a customer request for a repair of a product that was purchased and it is still cover by warranty.
        As additional indicators we use the number of Interaction Records and the number of Transaction Launches. An Interaction Record is a persistent object that gets created every time a call centre agent communicates with a customer, like for example the customer calls in to inquire about his account.
        A Transaction Launch is a way of integrating existing SAP and non-SAP UIs into the CRM UI. The integrated UI is usually an ITS view coming from an ERP client. Like this we can integrate within CRM existing ERP functionality.""")
    TABLE_WHETHER_NUMBER_BW_OBJECTS_RELEASED = dedent("""\
        The number of BW objects that were released for the SAP BusinessObjects Explorer using the RSDDTPS transaction is counted (table RSDDTREXPS). The system then checks whether the BWA indices are active and have been filled (table RSDDTREXDIR).

        The measurement function described serves only to ascertain whether the product is in use o""")
    DATA_MASTER_COUNTED_GOVERNANCE_OBJECTS_OBJECTS = dedent("""\
        Counted are the number of objects in the "SAP Master Data Governance" (MDG) system. Generally speaking, only objects in the "active" area are counted. Objects stored exclusively in the "staging" area (because, for example, they have been newly created) are not counted. All active objects are counted, not just those that were
        already part of an MDG change request.

        Master Data Governance: Custom Objects
        Entities of entity type “usage type 1” whose definition is not supplied by SAP are counted as custom objects. All MDG data models are included. Therefore, entities that were defined by the customer in data models in the SAP namespace, such as the 0G data model of SAP Master Data Governance for Financial Data, are also counted.
        Edition-based entities: Time-dependent objects that are active in more than one edition are only counted once.
        Objects that were logically deleted on or after a specific validity date are counted if they existed logically and in a valid state on any date.
        Custom objects are counted if the MDG_Foundation "Master Data Governance, Generic Functions" business function is activated.
        If the business function MDG_CONSOLIDATION_CUSTOBJ_2 “Master Data Governance for Custom Objects,
        Consolidation and Mass Processing 9.0” is activated, all objects in the root tables in the customer namespace are counted. The root tables are specified in the Customizing activity under Master Data Governance à Consolidation and Mass Processing à Configure Process Models.

        Master Data Governance: Supplier Objects
        All suppliers in Table LFA1 "Supplier Master (General)" in the SAP MDG system that are not flagged for deletion are counted as objects of type "Supplier".
        Supplier objects are only counted if at least one of the following business functions is activated:
        · MDG_ERP_SUPPLIER "Master Data Governance for Suppliers"
        · MDG_CONSOLIDATION_SUPPLIER “Master Data Governance for Supplier, Consolidation 8.0 (Reversible)”

        Master Data Governance: Customer Objects
        All customers in Table KNA1 "Customer Master (General)" in the SAP MDG system that are not flagged for deletion are counted as objects of type "Customer”
        Customer objects are only counted if at least one of the following business functions is activated:
        · MDG_ERP_CUSTOMER_1 "Master Data Governance for Customer"
        · MDG_CONSOLIDATION_CUSTOMER “Master Data Governance for Customer, Consolidation 8.0 (Reversible)” ".

        Note: If the business function MDG_CONSOLIDATION_CUSTOMER is activated, all business partners in table BUT000 _ACT is also considered when counting.
        Master Data Governance: Product Objects
        All materials in Table MARA "General Material Data" in the SAP MDG system that are not flagged for deletion or are not Articles (see below Retail and Fashion Management Objects) are counted as objects of type "Product/Material".
        The number of materials that are relevant for the measurement can be restricted in the customer system to certain material types and plants per client. In some cases, it may no longer be possible to use the excluded objects in certain application scenarios in SAP MDG.
        Product objects are only counted if at least one of the following business functions is activated:
        · MDG_MATERIAL " Master Data Governance for Material"
        · MDG_CONSOLIDATION_MATERIAL_2 “Master Data Governance for Material, Mass Processing 9.0 (Reversible)”

        Master Data Governance: Business Partner Objects
        All generic business partners in Table BUT000 "GP: General Data I" in the SAP MDG system that are not flagged for central archiving are counted.
        Business partner objects are only counted if the MDG_BUPA_1 "Master Data Governance for Business Partners 7.0" business function is activated.

        Master Data Governance: Enterprise Asset Management Objects
        Entities of entity type “usage type 1” of Data Model U1 and U2 are counted in the following cases:
        · Not deactivated / marked for deletion
        · Relevant for plant maintenance
        These include the objects Functional Location, Equipment, MRBOM, Work Centre, Task list (General, Func. Location, Equipment), Measuring Point, Maintenance Plan, Object Link, Object Network and Service Master.
        The counted entity types that are relevant for the measurement can be restricted in the customer system
        using view /UGI/MDG_AUDIT. If no restrictions are maintained, all entity types are considered relevant.

        Master Data Governance: Retail and Fashion Management Objects
        Master data objects are the sum of all single articles, generic articles (excluding variants) as well as sets, lots and displays, which get put under governance of the solution.
        Therefore, entities of entity type “usage type 1” of data model AR (Article) based on the table MARA are counted
        in the following cases:
        · Not deactivated / marked for deletion
        · Are Articles of the defined type (ATTYP = 00, 01, 10, 11, 12)
        The counted Merchandise Categories that are relevant for the measurement can be restricted in the customer system using view /UGI4/MDG_MATKL. If no restrictions are maintained, all Merchandise Categories are considered relevant.

        Master Data Governance: Asset Information Workbench Objects
        Similar tMDG-EAM, the entities of entity type “usage type 1” of Data Model U1 are counted in the following
        cases:
        · Not deactivated / marked for deletion
        · Relevant for plant maintenance
        These include the objects Functional Location, Equipment, MRBOM, Work Centre, Task list (General, Func. Location, Equipment), Measuring Point, Maintenance Plan, Object Link, Object Network.
        The counted entity types that are relevant for the measurement can be restricted in the customer system using view /UGI7/AIW_AUDIT. If no restrictions are maintained, all entity types are considered relevant.""")
    AC_MEASUREMENT_NUMBERS_OBJECTS_UNIT_MEASUREMENT = dedent("""\
        The affected information is extracted in numbers of AC 10.0 objects. During the system measurement, it is aggregated over the measurement logic for each unit and entered in the measurement output in numbers of AC 10.0 objects. AC 10.0 Application is defined in the Measurement matrix by code 3165.
        Each of the Access Control AC 10.0 Component is represented in Measurement matrix by unit number.""")
    MAIN_MEMORY_SAP_HANA_DATABASE_12 = """The maximum amount of main memory a SAP HANA database used at any time during the past 12 months or since its installation, if the installation happened within the last 12 months. A SAP HANA database’s main memory usage is the sum of the main memory usage of the individual server processes."""
    REVENUE_DEFINED_INCOME_COMPANY_RECEIVES_NORMAL = dedent("""\
        Revenue is defined as income that a company receives from its normal business activities and other revenue
        from interest, dividends, royalties or other sources""")
    TIME_EMPLOYEES_INDIVIDUALS_WORKING_COMPANY_LEGAL = dedent("""\
        Employees are individuals, working for a company or legal entity that is licensing the functionality of the
        package, regardless of employment status (e.g. part time, full time, leave of absence or contract worker).""")
    REVENUES_ANNUAL_INCOMES_COMPANY_RECEIVES_NORMAL = dedent("""\
        Revenues are the annual incomes that a company receives from its normal business activities and other
        revenues from interests, dividends, royalties or other sources.""")
    EMPLOYED_TOTAL_NUMBER_EMPLOYEES_LICENSING_PACKAGE = dedent("""\
        Employee is defined as the total number of employees (including contract workers) employed by the
        company or employed by the legal entity that is licensing the functionality of the package.
        When licensing by Employees for EPM or GRC packages: If the licensed package will be restricted to a
        division, affiliate or subsidiary of the Licensee, it is possible to use the total number of employees employed
        by such division, affiliate or subsidiary of the licensee whose activities are being managed by the licensed
        software.""")
    BUSINESS_REVENUE_SAP_TRADE_PROMOTION_REVENUE = dedent("""\
        Revenue is defined as income that a company receives from its normal business activities and other revenue
        from interest, dividends, royalties or other sources.
        For SAP Account & Trade Promotion Management and SAP Trade Promotion Optimization only the revenue
        needs to be considered which is associated with the business or division which the capabilities of this
        package will be applied against""")
    REVENUES_TAXES_ANNUAL_INCOMES_COMPANY_RECEIVES = dedent("""\
        Revenues are the annual incomes that a company receives from its normal business activities and other
        revenues from interests, dividends, royalties or other sources. Revenues exclude indirect taxes such as VAT,
        Excise Duty or any similar sales related taxes.
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive""")
    EMPLOYED_EMPLOYEE_DEFINED_TOTAL_NUMBER_EMPLOYEES = dedent("""\
        Employee is defined as the total number of employees (including contract workers) employed by the
        company or employed by the legal entity that is licensing the functionality of the package.
        Note: Definition as per pricelist 2011. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive.""")
    SAP_MII_EMPLOYEES_WORKERS_EMPLOYEES_DEFINED = dedent("""\
        Employees (SAP MII) are defined as the total number of employees in those plants and supporting
        locations where SAP MII is being used, and where employees are workers, mobile workers, contractors or
        partners associated with those plants/locations.""")
    REVENUES_REVENUES_TAXES_ANNUAL_INCOMES_COMPANY = dedent("""\
        Revenues are the annual incomes that a company receives from its normal business activities and other
        revenues from interests, dividends, royalties or other sources. Revenues exclude indirect taxes such as VAT,
        Excise Duty or any similar sales related taxes.
        For SAP Product Sales and Distribution for Media, Revenues refer to the revenues from selling press
        products and subscriptions.""")
    COMPANY_REVENUE_BRAZIL_REVENUE_DEFINED_INCOME = dedent("""\
        Revenue is defined as income that a company receives from its normal business activities and other revenue
        from interest, dividends, royalties or other sources.
        For SAP Electronic Invoicing for Brazil (NFE) only the revenue generated by the company or legal entity located
        in Brazil needs to be considered""")
    SAP_BILLING_ANNUAL_REVENUE_EXPENSES_TELECOM = dedent("""\
        Annual Revenue and Expenses (for SAP Billing for Telecom or SAP Charging and Billing for High Tech) are
        defined as the Annual Revenue received and Annual Expenses paid (commissions, royalties, revenue share,
        etc.) based on pricing and sales events processed through the SAP Billing for Telecom or SAP Charging and
        Billing for High Tech. Revenue and Expenses are both positive values so that expenses do not net against
        revenue.""")
    EMPLOYEES_SCHEDULED_DEFINED_MAXIMUM_NUMBER_EMPLOYEES = dedent("""\
        Employees Scheduled is defined as the maximum number of employees that need to be considered during a
        scheduling run.""")
    EMPLOYEES_DEFINED_TOTAL_NUMBER_EMPLOYEES_INCLUDING = dedent("""\
        Employees are defined as total number of employees (including contract workers) employed by the
        Licensee.""")
    ANNUAL_CUSTOMER_INSURANCE_COMPANY_PRODUCT_STATEMENT = dedent("""\
        Premiums of the insurance company, which uses the product, is the total gross premiums as disclosed in the
        latest annual statement of the legal entity in a fiscal year. If the customer does not disclose a comprehensive
        annual statement, the customer will report on an annual basis the respective information to SAP.
        If the customer does not disclose the information publicly, he has to deliver and explain it to SAP
        If the product shall be licensed only for a subdivision of the insurance company, the respective license contract
        requires an explicit definition.""")
    SPEND_VOLUME_DEFINED_TOTAL_AMOUNT_COMPANY = dedent("""\
        Spend Volume is defined as the total amount of a company’s annual expenditure for the procurement of all
        direct and indirect goods and services.""")
    SPEND_VOLUMES_COMPANY_ANNUAL_EXPENDITURES_PROCUREMENT = dedent("""\
        Spend volumes are the company’s annual expenditures for the procurement of all direct and indirect goods and services.
        Note: Definition as per pricelist 2019. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    GROSS_WRITTEN_PREMIUM_GWP_INSURANCE_COMPANY = dedent("""\
        Gross written premium (GWP) of an insurance company is defined as the total gross premiums of a fiscal
        year, insofar processed by the SAP solution.""")
    BOEPD_GAS_PRODUCED_PER_OIL_PRODUCTION = dedent("""\
        Barrel of Oil Equivalent per Day (BOEPD) is a unit of measure used in the oil and gas industry that allows
        aggregating the produced, scheduled or sold quantities of hydrocarbons from both conventional and
        unconventional sources over the prior 12 month consecutive months or, where historical data is not available,
        over the planned or estimated future 12 months. For example, while gas production is generally measured as
        a volume per time period such as cubic meter per day, it needs to be converted into its equivalent in barrels of
        oil in order to determine the total quantity of oil & gas produced in consistent measurements. The conversion
        to BOEPD can be accomplished by using one of the calculators at:
         http://www.rigzone.com/calculator/default.asp
        For SAP Upstream Contracts Management for O&G, for SAP Upstream Operations Management for O&G,
        and SAP Upstream Field Activity Management by OIS
        BOEPD represents hydrocarbons produced. If pricing cannot be based on BOEPD produced (new ventures
        with no crude or gas production), the planned or estimated production of the venture shall apply.""")
    PER_BOEPD_OIL_GAS_PRODUCED_HYDROCARBONS = dedent("""\
        Barrel of Oil Equivalent per Day (BOEPD) is a unit of measure used in the oil and gas industry that allows
        aggregating the produced, scheduled or sold quantities of hydrocarbons from both conventional and
        unconventional sources over the prior 12 month consecutive months or, where historical data is not available,
        over the planned or estimated future 12 months. For example, while gas production is generally measured as
        a volume per time period such as cubic meter per day, it needs to be converted into its equivalent in barrels of
        oil in order to determine the total quantity of oil & gas produced in consistent measurements. The conversion
        to BOEPD can be accomplished by using one of the calculators at:
         http://www.rigzone.com/calculator/default.asp
        For SAP Hydrocarbon Supply & Primary Distribution for O&G
        BOEPD represents only the scheduled/planned hydrocarbons.""")
    PRODUCTION_TONS_DEFINED_PRODUCTION_VOLUME_PERIOD = """Production Tons is defined as the production volume over the period of a year."""
    BUDGETS_YEAR_PUBLIC_SECTOR_SPEND_ANNUAL = dedent("""\
        Public sector spend budgets are the annual budgets as published records of budget year procurement
        obligations.
        Note: Definition as per pricelist 2007. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive""")
    USER_DEFINED_INDIVIDUAL_DIRECTLY_INDIRECTLY_ACCESSING = """User is defined as the individual directly or indirectly accessing the Software."""
    SAP_USERS_INDIVIDUALS_USE_SOFTWARE_NOTE = dedent("""\
        Users are individuals who Use the SAP Software.
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive.""")
    YEAR_SAP_GROSS_WRITTEN_PREMIUM_GWP = dedent("""\
        Gross written premium (GWP) of an insurance company is defined as the total gross premiums of a fiscal year,
        insofar processed by the SAP solution.
        Note: Definition as per pricelist 2012. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive""")
    PORTAL_SAP_USERS_USER_DEFINED_ESTIMATED = dedent("""\
        Portal User is defined as the estimated number of licensed users with access to a particular deployment of
        the SAP Portal, including SAP Professional Users, ESS/MSS Users, and External Community Members.""")
    DEFINED_NUMBER_TREATED_PERSON_TOTAL_ENTRIES = dedent("""\
        Person is defined as the total number of entries of person records stored in the database of SAP E-Care
        Data Connect Persons in treated Population is defined as the number of persons belonging to the population
        that is treated in the healthcare network to which the Software is applied.""")
    BUSINESS_CHANNEL_WEB_USERS_EMPLOYEES_EXTERNAL = dedent("""\
        Web channel users are employees of external Business Partners who are solely authorized to perform
        Business to Business sales and/or service management and/or user maintenance activities supported by the
        web channel software.
        Note: Definition as per pricelist 2013. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive""")
    LICENSED_CORE_CORES_SOFTWARE_PHYSICAL_COUNTED = dedent("""\
        Cores are the number of cores in CPUs that are available for use by the licensed software. The number of
        Core licenses must be an integer. When counting physical Cores, each Core of a physical CPU that runs at
        least parts of the licensed software, including those that are temporarily assigned or scheduled to cover peak
        processing, is considered and counted.
        When counting virtual Core’s, each virtual Core that runs at least parts of the licensed software, including those
        that are temporarily assigned or scheduled to cover peak processing, is counted.
        If the licensed Software will run in a pure virtual environment, physical Cores will not be counted. For purposes
        of clarification, “Core” as defined in this metric definition is different from “core” as referenced in the metric
        definition for any Software licensed on a CPU basis (if any), and therefore is not applicable in that context.
        Note: Definition as per pricelist 2016. If you’ve licensed the product in another year please refer to your SAP contractual
        agreement or contact your Account Executive.""")
    SPEND_PUBLIC_PROCUREMENT_DIRECT_INDIRECT_GOODS = dedent("""\
        Spend volumes are the company’s annual expenditures for the procurement of all direct and indirect goods and services. In case of Public Sector entities Public Sector Spend Budgets may be used instead. Public sector spend budget is the figure, published annually, that documents an organization’s procurement budget for all direct and indirect goods and services.
        For SAP Electronic Invoicing for Brazil (NFE-Inbound), only Spend Volumes in Brazil are to be considered.
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    SAP_IDENTITY_LICENSED_MANAGEMENT_MANAGED_NOTE = dedent("""\
        For SAP Identity Management:
        Users are individuals whose credentials and/or user information is managed by the functionality of the licensed Software.
        Note: Definition as per pricelist 2018. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.
        Managed Identity means a unique identity entry in the SAP Identity Management (IDM) solution Identity Store (independent of the number of connected systems). Usage is for free for all identities that are managed in SAP applications only. When such identities are also provisioned in non-SAP applications (e.g. a Microsoft Active Directory), usage needs to be licensed.
        Note: Definition as per pricelist 2009. If you’ve licensed the product in an earlier year please refer to your SAP contractual agreement or contact your Account Executive.""")
    SAP_IDENTITY_LICENSED_USER_EMPLOYEE_OUTSOURCER = dedent("""\
        Internal user identifiers are individuals working inside the Licensees organization (employee, contract worker and outsourcer), whose credentials and/or user information is managed by the functionality of the licensed Package.
        Note: Definition as per pricelist 2014. If you’ve licensed the product in an earlier year please refer to your SAP contractual agreement or contact your Account Executive.
        Managed Employees Identity is defined as a unique identity entry in the SAP NetWeaver Identity Management solution Identity Store for internal users (employee, contractor or outsourcer), independent of the number of connected systems. Identity Management usage is for free for all identities that are managed in SAP applications only.
        Note: Definition as per pricelist 2011. If you’ve licensed the product in an earlier year please refer to your SAP contractual agreement or contact your Account Executive.""")
    SAP_LICENSED_USER_EXTERNAL_EMPLOYEE_OUTSOURCER = dedent("""\
        External user identifiers are individuals being external to the Licensees organization (other than employee, contract worker and outsourcer), whose credentials and/or user information is managed by the functionality of the licensed Package.
        Note: Definition as per pricelist 2014. If you’ve licensed the product in an earlier year please refer to your SAP contractual agreement or contact your Account Executive.
        Managed non-employees identity is defined as a unique entry in the SAP NetWeaver Identity Management solution Identity Store for external users (is defined as an individual, who is not your employee, contractor or outsourcer, authorized by you to use the application programs which are installed on a single server or multiple servers, regardless of whether or not the individual is actively using the programs at any given time.) which identities are not managed in a SAP application only.
        Note: Definition as per pricelist 2011. If you’ve licensed the product in an earlier year please refer to your SAP contractual agreement or contact your Account Executive.""")
    ANNUAL_EXPENSES_SUM_PROJECTS_REVENUES_REVENUES = dedent("""\
        Revenues and Expenses is the sum of annual revenues received and annual expenses paid (commissions, royalties, revenue shares etc.) in the context of the Software.
        For CPM and PPM, Revenue and Expenses is related to the projects managed within the software and is defined as:
        Revenues: the sum of annual revenues received for revenue-generating external projects
        Expenses: the sum of budgeted annual expenses for internal projects
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive""")
    TIME_SAP_EMPLOYEES_INDIVIDUALS_WORKING_COMPANY = dedent("""\
        Employees are individuals, working for a company or legal entity that is licensing the functionality of the package, regardless of employment status (e.g. part time, full time, leave of absence or contract worker).
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.
        3. Product information
        The SAP® Quality Issue Management (SAP QIM""")
    USERS_INDIVIDUALS_USE_SOFTWARE_USER_INCLUDED = dedent("""\
        Users are individuals who Use the Software. A User included in the Metric count cannot be assigned to more than one individual.
        Note: Definition as per pricelist 2017. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    REVENUES_REVENUES_TAXES_SAP_ANNUAL_INCOMES = dedent("""\
        Revenues are the annual incomes that a company receives from its normal business activities and other revenues from interests, dividends, royalties or other sources. Revenues exclude indirect taxes such as VAT, Excise Duty or any similar sales related taxes.
        For SAP Tax Declaration Framework: Only the revenues generated in Brazil is relevant
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    PLANTS_EMPLOYEES_PER_PLANT_PLANTS_PHYSICAL = dedent("""\
        Plants are physical sites owned by or operated by an enterprise supported by the Software.
        For the purpose of determining the size and usage scenario of plants the following definitions apply:
        Small plants are plants with up to 500 employees. Employees per plant are all employees and contractors working in the plant.
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    APPLICATION_SAP_MANAGED_INSTANCE_DATABASE_COUNTED = dedent("""\
        LVM instances are the primary application servers used for central application services of the managed SAP application, including the enqueue and message services (e.g. the central instance), any SAP Web AS instances associated with the managed SAP application that is not the central instance (e.g. dialog instances), the primary database of the managed SAP application (e.g. database instance), or any occurrences of TREX or LiveCache associated with the managed SAP application. In cases where multi-node databases (e.g. RAC, DPS, HANA, etc.) are managed by LVM, all nodes are counted, however shadow databases are not counted toward the licensing.
        • For the copy/clone/refresh option, only the primary system database of the source systems is counted. In cases where multiple databases are configured for the managed systems (e.g. shadow DB, DB cluster, LiveCache, etc.), then only one database is counted, regardless of which ones or how many are configured.
        • For third-party (e.g. non-SAP applications) and custom developed applications the entire application is defined as a single LVM instance in SAP NetWeaver Landscape Virtualization Management, regardless of the software architecture for that application.
        Note: Definition as per pricelist 2015. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    MONITORED_USERS_EMPLOYEES_CONTRACT_WORKERS_INDIVIDUALS = dedent("""\
        Users, monitored are employees, contract workers or other individuals whose credentials, permissions, privileges and/or other user information will be monitored, protected or evaluated by the Software, or are authorized to use the reporting console.
        Note: Definition as per pricelist 2017. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    GOODS_SOLD_EXPENSES_COMPANY_COSTS_DIRECTLY = dedent("""\
        Costs of goods sold are all expenses directly associated with the production of goods or services the company sells (such as material, labor, overhead, and depreciation) annually. It does not include selling, general and administrative expenses or research & development.
        If cost of goods sold is unknown then it shall be equal to 70% of total company revenue.
        Note: Definition as per pricelist 2016. If you’ve licensed the product in another year please refer to your SAP contractual agreement or contact your Account Executive.""")
    MOBILE_DEVICES = dedent("""\
        Mobile devices""")
    revenues_overall = dedent("""\
        Revenues are the annual incomes that a company receives from its normal business activities and other
        revenues from interests, dividends, royalties or other sources. Revenues exclude indirect taxes such as VAT,
        Excise Duty or any similar sales related taxes.""")
    revenues_expenses = dedent("""\
       Revenues and Expenses are the sum of annual revenues received and annual expenses paid (commissions,
        royalties, revenue shares etc.) in the context of the Software.
        Revenues are the sum of annual monetary amounts invoiced by Customer and its Affiliates to third parties for
        services provided (or to be provided) by Customer and/or its Affiliates to such third parties and processed
        through the SAP solution.  Expenses are the sum of budgeted annual expenses (commissions, royalties,
        revenue shares etc.)  for services performed (or to be performed) by Customer or its Affiliates for Customer’s
        and/or its Affiliates own organization(s) that are processed through the SAP solution.""")
    MasterProjectsCreated = dedent("""\
        All object instances of the master project business object that were created during the specified time period are selected.
        The measurement program counts the number of master projects created.""")
    HEDGE_VOLUME_VOLUME_REFERS_FINANCIAL_ASSETS = dedent("""Hedge Volume refers to the volume of financial assets and/or liabilities for which Hedge accounting of interest rate
        risk shall be implemented. The larger the volume managed the more Hedge functions will be needed.""")
    VistexIncentivesandPaybacksIndicator = dedent("""\
        Identify use of Vistex IP documents by measuring the IP types. All IP types listed in the IP type configuration
        are relevant to the products listed above.""")
    VistexPriceSheets = dedent("""\
        Identify use of Vistex Price Sheets by measuring the Price Sheet types. All DM Pricing related Price Sheet
        types listed in the Price Sheet type configuration are relevant to SAP® Data Maintenance Pricing by Vistex.""")
    VistexResources = dedent("""\
        Identify use of Material, Customer, or Vendor Maintenance by measuring the Product, Customer, and
        Vendor types found in Data Maintenance Resources configuration. Any types found are relevant to SAP®
        Data Maintenance Resources by Vistex.""")
    MidsizeWarehouse = dedent("""\
        Medium warehouse (ID 1481/1311): ‘number of deliver items per day’ 5.001 or more and lower or equal 35.000.
        Please implement note 2295682 to get the new metric 1480 which focuses on the last 12 months.
        The number of small, medium-sized, and large warehouses the customer operates in its EWM system is
        counted for the past 12 months (IDs 1310-1312 counted for the last calendar year). For each warehouse:
        All delivery items (that is, outbound and inbound delivery items) in the system are counted.
        The time of the goods movement determines the time of a delivery item; that is, the time at which the
        item is posted as goods issued or goods fully received.
        The highest number of delivery items per calendar day is determined for each calendar month in the
        analysis period, with each active calendar day in the calendar month being analyzed. A day with at least
        one delivery item is considered to be an active calendar day. For each warehouse number, the calendar
        days are defined by their time zone.
        Based on the highest number of delivery items per calendar day counted this way in the analysis period,
        each warehouse number is classified as small, midsize, or large.
        For each client, the number of warehouses in each category that are active in the system is determined.
        Small warehouse (ID 1480/1310): ‘number of deliver items per day’ > 0 and lower or equal 5.000
        Medium warehouse (ID 1481/1311): ‘number of deliver items per day’ 5.001 or more and lower or equal 35.000
        Large warehouse (ID 1482/1312): ‘number of deliver items per day’ more than 35.001""")
    LargeWarehouse = dedent("""\
        Large warehouse (ID 1482/1312): ‘number of deliver items per day’ more than 35.000.
        Please implement note 2295682 to get the new metric 1480 which focuses on the last 12 months.
        The number of small, medium-sized, and large warehouses the customer operates in its EWM system is
        counted for the past 12 months (IDs 1310-1312 counted for the last calendar year). For each warehouse:
        All delivery items (that is, outbound and inbound delivery items) in the system are counted.
        The time of the goods movement determines the time of a delivery item; that is, the time at which the
        item is posted as goods issued or goods fully received.
        The highest number of delivery items per calendar day is determined for each calendar month in the
        analysis period, with each active calendar day in the calendar month being analyzed. A day with at least
        one delivery item is considered to be an active calendar day. For each warehouse number, the calendar
        days are defined by their time zone.
        Based on the highest number of delivery items per calendar day counted this way in the analysis period,
        each warehouse number is classified as small, midsize, or large.
        For each client, the number of warehouses in each category that are active in the system is determined.
        Small warehouse (ID 1480/1310): ‘number of deliver items per day’ > 0 and lower or equal 5.000
        Medium warehouse (ID 1481/1311): ‘number of deliver items per day’ 5.001 or more and lower or equal 35.000
        Large warehouse (ID 1482/1312): ‘number of deliver items per day’ more than 35.001.""")
    BankingContracts = dedent("""\
        All financial transactions, business transactions belonging to securities and imported subledger documents
        are counted, if they meet the following conditions:
        Financial transactions (Contracts)
        • With an active status according to object status definition
        • With a business validity starting before the audit date
        • Not belonging to source systems, which are exclusively for imported subledger documents
        Business transactions (weighted with factor 0.2)
        • Belonging to securities (i.e. having product type “01”)
        • With a posting date not more than one year older than the audit date
        Imported subledger documents (weighted with factor 0.2)
        • Created in the last 365 days before the audit date
        o With process step ID “7900” (Adjust)
        o With process step ID “4090” (Register ISD) -> new logic for ISD as of FPSL 2107""")
    MPEO_Users = dedent("""\
        Measures how many users are using the SAP S/4HANA manufacturing for production engineering and
        operations related Transaction Codes and Fiori apps in the last 3 months. In general, all usage data
        available with workload statistics function module SWNC_GET_WORKLOAD_STATISTIC is considered. By
        default, it provides only data from the last 3 months, including the current month. The following apps and
        transaction codes are considered for the measurement. Further apps or transactions may be added in future
        releases.
        ➢ Fiori Apps
        o Analyze Change Impact
        o Find Standard Texts
        o Manage Action Settings
        o Manage Buyoff Cycle Template
        o Manage Buyoffs
        o Manage Certification Categories
        o Manage Certifications
        o Manage Object Certification Assignments
        o Manage Production Operations
        o Manage Production Orders
        o Manage Production Versions
        o Manage Reason Code Groups
        o Manage Reason Codes
        o Maintain/Manage Standard Texts
        o Manage Unassigned Engineering Bill of Materials
        o Mange Unassigned Manufacturing Bill of Materials
        o Manage User Certification Assignments
        o Manage Work Center Queue
        o Perform Operation
        o Perform Operation Activity
        o Product Genealogy
        o Production Action Log/Display Action Log
        ➢ GUI Transactions
        Manage Shop Floor Routings
        o MSFR1
        o MSFR2
        o MSFR3
        o MSFR4
        o MSFR5
        Note: The measurement result indicates the number of users using the product across all clients.
        Since the client field is mandatory in the result of the GLAS function module, the client field is filled with one
        of the productive clients (the one where the auditing function was executed) in the system.""")
    SAPS4HANASupplyChainEWMDeliveryItemsAdv = dedent("""\
        Delivery items for each calendar year using advanced functions in Extended Warehouse Management divided by 1,000
        The number of warehouse request items and material document items for synchronous goods movements
        and MES-driven goods movements (herein: items) processed each working day is counted. The system
        counts the number of items or shipments (in the transit warehouse) for each warehouse.
        The sum of all values from all warehouses for the past 12 months divided by 1,000 is the result of the
        measurement.
        The number of items is determined as follows:
        ● All items in item categories Standard Item (DLV), Returns Item (RET), and Component (CMP) are
        counted; Items in item categories Text Items (TXT), Value Items (VAL), and Packaging Items (PAC) are
        not counted.
        ● In the case of hierarchies (such as batch split and kit), only the main items – not the subitems – are
        counted.
        In delivery groups, the highest items of category DLV / RET count as the main items.
        ● Outbound delivery items (document category FDO) are counted depending on the item category (see
        above).
        The following processes are regarded as internal processes and are therefore not counted:
        − Outbound correction delivery (see the Correction Delivery field on the outbound delivery header)
        − Kit creation (see the Production/Production Supply field on the outbound delivery header)
        − Consumption for production (see the Production/Production Supply1
        field on the outbound delivery header)
        ● Consumption posting (outbound delivery) is not counted because the items already existed at the time of
        staging.
        ● Inbound delivery items (document category PDI) are counted depending on the item category (see
        above).
        ● The following processes are regarded as internal processes and are therefore not counted:
        − Inbound correction delivery (see the Correction Delivery field on the inbound delivery header)
        − Kit creation (see the Production/Production Supply field on the inbound delivery header)
        − Staging for production (see the Production/Production Supply field on the inbound delivery header)
        ● Posting-change items (document category SPC) are counted depending on the item category (see
        above), provided that they were staged for production (see the Production/Production Supply field on the
        posting change header).
        ● Stock transfer items (document category WMR) are counted for item category DLV, provided that there is
        a reference to a JIT call (reference document category JIT).
        ● Production material request items are counted for item category CMP (see above). The item category
        Component Outbound (OCP) is not counted.
        ● Material document items resulting from synchronous goods movements are counted.
        ● Material document items resulting from MES-driven goods movements are counted.
        In the transit warehouse process, the number of packages passing through the warehouse is counted by
        adding up the number of inbound items of item category Transit Item (CGO). Outbound delivery items are
        not counted.
        Not all items are counted when using SAP Extended Warehouse Management in SAP S/4HANA. For your
        release of SAP S/4HANA on-premise edition (embedded), if you use only Basic Warehouse Management,
        the system will not log the items in the warehouse when the license is measured. In the case of the
        embedded edition, customers must specify the use of advanced functions, which require an EWM license.
        They do so in Customizing for Extended Warehouse Management under Master Data > Acknowledge Use of
        Advanced Functions. For a list of all functionalities that cannot be used in basic warehouse management,
        check the documentation for this Customizing activity.
        In the embedded edition, if a warehouse is marked as Basic Warehouse Management in Customizing but
        advanced features have been used in the past 12 months, the items in this warehouse are also included in the license calculation.
        In the extra-stack edition, the related warehouse is always included in the license calculation.
        1 When counting the number of warehouse request items for production, the system counts one EWM
        component per request (as a rule). This is done as described below:
        ● Production material request items (item category CMP) are counted.
        ● Items staged by a posting change are counted.
        ● Items staged by a stock transfer for JIT are counted.
        ● Items staged by an outbound delivery are counted. This corresponds to the following processes:
        − Staging of items from an EWM storage location to an ERP storage location
        − Staging of items from an EWM storage location to a different EWM storage location by means of an
        outbound delivery and an inbound delivery (the inbound delivery is no longer counted)""")
    SAPS4HANASupplyChainEWMDeliveryItemsInc = dedent("""\
        Delivery items for each calendar year using incorrect declaration of the use of the advanced functions in Extended Warehouse Management divided by 1,000
        The number of warehouse request items and material document items for synchronous goods movements
        and MES-driven goods movements (herein: items) processed each working day is counted. The system
        counts the number of items or shipments (in the transit warehouse) for each warehouse.
        The sum of all values from all warehouses for the past 12 months divided by 1,000 is the result of the
        measurement.
        The number of items is determined as follows:
        ● All items in item categories Standard Item (DLV), Returns Item (RET), and Component (CMP) are
        counted; Items in item categories Text Items (TXT), Value Items (VAL), and Packaging Items (PAC) are
        not counted.
        ● In the case of hierarchies (such as batch split and kit), only the main items – not the subitems – are counted.
        In delivery groups, the highest items of category DLV / RET count as the main items.
        ● Outbound delivery items (document category FDO) are counted depending on the item category (see above).
        The following processes are regarded as internal processes and are therefore not counted:
        − Outbound correction delivery (see the Correction Delivery field on the outbound delivery header)
        − Kit creation (see the Production/Production Supply field on the outbound delivery header)
        − Consumption for production (see the Production/Production Supply1 field on the outbound delivery
        header)
        ● Consumption posting (outbound delivery) is not counted because the items already existed at the time of
        staging.
        ● Inbound delivery items (document category PDI) are counted depending on the item category (see
        above).
        ● The following processes are regarded as internal processes and are therefore not counted:
        − Inbound correction delivery (see the Correction Delivery field on the inbound delivery header)
        − Kit creation (see the Production/Production Supply field on the inbound delivery header)
        − Staging for production (see the Production/Production Supply field on the inbound delivery header)
        ● Posting-change items (document category SPC) are counted depending on the item category (see
        above), provided that they were staged for production (see the Production/Production Supply field on the
        posting change header).
        ● Stock transfer items (document category WMR) are counted for item category DLV, provided that there is
        a reference to a JIT call (reference document category JIT).
        ● Production material request items are counted for item category CMP (see above). The item category
        Component Outbound (OCP) is not counted.
        ● Material document items resulting from synchronous goods movements are counted.
        ● Material document items resulting from MES-driven goods movements are counted.
        In the transit warehouse process, the number of packages passing through the warehouse is counted by
        adding up the number of inbound items of item category Transit Item (CGO). Outbound delivery items are
        not counted.
        Not all items are counted when using SAP Extended Warehouse Management in SAP S/4HANA. For your
        release of SAP S/4HANA on-premise edition (embedded), if you use only Basic Warehouse Management,
        the system will not log the items in the warehouse when the license is measured. In the case of the
        embedded edition, customers must specify the use of advanced functions, which require an EWM license.
        They do so in Customizing for Extended Warehouse Management under Master Data > Acknowledge Use of
        Advanced Functions. For a list of all functionalities that cannot be used in basic warehouse management,
        check the documentation for this Customizing activity.
        In the embedded edition, if a warehouse is marked as Basic Warehouse Management in Customizing but
        advanced features have been used in the past 12 months, the items in this warehouse are also included in
        the license calculation.
        In the extra-stack edition, the related warehouse is always included in the license calculation.
        1 When counting the number of warehouse request items for production, the system counts one EWM
        component per request (as a rule). This is done as described below:
        ● Production material request items (item category CMP) are counted.
        ● Items staged by a posting change are counted.
        ● Items staged by a stock transfer for JIT are counted.
        ● Items staged by an outbound delivery are counted. This corresponds to the following processes:
        − Staging of items from an EWM storage location to an ERP storage location
        − Staging of items from an EWM storage location to a different EWM storage location by means of an
        outbound delivery and an inbound delivery (the inbound delivery is no longer counted)""")
    RetailMerchandise = dedent("""\
        This description covers the measurement of SAP S/4HANA for fashion and vertical business and SAP
        S/4HANA Retail for merchandise management, since these two licenses are frequently purchased together,
        and we deliver one measurement model.
        • Based on specific capabilities the function module determines whether the Retail/ Fashion data model
        and structures are used (Foundation (5350)).
        • Based on specific capabilities the function module checks if fashion specific functionality is used
        (Fashion (5349)). If used, the function module will return 1 for 5349.
        • Based on specific capabilities the function module checks if retail specific functionality is used (Retail
        (5348)). If used, the function module will return 1 for 5348.
        • Additionally, the function module checks entries in data base tables for segmentation to determine if non
        Retail/ non-Fashion customers (customers with standard data model) are using segmentation
        functionality and possibly qualify for a separate license for segmentation. If there are entries in these
        table, the function module will return 1 for 5351.
        (For detailed information please refer to the segmentation product info sheet)
        • Depending on the combination of the above-mentioned return keys the system determines which
        license(s) is/ are due.""")
    SAPDOCUMENTCOMPLIANCEDOC = dedent("""\
        Metric ID 0791: To be counted are the number of electronic documents (eDocuments) that are sent using
        the on-premise edition within the measurement period. The counting is done independently if the eDocument
        sending was successful or not. New eDocuments that are created as part of the process of another
        eDocument type such as voiding eDocuments are counted.
        Metric ID 0790 (replaced by 0791): To be counted are the number of eDocuments that are send using SAP
        Application Interface Framework (AIF) within the measurement period. Nothing will be counted if the
        customer has implemented a custom solution that does not use AIF.
        • The counting is done independently if the eDocument sending was successful or not.
        • New eDocuments that are created as part of the process of another eDocument type such as voiding
        eDocuments are counted.
        Metric ID 0790:
        To prevent double counting of service-related eDocuments, you must implement SAP Note 2927542
        (eDocument Framework 25) to get the new ID 0791. The description follows below (measurement ID 0791).
        Note: If you have not implemented SAP Note 2927542 or you do not have the support packages required for
        measurement ID 0791, the measurement will be done according to measurement ID 0790, which is
        documented in this document (after measurement ID 0791).
        In case that the number of counted eDocuments (metric-ID 0790) is too high in case the customer is using
        SAP Digital Compliance Service for India please have a look in the note 2674750.""")
