from enum import StrEnum, unique
from textwrap import dedent


@unique
class OtherLicensingInformation(StrEnum):
    TIME_TRACKING_CORE_HR_RELEVANT_COMPATIBILITY = dedent("""\
        Time Tracking and Core HR is only relevant for Compatibility Pack -> Please implement SAP note 3410664""")
    MASTER_RECORDS = """Was Master Records"""
    MEASURED_LICENSING_PRODUCT_USED_RESULTS_METRIC = """1) There are different licensing models for this product. The licensing model used in your contract determines how the measured results are evaluated. Only if the measured metric is the same as the licensed metric will the measured numbers be used for the evaluation. Otherwise, we will regard the results merely as an indicator that the product is in use."""
    FINANCIAL_OBJECTS_NUMBER_ALM_RM_ID = dedent("""\
        Attention: With the current measurement program, it is not possible to clearly distinguish the number of financial objects for RM (ID 213) and ALM (ID 223). Therefore, the number of financial objects measured for ALM and RM is always equal in the measurement log. This means that the number of financial objects measured is either generated in RM, ALM, or in both applications.
        For this reason, for the evaluation the number of ALM financial objects (ID 223) measured should be compared with the sum of financial objects of ALM plus the financial objects of RM licensed. The number of ALM financial objects always corresponds with the number of RM financial objects.""")
    BCA_THRESHOLD_VALUE_1_DEPOSITS_BANKING = dedent("""\
        (BCA)
        Threshold value 1 (Deposits for Banking)""")
    SAP_MANAGEMENT_LOANS_BANKING_SUITE_EDITION = dedent("""\
        SAP Loans Management for Banking, Suite Edition can also use functions in the following components:
        • SAP Collateral Management (FS-CMS)
        • SAP Reserve for Bad Debts (FS-RBD)
        • SAP Funding Management (FS-TXS)""")
    SAP_HANA_APPS_BW_EDITION_4HANA = dedent("""\
        The Following products Contains Run Time License for SAP LT
        SAP Data Intelligence,
        SAP BW 4HANA,
        SAP HANA RT for Apps,
        SAP BW 4HANA RT,
        SAP HANA runtime edition for applications and SAP BW-Partial licensed by HANA SAP Application Value (“HANA REAB-Partial”)
        SAP HANA for Apps,
        SAP HANA, Limited Runtime edition for Applications HANA Apps Only HANA Apps only,
        SAP HANA data replication option,
        SAP HANA runtime edition for applications and SAP BW licensed by HANA SAP Application Value
        SAP Information Lifecycle Management""")
    SAP_MOBILE_PLATFORM_MOBILE_LICENSED_NETWEAVER = dedent("""\
        SAP Mobile Platform package permits access to Sybase Unwired Platform to run mobile apps, SAP NetWeaver Gateway technology to extend the use of licensed SAP applications to mobile devices, and the SAP Afaria® mobile device management solution to provide security on those mobile devices.

        SAP Mobile Platform and SAP Mobile Platform, Single App Option. Each referenced SAP Mobile Platform license includes SAP NetWeaver Gateway.
        Each such SAP Mobile Platform User may Use SAP NetWeaver Gateway as follows: each SAP Mobile Platform User is licensed to Use SAP NetWeaver Gateway provided with the SAP Mobile Platform for the sole purpose of enabling
        (1) any SAP Mobile Applications supported on SAP Mobile Platform and licensed by Licensee under the Agreement on a per user basis, solely to interface with the Software and/or third party software licensed under the Agreement and/or
        (2) any Licensee owned/licensed mobile applications, solely to interface with the Software and/or third party software licensed under the Agreement via SUP.""")
    LICENSED_METRICS_RELEVANT_PRODUCT = """Other Licensed Metrics are relevant for this product"""
    PRODUCT_PRODUCT_SOLD_STAND_LONE_PER = dedent("""\
        The Product is not sold as a stand lone product.
        As per PL2020_1 the product was removed from the ECC On Premise price list and the functionality has been moved to: 7018705 (S4HANA)""")
    USAGE_SYSTEM_SAP_HANA_CONTAINER_MDC = """In a SAP HANA Multi-Database Container (MDC) system, the main memory usage is captured both for the whole system (global usage) and for individual tenant databases (local usage)."""
    SYSTEMS_NUMBER_NUMBER_USED_METRIC_DEFINED = dedent("""\
        Number of used systems
        The metric is defined as the number of connected active systems to SAP QIM.
        So, the provided measurement module is counting this number for a given period in time.""")
    METRICS_AVAILABLE_SEE_ENGINE_SHEET_N173 = dedent("""\
        Other Metrics are available See Engine sheet
        N173 Managed users
        N174 Employees and
        N175 Non employees""")
    MATERIAL_ID_09SC_094Y_093Y_094Z = dedent("""\
        Material 7020198 = ID 09SC
        09SC = 094Y + 093Y
        094Y = 0942 + 0943
        093Y = 0932 + 0933

        Material 7020197 = ID 094Z
        094Z = 0944 + 0945

        Material 7020329 = ID 09SR
        09SR = 094X + 093X
        094X = 0940 + 0941
        093X = 0930 + 0931""")
    MEASUREMENT_RESULTS_SAP_SPEC_2000_USED = """The measurement results for SAP SPEC 2000 are not used in the evaluation because it does not require a separate license."""
    CALL_SUMMARIZED_JIT_CALLS_NUMBER_ID = dedent("""\
        The following objects are counted:
        The number of components groups in a summarized JIT call (because of the possibility of a long-running summarized call with many items)
        The number of calls in a sequenced JIT call


        ID 1100 Reliable  The units given above (summarized JIT call and calls synchronous with production) can be used as reliable values for the Just-in-time Process for Suppliers product.
        ID 1101 Indicator  For the SAP Lean Manufacturing for Automotive and SAP Sequenced Manufacturing for Automotive products, the units given above (summarized JIT call and calls synchronous with production) can only be used as indicators, as both products are sold under other metrics.""")
    OPENTEXT_SAP_CHAPTER_ARCHIVING_SP1_LICENSE = dedent("""\
        For further information, please see Chapter 26.2 in OpenText Archiving and Document Access for SAP Solutions 10.5.0 - Scenario Guide
        With Release 1050_700 the function module provides counts for each client of the SAP system.
        From SAP Archiving by OpenText 10.5, Support Package 1 (SP1) the OpenText license measurement will consolidate users from multiple SAP systems and clients. A detailed manual on the consolidated license audit is available in OpenText Knowledge Centre (https://knowledge.opentext.com), https://knowledge.opentext.com/knowledge/cs.dll/Open/56784012 10.5 SP1 (Chapter 26).""")
    UNIT_INVOICE_DESCRIPTION_COUNTING_UNITS_EQUAL = """The counting unit “invoice” of units 1150/1151 is equal to the unit “documents with VIM workflow/ ICC Data Extraction”. Based on questions about the old description “invoice” the new IDs have an enhanced description which better describes what is counted."""
    NOTE_LAST_PLEASE_IMPLEMENT_2397425_GET = """Please implement the note 2397425 to get the new IDs (1175/1176) with more stable results due to change of measurement period from last 12 months to last full calendar year. If you implemented the note already with the version of 2017-04-28, please pay attention to note 2503173."""
    FUNCTION_MODULE_ENTRIES_1203_IDS_MEASUREMENT = dedent("""\
        1) The IDs 1200-1203 are not relevant for the evaluation, due to they were replaced by the measurement function module FSCM2_AUDIT.
        When FSCM2_AUDIT performs measurement,
         For FIAR, function module FSCM2_AUDIT_AR_PI is called, and it return entries for 1203, 1205 and 1206;
         For FICA, function module FSCM2_AUDIT_CA is called, it return entries only for 1203
        In general, Biller Direct licensing is only counting on the customer accounts / business partners (ID 1203). Entries for two other IDs (1205 and 1206) from FIAR are not used at the moment.
        Please see note 1786159 – the function module for SEM Banking may create entries even for non-banking customers.""")
    IDS_RELEVANT_EVALUATION_DUE_REPLACED_1 = dedent("""\
        1) The IDs 1210-1212 are not relevant for the evaluation, due to they were replaced by ID 1230.
        Please see note 1786159 – the function module for SEM Banking may create entries even for non-banking customers.""")
    USE_INDICATOR_RECEIVABLES_MANAGEMENT_PLEASE_SEE = """Replaces 1210, 1211&1212.
    Indicator for use of N285 receivables management. Please see note 1786159 – the function module for SEM Banking may create entries even for non-banking customers. Check if finanical products in use .To avoid double counting of the determined business partners (BPs), the highest value of the metric IDs 1203,
    1215, 1230, and 1240 across all measured productive clients is used for the evaluation of Financial Supply
    Chain Management (FSCM)"""
    NAME_FUNCTION_UNIT = """Name of the function unit FSCM_CR_AUDIT_S4"""
    USE_REPLACES_1210_1211_1212_INDICATOR = dedent("""\
        Replaces 1210, 1211&1212.
        Replaces 1210, 1211&1212. Indicator for use of N285 receivables management. Please see note 1786159 – the function module for SEM Banking may create entries even for non-banking customers. Check if finanical products in use .To avoid double counting of the determined business partners (BPs), the highest value of the metric IDs 1203,
        1215, 1230, and 1240 across all measured productive clients is used for the evaluation of Financial Supply
        Chain Management (FSCM).""")
    USE_MEASUREMENT_FUNCTION_DESCRIBED_SERVES_ASCERTAIN = """The measurement function described serves only to ascertain whether the product is in use or not. If the measured value is equal to or greater than the threshold then the engine is deemed in use"""
    SAP_EXTENDED_WAREHOUSE_MANAGEMENT_REQUIRES_LICENSE = """Only SAP Extended Warehouse Management requires a license based on additional metrics. However, the measurement here should not be applied to SAP Extended Warehouse Management."""
    SAP_EXTENDED_WAREHOUSE_MANAGEMENT_SIZE_WAREHOUSE = """This measurement function module is only relevant for non- SAP S/4HANA systems.
    Please implement note 2295682 before the measurement takes place to get the new metric 1480-1482 which
    focuses on the last 12 months. There are different licensing models for this product. The licensing model in your contract determines how the
    measurements are evaluated. The measurements are used for the evaluation only if the measured metric is the  same as the licensed metric. Otherwise we will regard the results merely as an indicator that the product is in use."""
    WAREHOUSE_SYSTEM_SAP_TASKS_STORAGE_PLC = dedent("""\
        The material flow system (MFS) enables you to connect up an automatic warehouse to SAP Extended Warehouse Management (SAP EWM) without the need for an additional warehouse control unit.

        You can set up the MFS in such a way that warehouse tasks (from an identification point to a storage bin in an automatic high-rack storage area, for instance) are subdivided into smaller tasks. These are passed on step by step to the programmable logic controller (PLC) responsible in each case using telegram communication. The put away and removal from storage of handling units (HUs) can thus take place without the use of another software system.

        You can define capacity limits for communication points (see Communication Point), conveyor segments (see Conveyor Segment), or resources (see Resource). The SAP EWM system then holds back tasks for the PLC as soon as these limits are exceeded. The same applies if the PLC reports that one of the individual elements of conveyance (vehicles, legs, communication points) are subject to malfunction.

        A warehouse management monitor that is supplied as part of this package enables you to track, evaluate, and influence the process.""")
    INDICATOR_N059 = """Indicator for N059"""
    SAP_NOTE_METRIC_ID_MEASUREMENT_FUNCTION = dedent("""\
        * If the measurement function module delivers results, even though the product is not in use, please see
        SAP note 2664498. The metric ID 1450 will be replaced by metric ID 1451 as soon as this SAP note has
        been implemented.""")
    SAP_WAREHOUSE_MANAGEMENT_WAREHOUSE_ITEMS_EXTENDED = dedent("""\
        Not all items are counted when using SAP Extended Warehouse Management in SAP S/4HANA. If you
        only use Basic Warehouse Management, the system will not log the items in the warehouse when the
        license is measured. You can find the functions of basic or advanced warehouse management in the feature
        scope description for SAP S/4HANA for your release (on-premise edition).
        Specify the use of the advanced functions in Customizing for Extended Warehouse Management under
        Master Data → Confirm Use of Advanced Functions. For a list of all functionalities that can(not) be used in
        simple warehouse management, see the Customizing documentation.""")
    SAP_USING_ADVANCED_FUNCTIONS_EXTENDED_WAREHOUSE = """in SAP S/4HANA when using the advanced functions in Extended Warehouse Management. Use indicator for 4450-4457"""
    SAP_FOLLOWING_INCORRECT_DECLARATION_USE_ADVANCED = """in SAP S/4HANA following an incorrect declaration of the use of the advanced functions in Extended Warehouse Management"""
    INDICATOR_N019 = """Indicator for N019"""
    METRIC_LICENSING_MEASURED_LICENSED_BLADES_ID = dedent("""\
        Until mid-2007, SAP NetWeaver BI Accelerator was licensed according to the number of blades (ID 1550). The new metric is the size of the main memory of the productive blades (ID 1552). Therefore, the relevant measurement value depends on the licensing model.

        There are different licensing models for this product. The licensing model used in your contract determines how the measured results are evaluated. Only if the measured metric is the same as the licensed metric will the measured numbers be used for the evaluation.""")
    METRIC_ALSO_SOLD_INSTALLATIONS_CONFIRM_1 = dedent("""\
        More than 1 metric
        also sold as Installations
        Confirm use if indicator measured. Please select each of the Open Hub destinations (the blue icon with the gold ring in the example below) and send us the screen shot of the details.""")
    METRIC_ALSO_SOLD_INSTALLATIONS_1 = dedent("""\
        More than 1 metric
        also sold as Installations""")
    USE_PRODUCTIVE_SYSTEMS_SYSTEM_HIGHEST_VALUE = dedent("""\
        Of all the productive systems, the system with the highest value is used for the evaluation.
        The measurement function described serves only to ascertain whether the product is in use or not. If the threshold is exceeded, the engine is deemed in use.
        If not measured but licensed Check the test report FP_AUDIT_TEST_EXT, which allows you to identify all productive, interactive customer forms, for more info- SAP note 2001322 .""")
    CODE_CHANGE_UNIT_ID_1842740 = dedent("""\
        The unit ID 1842 is hard-coded in the function module /IWFND/METERING_AUDIT_FOR_UTIL in 740.
        The code change from 1842 to 1843 has only been performed for higher releases (as of SAP_GWFND 750 SP11). In order to change the behaviour, the code must be downported to SAP NetWeaver 740 or via note 2712738.""")
    GATEWAY_SYSTEM_USERS_SAP_NUMBER_ACTIVE = """Auditing needs to be executed in the SAP Gateway system. The total number of active online users is aggregated by the function module, /IWFND/METERING_AUDIT_FOR_UTIL using the metric ID 1843 / Active users multichannel. If a third-party user management system is used instead of SAP Netweaver Gateway to manage active online B2C users, make sure that the table /iwfnd/i_met_tgu is maintained before executing an auditing run. The entries in this table can be maintained easily using the report /IWFND/R_METERING_TECH_USERS. Please check whether the note 2217744 has been applied to your system before executing an auditing run. Please check whether the note 2335435 has been implemented due to the measurement function module determinates an incorrect number of “Gateway user”."""
    JAVA_INSTALLATIONS_MEASURED_PLEASE_SEE_SAP = """JAVA installations can now be measured - please see the SAP Engine Note ID 2320"""
    REMOVAL_PRICELIST_2020_REPLACED_7020301_SAP = """removal from pricelist in 2020 and replaced by 7020301 SAP S/4 HANA Asset Management for resource scheduling"""
    CURRENTLY_PRODUCT_SOLD_SAP_INFORMATION_LIFECYCLE = """Currently product sold as SAP Information lifecycle management."""
    CONSOLIDATION_ID_PLANNING_METRIC_31573158 = dedent("""\
        Professional vs. Standard Use
        Metric ID 3157 and 3158 are the replacement of the ID 3156. The initial value of 3157 and 3158 is 0. As the counting of these two IDs is based on the usage of Planning and Consolidation, the values of 3157 and 3158 are not fully counted when users just start to use Planning and Consolidation. The reasonable values for 3157 and 3158 should include all the BPC users after running Planning and Consolidation for 12 months. Alternatively, whenever the sum of 3157 and 3158 is greater or equal to that of 3156, you can also consider it a start time to use metric ID 3157 and 3158.

        Consolidation vs. Planning:
        Metric ID 3240 and 3241 respectively counts professional and standard users using consolidation functionalities, while metric ID 3242 and 3243 respectively counts professional and standard users using general planning functionalities. Consolidation functionalities covers all the activities you perform in Journal, Controls, Controls Monitor, Ownership Manager and Consolidation Monitor. Besides them, other functionalities in BPC are treated as planning functionalities.
        As the Planning and Consolidation Application has different licensing models, the licensing model used in your contract determines how the measurement results are evaluated. Only when the measurement metric is the same as the licensed metric, the measured numbers can be used for evaluation. Otherwise, the measurement results will only be taken as an indicator indicating that the product is in use.

        S/4HANA:
        SAP BOBJ Plan & Cons addon S/4H: Metric ID 3151 is the sum of metric IDs 3157 and 3158. It is calculated only for BPC Optimized, i.e. for a BPC embedded into S/4.""")
    ID_PLANNING_CONSOLIDATION__315731583156 = dedent("""\
        Professional vs. Standard Use
        Metric ID 3157 and 3158 are the replacement of the ID 3156. The initial value of 3157 and 3158 is 0. As the counting of these two IDs is based on the usage of Planning and Consolidation, the values of 3157 and 3158 are not fully counted when users just start to use Planning and Consolidation. The reasonable values for 3157 and 3158 should include all the BPC users after running Planning and Consolidation for 12 months. Alternatively, whenever the sum of 3157 and 3158 is greater or equal to that of 3156, you can also consider it a start time to use metric ID 3157 and 3158.""")
    DISCONTINUED_PRODUCT_CLOUD_AVAILABILITY_DSAG_PL = """Discontinued product; cloud availability -Reference DSAG PL changes 2021 Q1"""
    MEASURED_LICENSING_USED_RESULTS_METRIC_DIFFERENT = """There are different licensing models for these products. The licensing model used in your contract determines how the measured results are evaluated. Only if the measured metric is the same as the licensed metric will the measured numbers be used for the evaluation. Otherwise, we will regard the results merely as an indicator that the product is in use."""
    REMOVAL_PRICELIST_2019Q1_AVAILABLE_CLOUD_SOLUTION = """Removal from pricelist in 2019Q1 now available as cloud solution 8005242,8005243, 8005244"""
    USAGE_INDICATOR_THRESHOLD_VALUE = """Usage Indicator Threshold value 1_x000D_"""
    LICENSING_PRODUCT_MEASUREMENTS_METRIC_DIFFERENT_MODELS = """There are different licensing models for this product. The licensing model in your contract determines how the measurements are evaluated. The measurements are used for the evaluation only if the measured metric is the same as the licensed metric. Otherwise we will regard the results merely as an indicator that the product is in use."""
    SAP_ERROR_IGNORE_RESULTS_ENGINE_SHEET = """SAP error, ignore results, no engine sheet available on sap portal"""
    RELEVANT_RELIABLE_VALUES_PREREQUISITES_ACCORDING_NOTE = """* Relevant: Reliable values only if prerequisites according to note 2738406 are fulfilled."""
    INQUIRY_PURCHASE_ORDER_F_CONTRACTS_K = dedent("""\
        Inquiry A
        Purchase Order F
        Contracts K
        Scheduling Agreement L""")
    C_DELIVERY_MEMO_REQUEST_SERVICE_CONTRACTS = dedent("""\
        Inquiry A
        Quotation B
        Sales order C
        Product proposal C
        Delivery schedule E
        Delivery Schedule with external service F
        Contract G
        Returns H
        Free-of-Charge delivery I
        Credit memo request K
        Debit memo request L
        Service contracts Field T350-Service
        Service contracts with revenues Field T350-Service""")
    DELIVERY_SALES_ORDERS_U_E_SCHEDULE = dedent("""\
        Sales orders u
        Delivery E
        Delivery schedule with external service F
        Return H
        Free-of-Charge delivery I
        Debit memo request L""")
    CREATED_SAP_SALES_ORDER_ENGINE_ERP = """The Sales Order Engine in SAP ERP and SAP S/HANA is used to measure the number of relevant sales and distribution documents created in a given period. How these items are created is of central importance, especially when they are created in the background without user interaction."""
    CREATED_SAP_MEASUREMENT_INDICATOR_USAGE_HANA = dedent("""\
        This measurement is an indicator of usage of HANA Enterprise edition where data connection methods based on standard protocols (ODBC, JDBC, ODBO, and OData).
        The Sales Order Engine in SAP ERP and SAP S/HANA is used to measure the number of relevant sales and distribution documents created in a given period. How these items are created is of central importance, especially when they are created in the background without user interaction.""")
    LICENSED_METRICS_RELEVANT_PRODUCT_REVENUE = """Other Licensed Metrics are relevant for this product - Revenue"""
    PLEASE_SAP_COUNTED_MEASUREMENT_NOTE_IMPLEMENT = dedent("""\
        1) Since 2002, real estate for commercial use has been sold on the basis of users. Therefore, the measurement results of the IDs 6001 and 6002 are only relevant if licensing is based on area (under the “old” price model).
        2) IDs 6000 and 6008 are added together to produce the total number of rental units.
        3) After applying SAP Note 1415175: If there is data for both RE Classic and RE-FX in one client, the assumption is that this client has been migrated. In this case, only the RE-FX objects are counted. The new ID, 6008, is used in place of the previous ID, 6003.
        4) Please implement the notes 2044508 (User survey RE-FX: Conversion of data retrieval) and 2344334 (RE-FX user measurement: Deleted user and SAP Note 2044508). This is to ensure that only those RE users are counted who have been active over the past four months. Excluded hereof are deleted users, those are not counted.
        5) Please implement the note 2682691 (Update of 6009 and 6010). This is mandatory need to audit for new SAP Contract and Lease Management License. Please be aware that counted Users in 6009 are also shown in 6007
        7/9
        6) Please implement the note 2682691 (Update of 6009 and 6010). This is mandatory need to audit for new SAP Real Estate Portfolio Management License. Please be aware that counted Users in 6010 are also shown in 6007.
        Note 2186058 corrects a programming error of the measurement function to ensure that only RE-FX transactions are measured. Please implement the note accordingly.
        In case that you want to understand how the measurement for the Real Estate Management component works, please use the SAP Note 1646595 (ERP) and 2444992 (S/4HANA).""")
    ORIGINALLY_PART_SAP_TREASURY_FINANCIAL_SUPPLY = dedent("""\
        Was Originally Part of SAP Treasury - Financial Supply Chain Management (FSCM)
        Indicator of use for N315, N334""")
    USER_USERS_LOGGED_LOG_SAP_ENGINEERING = """All users are logged who log on through SAP Engineering Control Centre or who set up a connection through the respective CAD interface. The date on which the user logs on, the user name, and the ID (see below) are recorded for each client."""
    OPTIONAL_STRUCTURE_SIZE_INTERFACE_RESULT_FIELD = dedent("""\
        The interface of the function module is as follows:
        FUNCTION TDMS_AUDIT.
        *"-------------------------------------------------------------------------------------
        *"*"Local interface:
        *" IMPORTING
        *" REFERENCE(SGROUP) LIKE RZLLITAB-CLASSNAME OPTIONAL
        *" TABLES
        *" PERIOD STRUCTURE RSUVMPER OPTIONAL
        *" RESULT STRUCTURE RSUVMRES
        *" MESSAGE STRUCTURE RSUVM_MSG OPTIONAL
        *"-------------------------------------------------------------------------------------
        Only the RESULT structure is used. The RESULT-OBJ_COUNT field returns the database size in GB.
        RESULT-APPL : 8070
        RESULT-CLI : Production Client (If not a production system then return 000)
        RESULT-PER_START : No Display
        RESULT-PER-END : No Display
        RESULT-OBJ_COUNT : Database size in GB
        RESULT-UNIT : 8072
        If an error occurs while the database size is being measured, the RESULT-OBJ_COUNT field returns 0.""")
    X_PROMOTION_MANAGEMENT_TRADE_SETUP_FUND = dedent("""\
        . Key capabilities
        x Trade promotion fund setup
        x Trade promotion fund allocations
        x Volume quota setup
        x Trade promotion setup for short- and long-term promotion
        x Account management analytics
        x Product listings
        x Activity management
        x Status management
        x Financial accruals management
        x Payments management
        x Settlement and deductions
        x Trade promotion planning
        x Pricing record transfer
        x Trade promotion execution
        x Trade promotion management analytics
        x Sales force management""")
    INDICATOR = """Indicator 1520-1530"""
    MANAGEMENT_X_COMPLIANCE_PRODUCT_MANAGEMENT_EHS = dedent("""\
        . Key capabilities
        x Product compliance workbench that supports product analysis of RoHS and REACH substances and
        substances of very high concern (SVHC)
        x Support of REACH processes, including substance and material management, end-point
        management, and registration management
        x Product compliance reporting
        x Management of product compliance documents
        x Support for supply chain collaboration, including task and campaign management
        Note: SAP EHS Management, product and REACH compliance, includes the rights to use the following, and
        only the following, EHS management functionality for use in conjunction with SAP EHS Management,
        product and REACH compliance: substance database, specification management, report definition for
        creation of substance and material declarations, and substance volume tracking. No other use or application
        of the functionality of SAP EHS Management or SAP EHS Management, product safety, is permitted.""")
    USER_AUDIT_KEY_CAPABILITIES_INTELLIGENT_ACTION = dedent("""\
        Key capabilities
        • Intelligent action panes to guide users through the application, driving user productivity,
        efficiency, and effectiveness
        • The ability to include discussion threads and unstructured data to provide more context to
        reports and other documents
        • Use of familiar desktop tools, such as Microsoft Office, to accelerate user adoption
        • Automated consolidation functions that facilitate compliance with all statutory, regulatory, and
        financial reporting requirements and organizations – including those from the generally
        accepted accounting principles (GAAP) and International Financial Reporting Standards (IFRS)
        • A fully documented audit trail to reduce external audit cost""")
    X_CONTRACT_MANAGEMENT_KEY_CAPABILITIES_LEGAL = """Key capabilities x Legal contract creation x Contract repository x Contract compliance management x Contract process and project management x User-defined objects/forms x Contract performance management x Third-party/supplier data management (including supplier scorecarding) x User workbench, dashboards, and reporting"""
    X_CONTROL_RISK_COMPLIANCE_REDUCE_COST = dedent("""\
        Enforce accountability through transparency in the internal control environment
        x Align enterprise strategy and risk with multiple compliance initiatives
        x Reduce cost and the risk of noncompliance through rapidly deployable configurable controls
        x Help ensure control effectiveness across heterogeneous application landscapes though continuous
        monitoring
        x Reduce cost of compliance by enabling continuous control monitoring through automation""")
    PRODUCT_ANYMORE_PART_ERP = """No self-declaration product anymore as this product is part of ERP"""
    X_TASKS_CLOSE_TASK_LIST_SCHEDULING = dedent("""\
        Template as global game plan for local close across multiple organizational units
        x Task list as documentation for the tasks performed in the individual close
        x Task list as single point of control for manual and automatic tasks (including scheduling)
        x Status and key figure reporting for closing tasks
        x Cross-system and cross-client scheduling via the SAP Central Process Scheduling application by
        Redwood""")
    X_ERP_SYSTEMS_PRODUCT_INDICATOR_USE = dedent("""\
        Indicator of use ID 1360
        Master data and image asset imports
        x Integration with third-party ERP systems
        x Preparation of promotion management for retail templates and product or product group attributes
        x Campaign/event planning
        x Promotion offer modeling, simulation, and forecasting
        x Financial analysis
        x Export to SAP ERP and desktop publishing systems""")
    X_PARTNER_MANAGEMENT_CUSTOMER_PRICING_RATING = dedent("""\
        Pricing, rating, and charging
        x Convergent invoicing and payment statements
        x Revenue and expense management and partner settlement
        x Customer and partner credit and collections management
        x Customer and partner financial care""")
    X_CHARGING_BILLING_INVOICING_PRICING_RATING = dedent("""\
        Real-time pricing, rating, and charging to convergent billing, invoicing, and collections
        x Ability to handle high volumes of transactions and data
        x Optimization of billing and invoicing process
        x Real-time charging
        x Management of receivables and payables""")
    X_DATA_AGGREGATION_CLASSIFICATION_NORMALIZATION_VALIDATION = dedent("""\
        Data aggregation, classification, normalization, validation, and enrichment
        x Identification of savings opportunities
        x Immediate action on sourcing
        x Proactive risk identification
        x Collaborative performance management""")
    RISK_X_EXTERNAL_IDENTIFIES_MANAGES_INTERNAL = dedent("""\
        Identifies and manages internal and external business risks, including financial, technology,
        operations, legal, and compliance
        x Automates risk identification and analysis through guided activities and workflow
        x Automatically and continuously monitors key risk indicators and sends alerts if significant changes in
        risk profiles occur
        x Aggregates and quantifies risk exposure on a global basis for increased transparency
        x Integrates information from external benchmarking and risk data providers via enterprise services""")
    X_USER_REPORTS_DOCUMENTS_FINANCIAL_AUDIT = dedent("""\
        Business process flows to help get work completed consistently across the enterprise, thereby
        improving budget cycle times and accuracy
        x Intelligent action panes to guide users through the application, driving user productivity, efficiency,
        and effectiveness
        x The ability to include discussion threads and unstructured data to provide more context to reports
        and other documents
        x Use of familiar desktop tools, such as Microsoft Office, to accelerate user adoption
        x Automated consolidation functions that facilitate compliance with all statutory, regulatory, and
        financial reporting requirements and organizations – including those from the generally accepted
        accounting principles (GAAP) and International Financial Reporting Standards (IFRS)
        x Preconfigured starter kit content to speed and smooth the implementation of IFRS-compliant
        environments – incorporates prebuilt input documents, rules, control reports, and financial
        statements
        x A fully documented audit trail to reduce external audit costs""")
    X_USER_AUDIT_NTELLIGENT_ACTION_PANES = dedent("""\
        ntelligent action panes to guide users through the application, driving user productivity, efficiency,
        and effectiveness
        x The ability to include discussion threads and unstructured data to provide more context to reports
        and other documents
        x Use of familiar desktop tools, such as Microsoft Office, to accelerate user adoption
        x Automated consolidation functions that facilitate compliance with all statutory, regulatory, and
        financial reporting requirements and organizations – including those from the generally accepted
        accounting principles (GAAP) and International Financial Reporting Standards (IFRS)
        x A fully documented audit trail to reduce external audit costs""")
    INTEGRATION_OPEN_SAP_MERCHANDISING_BUY_PURCHASING = dedent("""\
        Open to Buy integration and purchasing integration, no other point solution can discuss integration
        with a merchandising system as well as SAP
        • Data transfer from customer’s Planning vendor of choice to SAP Merchandising for Retail via the
        connector and Open Hub
        • Merchandising organization can manage planned budgets to actual spend.""")
    SAP_ADVANCED_SUPPLIER_SUPPLIER_QUALIFICATION_REQUEST = dedent("""\
        Supplier self-registration
         Advanced supplier qualification
         Advanced request for proposal
         End-user bid solicitation
         Sophisticated auctions
         Bid optimization
         Procurement contracts through SAP Contract Lifecycle Management
         Project management
         User-defined objects and forms
         User workbench, dashboards, and reporting
         Standard integration with SAP SRM and SAP ER""")
    PROCUREMENT_GOODS_SERVICES_SPEND_SPEND_VOLUME = dedent("""\
        Spend Volume is defined as the total amount of a company’s annual expenditure for the procurement of all
        direct and indirect goods and services. It includes cost of goods sold (COGS), maintenance, repair and
        operations (MRO), procurement card (P-Card), travel & expense (T&E), and services spend. It excludes HR
        spend (salaries etc.), as well as inter-company transfers""")
    PROCUREMENT_GOODS_SERVICES_SPEND_N_DETERMINATE = dedent("""\
        n (e.g. how to determinate the relevant metric)
        Spend Volume is defined as the total amount of a company’s annual expenditure for the procurement of all
        direct and indirect goods and services. It includes cost of goods sold (COGS), maintenance, repair and
        operations (MRO), procurement card (P-Card), travel & expense (T&E), and services spend. It excludes HR
        spend (salaries etc.), as well as inter-company transfers.""")
    SUPPLIER_REGISTRATION_QUALIFICATION_CLASSIFICATION_EVALUATION_DISTRIBUTION = dedent("""\
        Supplier registration
         Supplier on-boarding
         Supplier qualification
         Supplier classification
         Supplier evaluation
         Supplier distribution
         Supplier development and activity management through integration with the SAP StreamWork®
        application""")
    SPEND_SOURCING_MANAGEMENT_INTEGRATING_DATA_IMPROVE = dedent("""\
        Integrating spend data to improve the timeliness and accuracy of your information
         Reducing risk by uncovering single-supplier dependencies and monitoring contract compliance
         Improving efficiency and security with a closed-loop process for sourcing and spend management
         Increasing spend under management by establishing performance targets
         Optimizing strategy by performing sourcing and spend what-if simulations""")
    REINSURANCE_ADMINISTRATION_ASSUMED_LIFE_NONLIFE_ACCOUNTING = dedent("""\
        Administration of assumed proportional and nonproportional treaty business (life and nonlife)
         Accounting of assumed reinsurance treaties (life and nonlife)
         Administration of losses under reinsurance coverage
         Accounting of losses under reinsurance coverage
         Support for fast-close requirements and multi-GAAP accounting
         Ad hoc reporting
         Prognosis and estimation
         Calculation and accounting of retrocessions
         Interface to current account componen""")
    REINSURED_ADMINISTRATION_CEDED_LIFE_NONLIFE_ACCOUNTING = dedent("""\
        Administration of ceded proportional and nonproportional treaty business (life and nonlife)
         Accounting of ceded reinsured treaties (life and nonlife)
         Administration of reinsured losses
         Accounting of reinsured losses
         Support for fast-close requirements and multi-GAAP accounting
         Ad hoc reporting
         Prognosis and estimation
         Interface to current account componen""")
    FACULTATIVE_BUSINESS_ASSUMED_SINGLE_LOSSES_NONLIFE = dedent("""\
        Administration of assumed facultative and single risk–based business and losses (nonlife)
         Accounting of assumed facultative and single risk–based business and losses (nonlife)
         Automatic recognition of accumulation situations
         Automatic assignment of policies and certificates to reinsurance programs
         Separate or joint cession calculation for multiline business
         Determination of the facultative retrocession requirement
         Full accounting functionality on a single-risk basis for the reinsurance and retrocession sides
         Support for fast-close requirements and multi-GAAP (Generally Accepted Accounting Principles)
        accounting
         Ad hoc reporting
         Prognosis and estimatio""")
    FACULTATIVE_BUSINESS_REINSURANCE_ADMINISTRATION_CEDED_LOSSES = dedent("""\
        Administration of ceded facultative business and losses (nonlife), including original policy and all
        shares on different levels
         Full accounting functionality on a single-risk basis for the ceding side
         Separate or joint cession calculation for multiline business
         Automatic assignment of policies and certificates to reinsurance programs
         Determination of the facultative reinsurance requirement
         Ad hoc reporting
         Prognosis and estimatio""")
    CHECK_CIF_DETERMINE_RELEVANT_METRIC = """Check the  CIF on how to determine the relevant metric"""
    POLICIES_MANAGEMENT_COMPONENT_KEY_CAPABILITIES_POLICY = dedent("""\
        Key Capabilities
         Policy issuance
         Change, reversal, and resetting of policies
         Administration of change options
         Journal and history management
         Automatic update of policies following a customizable time model
         Accounting component
         Taxation component
         Correspondence management
         Product engine
         Integration with other SAP for Insurance solutions
         Open interfaces to non-SAP solution""")
    BUSINESS_KEY_CAPABILITIES_SAMPLE_CONTENT_LIFE = dedent("""\
        Key Capabilities
         Sample content for life and pensions line of business
         Life- and pension-specific business transactions
         Fund management
         Shift and switch of funds
         Actual and target investment
         Management of premium deposits""")
    BUSINESS_SAMPLE_CONTENT_PROPERTY_CASUALTY_LINE = dedent("""\
        Sample content for property and casualty line of business
         P&C-specific business transactions
         Object management
         Management of temporary coverage notes
         Administration of suspension and premium waiver""")
    EXECUTION_BULK_TRANSPORTATION_SCHEDULING_LAYTIME_DEMURRAGE = dedent("""\
        Bulk transportation scheduling
         Laytime and demurrage calculation
         Stock projection
         Freight liner offer handling
         Nomination management
         Bulk transportation execution
         Berth and dock scheduling and operations
         Logistics execution
         Financial execution""")
    CONTENT_USER_MANAGEMENT_DOCUMENTS_ACCESS_EFFICIENT = dedent("""\
        Efficient content management – Viewing documents and updating information with the support of
        automated workflows
         Secure version-controlled content – Maintaining version control, generating audit trails, and
        prohibiting unauthorized user access
         Content search and locate – Quickly finding content anywhere in SAP NetWeaver Portal
         Collaboration and connectivity – Sharing documents and communicating with colleagues
         Streamlined user interactions – Simplifying user access to content with single sign-on and
        personalization features
         Foundation for growth – Creating a content management architecture that grows with your busines""")
    CONTENT_SUPPORT_UNSTRUCTURED_MULTILANGUAGE_EFFICIENTLY_TRANSLATING = dedent("""\
        Multilanguage support – Efficiently translating content across geographies
         Intuitive interface and built-in tools – Simplifying content creation, editing, and publishing
         Support for unstructured content – Associating unstructured content with structured data in
        processes and workflows
         Granular content management – Packaging and delivering relevant content to users
         Multichannel support – Enabling quick, efficient distribution to PCs, tablets, and mobile devices, for
        example""")
    SOLUTION_ONE_ONE_KEY_CAPABILITIES_FULLY = dedent("""\
        Key Capabilities:
        • One fully integrated solution (SAP ERP add-on)
        • Industry-tailored tools and processes
        • Reliable and scalable solution
        • Risk profile – One solution, one single platform, and one technology (ABAP® programming language) lead
        to minimized risks
        • Reduction of cost and complexity""")
    DATA_MODEL_ANALYTICAL_BASED_HEALTHCARE_STANDARDS = dedent("""\
        Enterprise-wide, vendor-neutral, multi-venue analytical data model based on healthcare standards,
        including scripts to create data model in common relational database management systems
        (RDBMS).
         Vendor-neutral integration services to load and transform data into the analytical model based on
        common healthcare standards
         Data base independent data warehousing and business intelligence capabilities
         Support of the definition and derivation of complex quality and performance measures""")
    ANALYSIS_KEY_REPORTING_CAPABILITIES_CONSOLIDATION_INTERCOMPANY = dedent("""\
        . Key capabilities
         Consolidation – Intercompany eliminations, currency translation, allocations and management and legal
        consolidation
         Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver analysis
        (for example, industry, growth, and capacity)
         Key Capabilities
         Business process flows to help get work completed consistently across the enterprise, thereby improving
        close cycle times and accuracy
         Intelligent action panes to guide users through the application, driving user productivity, efficiency, and
        effectiveness
         The ability to include discussion threads and unstructured data to provide more context to reports and
        other documents""")
    USER_LOGON_X_2_FM_ALIAS = dedent("""\
        Additional information (e.g. how to determinate the relevant metric)
        1. Take a user who has rights to use web application isauseradm.
        2. The Business Partner linked to this user is needed.
        Start transaction SE37 and execute the FM CRM_ISA_LOGIN_BPARTNER_CHECKS with
        USERNAME = <logon user>
        Or (if logon with alias)
        USERALIAS = <logon alias>
         Copy the BPARTNER id from the result.
        - 2 - V1.0 (March 2017)
        Copyright/Trademark
        3. Get the number of B2B users as follows:
        Execute the FM CRM_ISA_GET_ALL_IUSERS with following values:
        CONTACT = <copied BPARTNER>
        WITH_ADDESS = X
        WITH_LOCKSTATE = X
        WITH_COMMANY = X
        USER_IDENTIFIER = USERID respective USERALIAS
        The number of users you get from field IUSER_NUMBER.""")
    SAP_SOFTWARE_ARCHITECTURE_COMPONENTS_RELEVANT_LICENSING = dedent("""\
        SOFTWARE ARCHITECTURE – WHICH COMPONENTS ARE RELEVANT FOR LICENSING?
        Find detailed information in the documentation:
        Software Architecture and Components relevant for SAP Core Metric: License Audit Information
        about SAP Hybris Commerce and Configure, Price and Quote (CPQ""")
    FIND_INFORMATION_DOCUMENTATION_CORE_SOFTWARE_ARCHITECTURE = dedent("""\
        SOFTWARE ARCHITECTURE – WHICH COMPONENTS ARE RELEVANT FOR LICENSING?
        Find detailed information in the documentation:
        https://support.sap.com/content/dam/support/en_us/library/ssp/my-support/systems-installations/system-measurement/information-about-sap-system-measurement/documentation/sw-architecture-components-sap-core-metric-sap-hybris.pdf
        5. DETERMINE NUMBER OF CORES
        Find technical information on how to determine the number of cores in the documentation:
        SAP Core Metric: Determine Number of Core""")
    SEE_SAP_CORE_METRIC_DETERMIN_NUMBER = """See SAP Core Metric - Determin Number of Cores"""
    RELEVANT_COMMERCE_WITHIN_BRAZIL = """Only relevant for commerce within Brazil"""
    SAP_IDENTITY_MANAGEMENT_SP06_PATCH_HIGHER = dedent("""\
        It is a prerequisite to use:
        • SAP Identity Management Core 8.0 SP06 Patch 13 or higher
        • SAP Identity Management User Interface 8.0 SP06 Patch 10 or higher
        1. Log in to IdM Web UI (http://<host>:<port>/idm).
        2. Click on ‘Manage’ tab.
        3. Select a Person which should see required license measurements and assign to him MX_PRIV:WD:TAB_LICENSE privilege.
        4. Log in to IdM Admin UI (http://<host>:<port>/idm/admin) with the user to which MX_PRIV:WD:TAB_LICENSE privilege is assigned.
        5. Click on ‘License Usage’ tab.""")
    SEE_ENGINE_SHEET_INFO_AUTHORISATION_TABLE = """See Engine Sheet for further info and  Authorisation Table"""
    SEE_ENGINE_SHEET_INFO = """See Engine Sheet for further info"""
    SAP_FIND_TECHNICAL_INFORMATION_DETERMINE_NUMBER = dedent("""\
        Find technical information on how to determine the number of users in the documentation:
        SAP Enable Now / SAP Workforce Performance Builder:
        http://support.sap.com/content/dam/support/en_us/library/ssp/my-support/systems-installations/system-measurement/information-about-sap-system-measurement/documentation/SAP-Enable-Now-Workforce-Performance-Builder-Technical-Information.pdf""")
    INDICATOR_ID_1535_5348 = """Indicator  ID 1535 & 5348"""
    INDICATOR_USE_ID_7100 = """Indicator of use ID 7100"""
    S4_LICENSE_FURTHERMORE_REQUIRED_CORE_STANDARD = dedent("""\
        License is not furthermore required in S4 Core
        (standard S4 license).
        Self-Declaration has been deactivated for this
        product.
        The assigned indicator with metric ID 3424 has
        been also deactivate for S4 components.""")
    SAP_MOBILE_ORDER_MANAGEMENT_PROLOGA_NAMED = dedent("""\
        SAP Mobile Order Management by PROLOGA
        A Named User license is not required if the access to the backend system is handled through the
        component SAP Mobile Order Management by PROLOGA. In all other cases Licensee has to purchase
        a SAP Named User.""")
    INDICATOR_USE_ID_3315 = """Indicator of Use ID 3315"""
    INIDCATOR_N017 = """Indicator for N017"""
    INIDCATOR_N049 = """Indicator for N049"""
    INIDCATOR_N052 = """Indicator for N052"""
    ExtendedWarehouseManagement = dedent("""\
        This measurement function module is only relevant for non- SAP S/4HANA systems.
        Please implement note 2295682 before the measurement takes place to get the new metric 1480-1482 which
        focuses on the last 12 months.
        There are different licensing models for this product. The licensing model in your contract determines how the
        measurements are evaluated. The measurements are used for the evaluation only if the measured metric is the
        same as the licensed metric. Otherwise we will regard the results merely as an indicator that the product is in
        use.""")
    SAPBANKINGBANKANALYZER = dedent("""\
        October 2020 Bank Analyzer has been renamed in S4 in Financial products subledger (ID 1747)
        use.""")
    SAPS4HANAERPforFinancialProductsSubledgerBankingOptionMeasurement = dedent("""\
        Replacement for On Prem Bank Analyzer (ID 1740-1745)""")
    SAPS4HANASupplyChainEWM = dedent("""\
        1471 Extended Warehouse Management Classic""")
    RISKManufPlanSched = dedent("""\
        Add as risk SAP S/4HANA Manufacturing for planning and scheduling (SKU 7019872)""")
