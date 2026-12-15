from enum import StrEnum, unique
from textwrap import dedent


@unique
class OtherInformation(StrEnum):
    SELF_DECLARATION_N164_PAYROLL_EXIST_EMPLOYEES = """Self Declaration N164 payroll does not exist any longer- employees is now combined with master records and counted in the same way"""
    SAP_HCM_SPLIT_7019298_ERP_COMPONENT = dedent("""\
        New: MC - 7019298 SAP ERP HCM component split into two
        Reason for change
        These 2 new offerings SAP Core HCM Component and SAP Core Time Tracking Component are the result of a split of (7019298) SAP ERP HCM component. The
        reason for this split is to provide customers with greater granularity to meet their unique HCM licensing requirements in the context of SAP S/4HANA OnPrem""")
    NOTE_MEASUREMENT_INACTIVE_EMPLOYEES_EXCLUDED_2195530 = dedent("""\
        Inactive employees are excluded with note 2195530 from the measurement.
        If the measurement functionality dumps please implement note 2181822.
        With note 2365271, there is a new optional parameter YEARS_TO_CONSIDER (defaulted to 1), which identifies the number of requisitions created/modified since the beginning of the previous calendar year.""")
    RELEVANT_GERMANY = """Only Relevant for Germany"""
    PLEASE_SEE_NOTE_1786159_FUNCTION_MODULE = """Please see note 1786159 – the function module for SEM Banking may create entries even for non-banking customers."""
    PLEASE_NOTE_ACCOUNTS_SEE_1732720_USING = dedent("""\
        Please see note 1732720, if you are using the IHC component, because it may create entries in the BCA.
        Due to a program error the function module ISB_AUDIT_BCA counts all accounts regardless of their status. The closed accounts should not be considered. Please implement the note 1817355.""")
    PRODUCT_LONGER_STAND_ALONE_REMOVED_BACK = """The product is longer a stand alone product, it was removed back in 2015/ 2016 approx."""
    HANA_COVERED_EVALUATION_ACTIVE_CHECK_DATABASE = dedent("""\
        The database size (0350) is relevant for the evaluation only if at least one of the IDs 0351-0354 is active. If none of them is active, there will be no result transferred into the evaluation. But make sure to check about the note -2342627 to see if they are on right support package.
        SLT included in other licenses - check what Database system is running on. If HANA its covered, if anything but HANA its not covered by Runtime/BW etc Licenses . Ask customer  where its replicating to and if HANA its ok and covered by Runtime/BW license.""")
    CHECK_SAP_LANDSCAPE_TRANSFORMATION_UTILIZED_DATA = """Check how SAP Landscape Transformation is being utilized. How is the data being extracted? Please clarify the process."""
    SAP_GATEWAY_MEASUREMENT_USERS_PROGRAM_CALCULATES = dedent("""\
        Run the report to extract the users who are accessing via the Gateway, compare to full user list. Check Note 2446887.
        The measurement program calculates the number of “Gateway users per year” incorrectly. Please implement
        the SAP note 2335435. In case that you want to understand how the measurement for the SAP Gateway works (How to get a list of users that have used SAP Gateway), please use the SAP Note 2446887.
        SAP Gateway (NetWeaver) is no longer a standalone product and it is bundled under:
        7020168 UI Data Protection Logging
        Repeatable Custom Solution
        Part of the SAP Innovative Business Solutions Portfolio""")
    OVERTAKE_UNDERTAKE_QUANTITIES_BILLING_CASE_PRODUCT = dedent("""\
        In case the product IS-U Overtake & Undertake Quantities Billing is in productive use, please implement note
        2197786 to make sure the measurement program does not count the billing documents of IS-U Overtake &
        Undertake Quantities Billing.""")
    ENGINE_ALSO_USED_SAP_CONFIRM_QIM = dedent("""\
        The Engine is also used by SAP to confirm if the QIM engine is in use if licensed under another metric""")
    END_MAINTENANCE = """End of Maintenance"""
    INDICATOR_N009 = """Indicator for N009"""
    SAP_LIST_USERS_PLEASE_RUN_NOTE = dedent("""\
        Please run note 2968677 and provide SSO user list so we can eliminate duplicate users that are on several systems
        report RSUSR_NW_SSO_AUDIT can be used to display the list of users with SNC names.
        SAP Single SignOn was removed from the pricelist as it is EOL end of 2027. The substitute is a cloud product called SAP Secure Login Service for SAP GUI (SKU 8015461)
        check what systems are being measured on, check and enter only active dialog/communication users on all systems where SSO is measured, check they valid to date is not in past, Clean Up entries in table USRACL""")
    COUNT_ENGINES_MIGHT_MATCH_FINANCIAL_BANKING = """the count of the engines might match Financial Banking ID 250"""
    INDICATED_SPEC_2000_SPARE_PARTS_RECORDS = """With the add-on releases indicated above, it is not checked whether SPEC 2000 spare parts records where created for Aerospace & Defence exclusively. It may be that SPEC 2000 spare parts records are indicated in the measurement log although the customer does not deploy SAP for Aerospace & Defence. In particular, this may occur if the customer’s system contains other discrete industries products, such as SAP for Automotive"""
    AUTOMOTIVE_JIT_SAP_NUMBER_MANUFACTURING_CALLS = dedent("""\
        Three Automotive JIT Products are included as part of Measurement:
        SAP Automotive  Just-in-time Process for Suppliers
        SAP Lean Manufacturing for Automotive and
        SAP Sequenced Manufacturing for Automotive
        JIT call counts have also changed over the lifetime of the Product

        2000 Price List
        “Sequenced JIT Call (Automotive)
        Sequenced Just In Time Call supports suppliers in providing fully configured components exactly in sequence with a specific vehicle on the OEM production line.
        This process includes forecast signals, and the manufacture and delivery of components Scheduling agreement call-offs can be dispatched with a unique number: the delivery order number (DON). Using this unique number, suppliers and automakers can track and manage deliveries with the appropriate quantities and dates. Pricing is based on the number of sequenced JIT calls/DON call-offs in one year”

        2003 Price List mySAP Automotive
        Just-in-time Process for Suppliers supports suppliers in managing their just-in-time processes in production, shipping and financial administration and supports the scenarios “sequenced JIT calls”, “delivery order number (DON)” and “summarized” JIT call ”. Pricing is based on the number of JIT / DON calls in order per year.

        2005 and 2007 SAP Automotive
        Location with lean Manufacturing Scenario is defined as all partner locations (both customer locations and supplier locations in the master file and the SNC solution (ICH) as well as all connected JIT/JIS partners (Just in time/ just in sequence) in the table JICU.
        Each licensed partner location additionally contains 50.000 inbound JIT/JIS calls per year. In this case the connected Partner Locations/ Partners are counted per plant is to be counted as 2 Partner locations.

        The units given above (summarized JIT call and calls synchronous with production) can be used as reliable values for the Just-in-time Process for Suppliers product.

        For the SAP Lean Manufacturing for Automotive and SAP Sequenced Manufacturing for Automotive products, the units given above (summarized JIT call and calls synchronous with production) can only be used as indicators, as both products are sold under other metrics.""")
    AUTOMOTIVE_JIT_NUMBER_SAP_LOCATIONS_MANUFACTURING = dedent("""\
        Three Automotive JIT Products are included as part of Measurement:
        SAP Automotive  Just-in-time Process for Suppliers
        SAP Lean Manufacturing for Automotive and
        SAP Sequenced Manufacturing for Automotive
        JIT call counts have also changed over the lifetime of the Product

        2000 Price List
        “Sequenced JIT Call (Automotive)
        Sequenced Just In Time Call supports suppliers in providing fully configured components exactly in sequence with a specific vehicle on the OEM production line.
        This process includes forecast signals, and the manufacture and delivery of components Scheduling agreement call-offs can be dispatched with a unique number: the delivery order number (DON). Using this unique number, suppliers and automakers can track and manage deliveries with the appropriate quantities and dates. Pricing is based on the number of sequenced JIT calls/DON call-offs in one year”

        2003 Price List mySAP Automotive
        Just-in-time Process for Suppliers supports suppliers in managing their just-in-time processes in production, shipping and financial administration and supports the scenarios “sequenced JIT calls”, “delivery order number (DON)” and “summarized” JIT call ”. Pricing is based on the number of JIT / DON calls in order per year.

        2005 and 2007 SAP Automotive
        Location with lean Manufacturing Scenario is defined as all partner locations (both customer locations and supplier locations in the master file and the SNC solution (ICH) as well as all connected JIT/JIS partners (Just in time/ just in sequence) in the table JICU.
        Each licensed partner location additionally contains 50.000 inbound JIT/JIS calls per year. In this case the connected Partner Locations/ Partners are counted per plant is to be counted as 2 Partner locations.""")
    NOTE_STANDARD_PLEASE_CONSIDER_1468417_PROVIDES = """Please consider note 1468417. This note provides a standard correction, which is already in the SAP standard code base from release DIMP 471. It corrected the error in the component groups scenario."""
    URL_KNOWLEDGE_OPENTEXT_COM_KNOWLEDGE_CSDLL_OPEN_46648101 = dedent("""\
        https://knowledge.opentext.com/knowledge/cs.dll/Open/46648101""")
    URL_KNOWLEDGE_OPENTEXT_COM_KNOWLEDGE_CSDLL_OPEN_56784012 = """https://knowledge.opentext.com/knowledge/cs.dll/Open/56784012"""
    THRESHOLD_1_REPLACED_ID_1175 = """Threshold 1 (replaced by ID 1175)"""
    THRESHOLD_1_REPLACED_ID_1176 = """Threshold 1 (replaced by ID 1176)"""
    RELEVANT_LICENSED_REMOVED_PRICE_LIST_4 = dedent("""\
        Only Relevant if Licensed
        Removed from Price List 2018/ 4
        No future in S4HANA""")
    IMPLEMENT_NOTE_3435294_MEASURED = """implement note 3435294  if not measured"""
    ID_1160_REPLACED_NOTE_3435294_MEASURED = """(replaced by ID 1160) - note 3435294 to measured ID 1160, Check table TUAPP for metric 1150/51 and put ‘C’ in column period"""
    NEW_MATERIAL_7020309_SAP_RECEIVABLES_MGMT = """new material 7019114/ 7020309 SAP Receivables Mgmt new metric revenue"""
    FUNCTION_MODULE_SEM_BANKING_MAY_1786159 = dedent("""\
        1786159 – the function module for SEM Banking may create entries even for non-banking customers.""")
    FUNCTION_MODULE_USE_REPLACES_1210_1211_1212 = dedent("""\
        Please see Note 1764191. Due to a program error the function module FSCM_CR_AUDIT delivers the related unit field incorrectly.""")
    LICENSED_MATERIAL_7020309_SAP_RECEIVABLES_MGMT = """licensed with material 7019114/ 7020309 SAP Receivables Mgmt new metric revenue"""
    METRIC_1786159_FUNCTION_MODULE_SEM_BANKING = dedent("""\
        1786159 – the function module for SEM Banking may create entries even for non-banking customers.
        engine sheet: To avoid double counting of the determined business partners (BPs), the highest value of the metric IDs 1203, 1215, 1230, and 1240 across all measured productive clients is used for the evaluation of Financial Supply Chain Management (FSCM).
        now sold as SAP Receivables mgmt with metric revenue""")
    USAGE_CURRENTLY_SAP_MATERIAL_FLOW_SYSTEM = """The usage of SAP Material Flow System Control based on the number of warehouses with active usage is measured. Currently part of advanced extended warehouse management. Currently licensed with Items metrics."""
    INDICATOR_N194 = """Indicator for N194"""
    USED_INDICATOR_USE = """Cannot be used as in indicator of use"""
    PRODUCT_PART_SAP_FINANCE_CASH_MANAGEMENT = dedent("""\
        The product is part of SAP S/4HANA Finance for cash management - Revenue metric. Validate if the product is in use
        Indicator for N289""")
    INDICATOR_N103 = """Indicator for N103."""
    SAP_OPENHUB_NEEDED_EXPORTING_BW_UNLESS = """SAP OpenHub is needed if exporting from SAP BW, unless SAPBW4HANA full use is licensed"""
    SAP_UTILITIES_ENGINE_OFTEN_TURNS_NW = dedent("""\
        This is a Utilities Engine, but often turns up with NW Gateway use.
        Review the SAP notes and if the error cannot be corrected an Incident report will have to be logged with SAP""")
    SAP_GATEWAY_SYSTEM_USERS_UTILITIES_REPORT = dedent("""\
        This is a Utilities Engine, but often turns up with NW Gateway use.
        Review the SAP notes and if the error cannot be corrected an Incident report will have to be logged with SAP. SAP Multichannel Foundation for Utilities; Not relevant as engine indicator (ID 1863) Inactive
        Auditing needs to be executed in the SAP Gateway system. The total number of active online users is aggregated by the function module /IWFND/METERING_AUDIT_FOR_UTIL using the metric ID 1843 / Active users multichannel. If a third-party user management system is used instead of SAP Netweaver Gateway to manage active online B2C users, make sure that the table /iwfnd/i_met_tgu is maintained before executing an auditing run. The entries in this table can be maintained easily using the report /IWFND/R_METERING_TECH_USERS. Please check whether the note 2217744 has been applied to your system before executing an auditing run. Please check whether the note 2335435 has been implemented due to the measurement function module determinates an incorrect number of “Gateway user”.""")
    PRODUCT_PART_ERP_CORE_PRODUCTS_LICENSED = """The Product is now part of the ERP core products and not licensed separately"""
    HANA_RUNTIME_COVERED_EVALUATION_ACTIVE_CUSTOMER = dedent("""\
        Engine usage (ID 0351 and 0354) is measured for a specified audit period, which is the last calendar year. The database size (0350) is relevant for the evaluation only if at least one of the IDs 0351-0354 is active. If none of them is active, there will be no result transferred into the evaluation.
        SLT included in HANA Runtime licenses - check what Database is system running on that its being measuredon, if HANA its covered, if anything but HANA its not covered by Runtime Licenses and customer might need enterprise edition(ask customer  where its replicating to and if HANA its ok and covered by Runtime license, if oracle or else they will need enterprise license)""")
    SAP_MULTICHANNEL_FOUNDATION_UTILITIES_RELEVANT_ENGINE = """SAP Multichannel Foundation for Utilities; Not relevant as engine indicator (ID 1863) Inactive"""
    GATEWAY_SYSTEM_USERS_SAP_NUMBER_ACTIVE = """Auditing needs to be executed in the SAP Gateway system. The total number of active online users is aggregated by the function module /IWFND/METERING_AUDIT_FOR_UTIL using the metric ID 1843 / Active users multichannel. If a third-party user management system is used instead of SAP Netweaver Gateway to manage active online B2C users, make sure that the table /iwfnd/i_met_tgu is maintained before executing an auditing run. The entries in this table can be maintained easily using the report /IWFND/R_METERING_TECH_USERS. Please check whether the note 2217744 has been applied to your system before executing an auditing run. Please check whether the note 2335435 has been implemented due to the measurement function module determinates an incorrect number of “Gateway user”."""
    ID_USERS_INACTIVE_ACCESS_LOG_SAP = dedent("""\
        Numbers need to be confirmed by customer Report RSBPCA_NW_AUDIT
        Metric ID 3152, 3153 and 3154 count deleted/expired/locked users (generally called “inactive users”) who have an access log record during the past 12 months. For the Planning and Consolidation users, ID 3154 counts the inactive users who have an access log record but don’t have a date stamp. ID 3152 and 3153 counts the inactive users who have both access log and date stamp entries.
        Please check note 3150518 and let us know if there is any SAP Analytic Cloud Users are using BPC as this could also trigger the measurement of SAP ID 0380?
        Do you use the Transaction RSPLAN as this could also trigger the measurement of SAP ID 0380?
        Also Sold with metric Revenue""")
    PREMISE_PRODUCT_FUNCTIONALITY_RETIRED_CLOUD_PRODUCTS = dedent("""\
        On premise Product and functionality has been retired
        Cloud Products available
        PL 2021 1""")
    MEASUREMENT_METRIC_MATCH_CURRENT_PL_METRIC = """The measurement Metric does not match the current PL metric Transactions. Consider Dialog users of system measured for reconciliation"""
    DEALS_HEDGING_INDICATE_USE_ACCOUNTING_RELATIONSHIPS = dedent("""\
        Indicator for N303. PLease see SAP Circle for more additional information.
        In SAP Treasury and Risk Management, Lc_pHedge_rel and LC_Deals are related but serve different purposes:
        1.	Lc_pHedge_rel: This is typically associated with hedge accounting. It involves managing and documenting the relationships between hedging instruments and the items being hedged.

        2.	This ensures compliance with accounting standards and helps in reducing volatility in financial statements1.
        3.	LC_Deals: This refers to the actual transactions or deals made in the treasury system. These can include various financial instruments like loans, deposits, and derivatives. The deals are recorded and managed through the lifecycle of the transaction, including settlement, valuation, and accounting2.
        The correlation between the two lies in the fact that Lc_pHedge_rel often references the deals recorded in LC_Deals to establish and manage hedging relationships. Essentially, the deals (LC_Deals) provide the transactional data that is used in the hedge accounting process (Lc_pHedge_rel).

        lc_phedge_rel could indicate a use of LC_Deals, but lc_deals would not indicate a use of Lc_hedge_rel?

        Lc_pHedge_rel could indicate the use of LC_Deals because it often references the deals recorded in LC_Deals to establish and manage hedging relationships. However, LC_Deals would not necessarily indicate the use of Lc_pHedge_rel since not all deals are used for hedging purposes.
        In summary:
        •	Lc_pHedge_rel can reference LC_Deals.
        •	LC_Deals does not inherently reference Lc_pHedge_rel.""")
    SAP_ADVANCED_TRACK_TRACE_PHARMACEUTICALS_BASE = dedent("""\
        PL 2023 Q1 We are merging SAP Advanced Track and Trace for Pharmaceuticals, base package (7020253) with all available country versions
        (7018168, 7018169, 7018170, 7018171, 7018795, 7018796, 7019117, 7019726) into one offering named SAP Advanced Track and
        Trace for Pharmaceuticals (7020970)
        • No Change to Metric or Pricing. Former country versions are now bundled into the former base package.""")
    S4_LICENSE_FURTHERMORE_REQUIRED_CORE_STANDARD = """License is not furthermore required in S4 Core (standard S4 license). The assigned Self-Declaration with metric ID N369 has been also deactivate."""
    USE_FOLLOWED_RELEVANT_PREREQUISITE_7018652_SAP = """Use to be followed up relevant - prerequisite 7018652 SAP S/4HANA Enterprise Mgmt for Professional Use"""
    SAP_DIGITAL_ACCESS_REQUIREMENTS_NOTES_NOTE = dedent("""\
        In case customers cannot fulfil above's requirements they can leverage the following SAP notes to estimate the historical consumption of Digital Access documents:

        Note 2644139 - Digital Access: Estimation Tool for SAP ERP (ECC)
        Note 2644172 - Digital Access: Estimation Tool for SAP S/4HANA

        Important: Above's SAP notes 2644139 and 2644172 have been designed to only deliver an approximated number and do not replace the measurability requirements for SAP's Digital Access licensing model.""")
    ORIGINAL_PROCUREMENT_SALES_SERVICE_ORDER_TABLES = """Some of the original Procurement, Sales and Service Order Tables have been co-opted in the Digital Documents count/ measurement"""
    NOTE_AVAILABLE_RESULTS_YEAR_PLEASE_4 = """Please note, that only 4 weeks after implementing the note (2128509), entries will be available in the system. Since the function module measures the results of the last complete calendar year (period = c), the measurement results will be available in the USMM log file in the following year after the implementation of the note."""
    CREATED_SAP_SALES_ORDER_ENGINE_ERP = """The Sales Order Engine in SAP ERP and SAP S/HANA is used to measure the number of relevant sales and distribution documents created in a given period. How these items are created is of central importance, especially when they are created in the background without user interaction."""
    SPECIFIC_FUNCTION_MODULE_USED_5349_BASED = """Indicator for ID 373. Based on specific capabilities the function module checks if fashion specific functionality is used (Fashion (5349)). If used, the function module will return 1 for 5349."""
    INDICATOR_N722 = """Indicator for N722"""
    PRODUCT_LONGER_STANDALONE_PART_SAP_NETWEAVER = dedent("""\
        No longer a standalone product
        The product is now part of SAP NetWeaver Runtime.""")
    MEASUREMENT_RELEVANT_ANYMORE_PRODUCT_PART_BI = """Measurement is not relevant anymore as this product is part of BI Suite."""
    SAP_NOTE_REPORT_PRODUCTIVE_USER_PLEASE = """Please have a look at the following SAP note for information on how to determine the number of users for this product: 2271318. The report GRAC_MANAGED_USERS_COUNT is available via SAP note 3053888. The report has to be executed for system xxx productive client where Access Control is in use. If the same user has multiple accounts in different productive clients, this user should only be counted once."""
    LONGER_PART_PRICE_LIST = """No Longer part of Price List"""
    INDICATOR_ID_745 = """Indicator ID 745"""
    REACH_RENEWED_FORM_PART_PRODUCT_FUTURE = """REACH is not being renewed and will form part of the Product in future"""
    PRODUCT_ANYMORE_PART_ERP = """No self-declaration product anymore as this product is part of ERP"""
    TRANSACTION_REPORTS_MANAGER_AUDIT_SUSPICIOUS_COMPARE = dedent("""\
        Audit suspicious transaction
         Compare against known fraudulent patterns/behavior
         Identify error-prone transactions
         Reports generated as a result of one or more PATTERNS
         Reports can be delivered to LP area manager, district manager, etc.
         Drill-down to specific transaction details
         Create CASE to investigate further
         Define additional PATTERN variants
         Collaborate with store managers""")
    PROCUREMENT_GOODS_SERVICES_SPEND_SPEND_VOLUME = dedent("""\
        Spend Volume is defined as the total amount of a company’s annual expenditure for the procurement of all
        direct and indirect goods and services. It includes cost of goods sold (COGS), maintenance, repair and
        operations (MRO), procurement card (P-Card), travel & expense (T&E), and services spend. It excludes HR
        spend (salaries etc.), as well as inter-company transfers""")
    INDICATOR_1451 = """Indicator is 1451"""
    PROCUREMENT_GOODS_SERVICES_SPEND_DETERMINATE_RELEVANT = dedent("""\
        (e.g. how to determinate the relevant metric)
        Spend Volume is defined as the total amount of a company’s annual expenditure for the procurement of all
        direct and indirect goods and services. It includes cost of goods sold (COGS), maintenance, repair and
        operations (MRO), procurement card (P-Card), travel & expense (T&E), and services spend. It excludes HR
        spend (salaries etc.), as well as inter-company transfers.""")
    METRIC_ADDITIONAL_INFORMATION_DETERMINATE_RELEVANT_PERSON = dedent("""\
        Additional information (e.g. how to determinate the relevant metric Person)
        The above metric is solely stored in the Persons table of the Data Connect database. The total number of
        entries can be determined by executing the following:
        Select COUNT(*) from PERSONS""")
    DETERMINE_NUMBER_CORES_FIND_TECHNICAL_INFORMATION = dedent("""\
        DETERMINE NUMBER OF CORES
        Find technical information on how to determine the number of cores in the documentation:https://support.sap.com/content/dam/support/en_us/library/ssp/my-support/systems-installations/system-measurement/information-about-sap-system-measurement/documentation/determine-number-of-cores-technical-information.pdf""")
    NUMBER_PROCESSOR_CORES_X_CPU_PROCESSORS = dedent("""\
        To understand more on CPU sockets, hyper threading etc Check here.
        The total number of physical CPU cores on a host machine is calculated with the formula:
        (The number of Processor Sockets) x (The number of cores/processor) = The number of physical processor cores
        Only processor sockets with installed processors must be considered.

        If hyper-threading is supported, calculate the number of logical processor cores by using the formula:
        (The number of physical processor cores) x (2 threads/physical processor) = the number of logical processors

        Finally, use a single formula to calculate available processor resources that can be assigned to VMs:
        (CPU sockets) x (CPU cores) x (threads)

        For example, if you have a server with two processors each having 4 cores and supporting hyper-threading, then the total number of logical processors that can be assigned to VMs is:

        2(CPUs) x 4(cores) x 2(HT) = 16 logical processors

        One logical processor can be assigned as one processor or one CPU core for a VM in VM settings.""")
    SAP_IDENTITY_MANAGEMENT_USAGE_FREE_IDENTITIES = """Identity Management usage is for free for all identities that are managed in SAP applications only(see engine sheet). Validate with the customer if IDM is being used outside SAP and only those employees should be entered in self declaration form"""
    INDICATOR_USE_ID = """Indicator of use ID 1345.1346.1347"""
    WAREHOUSE_INDICATOR_ID_1306_SMALL_1311 = """Indicator ID 1306 small warehouse & 1311 medium warehouse"""
    SAP_PROCESS_ORCHESTRATION_INLCUDED_PART_FUNCTIONALITY = """SAP Process Orchestration Inlcuded as part of Functionality for Corporate to Bank (SWIFT) Network"""
    INDICATOR_ID_1240_SAP_PROCESS_ORCHESTRATION = dedent("""\
        Indicator ID 1240
        SAP Process Orchestration Inlcuded as part of Functionality for Corporate to Bank (SWIFT) Network""")
    INDICATOR_USE_ID_1406 = """Indicator of Use ID 1406"""
    INDICATOR_USE_5380 = """Indicator of use 5380"""
    INDICATOR_USE_ID_3331 = """Indicator of Use ID 3331"""
    INDICATOR_USE_ID_3315 = """Indicator of Use ID 3315"""
    Indicator_N250 = """Threshold value 1. Indicator for N250-255"""
    SAPS4HANAManufacturingforProductionEngineeringOperations = dedent("""\
    Please see SAP Circle for additional information on measurement""")
    Inidcator_N286 = """Indicator for ID N286"""
    IMPLEMENTRENOTE_2044508 = dedent("""\
    Please implement the notes 2044508 (User survey RE-FX: Conversion of data retrieval) and 2344334
    (RE-FX user measurement: Deleted user and SAP Note 2044508). This is to ensure that only those RE
    users are counted who have been active over the past four months. Excluded hereof are deleted users,
    those are not counted.""")
    IMPLEMENTRENOTE_2682691 = dedent("""\
    Please implement the note 2682691 (Update of 6009 and 6010). This is mandatory need to audit for new
    SAP Contract and Lease Management License. Please be aware that counted Users in 6009 are also shown in 6007
    Please implement the note 2682691 (Update of 6009 and 6010). This is mandatory need to audit for new
    SAP Real Estate Portfolio Management License. Please be aware that counted Users in 6010 are also shown in 6007.""")
    IMPLEMENTRENOTE_3046844 = dedent("""\
    Please implement the note 3046844 as there is an additional method for system measurement according
    to key figure 6014 provided. This metric is only relevant for S4/HANA contracts.""")
    INDICATOR_970 = """Indicator of use ID 970"""
    Indicator_972 = """Indicator of use ID 972"""
    Indicator_974 = """Indicator of use ID 974"""
    INIDCATOR_1215_1230_1240 = """Indicator of use ID 1215, 1230, 1240"""
    REALESTATE_Objects = dedent("""\
    3.1 Real Estate Classic
    Relevant objects are rental units and their area. Customizing determines whether a rental unit is commercial or not.
    The following objects are counted:
    Object: Number of rental units (apartments - non-commercial)
    Type: Residential use
    Area in m²: Commercial use
    Area in ft²: Commercial use
    Here is an example of the count result in a system where both commercial and residential real estate are managed:
    Unit
    ID
    RREM: rental units (apartments)
    Number
    6000
    CREM: square meters (in thousands)
    3,458
    6001
    CREM: square feet (in thousands)
    4,682
    6002
    93,334
    In this client, 3,458 residential units, 4,682,000 m², and 93,334,000ft² of commercial area are rented out.
    Note that the figures for area in this table must be multiplied by 1,000 to give the actual area.
    Residential rental units are rental units whose usage type refers to an internal usage type of usage category
    1 "non-commercial". In this case, the number of existing units is counted. For commercial and mixed-use
    rental units, the rented area is determined. The reference area is totaled according to Customizing (this is
    defined by usage type). If no reference area is defined for a usage type in Customizing, then ALL areas that
    are assigned to the rental unit are calculated.  If no area exists at all for a usage type (such as garages) in a
    client, then the area is counted as an apartment (ID 6000).
    Prerequisite:
    In Customizing, you must make the following settings for the ISO code for square meters and square feet for
    every client in the SAP Units of measurement table, T006:
    ▪ MTK for m2 (M2 in delivery customizing)
    ▪ FTK for ft2 (FT2 in delivery customizing)
    You can find the settings for the ISO code under:
    ▪ SAP Easy Access → Tools→ Customizing → IMG →Execute Project → SAP Reference IMG →
    SAP NetWeaver → General Settings → Check Units of Measurement → ISO codes
    If only one ISO code is maintained, the non-maintained code is converted into the maintained one. If no ISO
    code is maintained, an error appears.
    Areas in other units are converted into m² if the ISO code for m2 is maintained.
    The Customizing settings for the usage types and reference areas must be correct.
    If Customizing settings are incorrect, an error is logged. If necessary, note the further information in the log.
    3.2 Real Estate Flexible + Land Use Management
    The relevant objects for RE-FX are the rental objects. As with RE Classic, Customizing determines how a
    rental unit is used. The relevant objects for LUM are the parcels.
    The number is determined on the measurement key date. Rental objects are generally counted irrespective
    of their type, which means that rental spaces and pooled spaces are treated as rental units. Rental objects
    are assigned to one of the IDs according to the usage category of the internal usage type to which the
    external usage category of the rental object in Customizing refers. Condominium rental objects that are
    linked with rental objects in the manager company code are only counted once.  Objects that have been
    deleted, flagged for deletion, or whose validity has ended at the time of measurement are not counted. The
    IDs 6004, 6005, 6006, and 6008 are returned with a value of "0" if there are fewer than 100 objects of the
    usage category concerned in the client. RE Classic objects are not counted if the client has been migrated to
    RE-FX.
    The RE user measurement takes place using the system load monitoring data (see transaction ST03). The
    following two requirements must therefore be met:
    • The Total Collector (see ST03) for the areas WM (user profile, transaction profile) and WN (user
    profile) must be activated (to create weekly aggregate, monthly aggregate, and TOTAL).
    • The Total Collector (see ST03) for the areas WM (user profile, transaction profile) and WN (user
    profile) must be activated for a meaningful period (at least three months).
    These system analyses are used to determine which system user called which RE transactions. All users
    who called a RE transaction are recorded. No distinction is made between a transaction to display, change,
    enter, or analyze RE data. The only relevant factor is that the transaction is assigned to the RE-FX
    application. These are mostly transactions that begin with RE and that belong to one of the packages RE_*,
    /CEERE/*, or GLO_REFX*. The number of RE users is returned as "0" if no more than three RE users are
    counted per client.
    If any aspects of the RE user measurement are unclear, you can view detailed information about which
    users were counted using a special program that can be installed with SAP Note 1786263.
    The key figure for SAP Contract & Lease Management (ID 6009) takes into account all transactions belong
    to one of the packages RE_*, /CEERE/* or GLO_REFX*.
    The key figure for SAP Real Estate Portfolio Management (ID 6010) takes into account all valid transaction
    calls in accordance with key figure 6007, minus the transactions already covered in key figure 6009 (i.e.
    users with a transaction from 6007, minus users already counted in 6009).
    The key figure 6014 is determined using the module RE_AUDIT and is based on the objects in the system at
    the time of measurement (contract, building, property, architectural objects). Only objects whose validity end
    date is later than or the same as the measurement time are counted. Objects with a deletion flag are not
    counted. The measurement is performed for each client.
    The individual object types are counted according to the following criteria:
    Contracts: All contracts (of all contract types) for which the contract end (RECNCNENDABS) is later than or the same
    as the measurement time are counted. Contracts with a deletion flag are not counted.
    Building: All buildings are counted for which the valid-to date (REBDOBJVALIDTO) is later than or the same as the
    measurement time.
    The following special features must be taken into account for buildings:
    • If there are architectural buildings (REBDISUSAGEBU is active), either only the usage buildings or
    only the architectural buildings are counted. In this case, only the object type (usage or AO) for
    which the respective absolute number is larger at the time of measurement is counted.
    • If the indicator REBDISUSAGEBU is not active, usage buildings and architectural objects are
    counted.
    Property:
    All properties counted for which the valid-to date (REBDOBJVALIDTO) is later than or the same as the
    measurement time.
    The following special features must be taken into account for properties:
    • If there are architectural properties (REBDISUSAGEPR is active), either only the usage properties or
    only the architectural properties are counted. In this case, only the object type (usage or AO) for
    which the respective absolute number is larger at the time of measurement is counted.
    • If the indicator REBDISUSAGEPR is not active, usage properties and architectural objects are
    counted.
    Architectural objects:
    • All architectural objects are counted for which the valid-to date (REBDOBJVALIDTO) is later than or
    the same as the measurement time.
    • The number of architectural objects for whose object type REBDISUSAGEBE, REBDISUSAGEBU,
    or REBDISUSAGEPR is active is deducted from the total number determined in this way.
    • If you require more detailed information about which objects are counted, you will find a utility
    program in SAP Note 3046844 that lists this information.
    In case that you want to understand which RE transactions are relevant for Contract & Lease and Real
    Estate Portfolio Management, please use the SAP Note 1646595 (ERP) and 2444992 (S/4HANA
    All the IDs are evaluated, irrespective of whether the contractual agreement with the customer provides for
    licensing based on the numbers of users or on the number of objects. It is the responsibility of the contract
    partners to use the agreed ID for the evaluation and for any re-licensing that may be required.
    For customers with mixed holdings, it is not possible to distinguish in the measurement whether an RE user
    manages residential or commercial real estate. The measurement always returns the total number of RE
    users. It therefore only provides one point of reference for licensing. In this case, you need to agree with your
    responsible SAP Account Executive (sales representative) on the ratio of RE users that manage commercial
    real estate to the total number of RE users.""")
