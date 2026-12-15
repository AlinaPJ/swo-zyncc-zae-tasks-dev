from enum import StrEnum, unique
from textwrap import dedent


@unique
class ProductDescription(StrEnum):
    ENGINES_RELEVANT_TERMS_COMPLIANCE = """These engines are not relevant in terms of compliance"""
    COMPANY_PAYROLL_PROCESSING = """Company Payroll Processing"""
    TIME_MANAGEMENT_EMPLOYEE_USE_SAP_TIME = """SAP Time Tracking Component supports the definition and management time elements for payroll, and shifts schedules through multiple interfaces: employee self-services, manager self-services, and mobile access. Employees can use self-services to enter time worked. Managers can process overtime and cost assignments. Decision-makers can use time management analytics to get targeted workforce information. Use the time-evaluation component to generate a variety of payroll-related time codes to determine employee pay"""
    PROCESSES_HR_SYSTEM_SINGLE_GLOBAL_EMPLOYEE = """SAP Core HCM Component supports the setup of an HR administration system across the globe with country-specific versions. The HR processes integrate with other business areas on a single, global platform, storing employee and employment information by date and time. Organizational structures and policies as building blocks for enterprise-wide processes. The solution helps build, maintain, and reorganize organizational structures and requirements of the workforce. Optimization of absence management for compliance requirements and payroll processes. Define and manage working calendars and vacation allowances for global and localized processes. Development and management of employee benefit plans and compensation. You can monitor benefits enrollment by checking eligibility. HR staff can maintain legal compliance on a single record system integrated with self-services. Employees and managers can use multiple interfaces to access the solution and change their own data. Managers have access to automated processes, data, and workflow requests. Reporting and analytics provide views and insights into core HR processes. Management of talent processes for goals setting, performance review, succession planning, and career development, as well as underlying skills and competencies"""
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
    TAX_PAYROLL_BSI_PAYROLL_TAX_PROCESSING = """BSI U.S. Payroll Tax Processing is a tax calculation engine for U.S. payroll taxes that ensures that customers’ payroll tax calculations are compliant with federal, state, local, and territory tax laws. The solution works with SAP® on-premise payroll software."""
    SAP_ORGANIZATIONS_TALENT_APPLICATION_OFFERS_RECRUITING = dedent("""\
        The SAP E-Recruiting application offers organizations recruiting management functions needed to locate
        appropriate talent, including intelligent electronic screening, filtering, sorting, and ranking. SAP E-Recruiting
        enables organizations to create multiple talent pools that can serve as effective sourcing channels and can
        help develop early relationships with a potential workforce inside and outside the organization.""")
    GERMAN_COMPANY_PENSION_SCHEME_MANAGEMENT = """German Company Pension Scheme Management"""
    PENSION_ADMINISTRATION_PENSION_ACTIVE_NUMBER_RECIPIENTS = dedent("""\
        If Pension Administration is active, the number of pension recipients, surviving dependents, and persons
        entitled to a pension equalization payment is calculated.
        Pension Administration is used in Germany only.""")
    BANKING = """Banking"""
    LOANS_MANAGE_CONTRACT_TRANSACTIONS_FINANCIAL_HANDLE = dedent("""\
        Handle a wide range of loans - from corporate, private, consumer, mortgage, and specialty loans, borrower's note loans and policy loans. SAP Loans Management for Banking, Suite Edition, with its extensive parameter definition options, is a functionally comprehensive module that can manage both loans given and loans taken processes.
        It enables you manage and monitor the end-to-end lifecycle of a loan contract including origination activities,
        contract completion, credit processing with payment transactions, and position management. Its complete integration with financial accounting ensures the accurate and real-time recording of transactions and positions in accordance with global financial reporting standards.""")
    BUSINESS_TRANSFORMATION_SCENARIOS_LANDSCAPE_TRANSFORMATION_SOFTWARE = dedent("""\
        SAP® Landscape Transformation software helps accelerate business and IT transformation by turning complex business requirements into
        highly standardized set of transformation solutions.
        This enables you to plan, analyse, sequence, and realize your own transformation projects to address common business scenarios. These scenarios include mergers and acquisitions, divestitures, internal reorganizations, harmonization of business processes, and the transition and migration of data to SAP S/4HANA®.""")
    SAP_ODATA_GATEWAY_SOLUTIONS_DATA_SERVICES = """Gateway is the vision for a harmonized integration layer by which all SAP solutions can be accessed via OData. That individual solutions provide design-time tools for exposing their data as OData services based on their native platforms. Built on the traditional ABAP technology, SAP NetWeaver Gateway is a technology solution that provides design-time and runtime features to expose SAP Business Suite data as OData services (i.e. RESTful APIs)."""
    NUMBER_SAP_HANA_PLANNING_INDICATOR_SPECIFIES = """The indicator specifies the number of completed storage jobs for SAP HANA Planning and number of distinct user which used SAP HANA Planning. Only users that are active in system, unlocked and with a current VALID_TO_DATE are counted in metric 0382."""
    MANUFACTURING_WELL_SOLUTION_SUPPORTS_PLANNING_SCHEDULING = """This is a solution that supports industry-specific manufacturing planning and scheduling and execution within and across different manufacturing locations. It may be used to plan against available capacity as well as provide simulation features that support investigation of various scenarios. It is integrated with exception management and enables tracking and monitoring of exceptions as well as reporting based on manufacturing performance."""
    FINANCIAL_CLOSING_COCKPIT_MONITORING_SAP_SPEED = dedent("""\
        Speed up even the most complex closing cycles, while meeting regulatory requirements and financial reporting standards. With the financial closing cockpit, you can increase user efficiency through centralized monitoring and control and enhanced automation.
        SAP Financial Closing cockpit is SAP’s solution for Entity Close Management, i.e. the planning, execution, monitoring, and analysis of the financial close for the entities (typically companies) of a group.""")
    BILLING_SYSTEMS_CONVERGENT_INVOICING_CREATES_INVOICES = dedent("""\
        The SAP® Convergent Invoicing package creates invoices from one or multiple billing or rating systems. It receives single-invoice data from the connected billing systems or rated transactions from the connected rating systems and creates single, converged invoices and partner payment statements. It is integrated with other SAP Billing and Revenue Innovation Management solutions. Tax calculation for certain countries requires integration to third-party tax software.
        Measurement of billing documents posted in the last 12 calendar months in FI-CA Convergent Invoicing in euros.""")
    BUSINESS_HELPS_PAYMENTS_CENTRAL_COLLECTIONS_DISBURSEMENTS = """The SAP® Collections and Disbursements for Insurance application, powered by the SAP HANA® platform, helps an insurance company manage incoming and outgoing payments. All business processes related to these payments across all lines of business, both indirect and broker collections, are mapped in a central subledger accounting system. This helps to create a central view of all policy holders, brokers, and other business partners."""
    SAP_HANA_FULL_TRANSACTIONAL_RELATIONAL_DATABASE = """SAP HANA is a full transactional, ACID-compliant relational in-memory database with standard SQL support, designed to run transactions and analytics on a single copy of data, with maximum performance."""
    QUALITY_ISSUE_SET_INTEGRATED_MANAGEMENT_SYSTEM = """Set up an integrated quality management system (QMS) – and take swift action to prevent or correct issues. SAP Quality Issue Management provides rich functionality for issue identification and monitoring, root-cause analysis, issue prevention and resolution, and more. Enhance quality assurance, reduce the cost of quality, and drive continuous manufacturing improvements."""
    BRAZIL_COUNTRY_SOFTWARE_BRAZILIAN_TAX_COMPLY = dedent("""\
        Comply with Brazil’s Nota Fiscal eletrônica (NF-e) e-invoicing regulation – and move quickly in the country’s fast-changing business environment. Our software supports automated online invoice processing and verification – as well as direct submission to the Brazilian tax authority.
        Because our Brazilian e-invoicing software helps you navigate one of the world’s most complex tax environments.
        The solution facilitates more accurate transactions, collaboration with supply chain partners, and compliance with Sistema Publicde Escrituraca Digital (SPED Brazil) – the country’s mandatory public bookkeeping system.""")
    SSO_USERS_ACCESS_EXPERIENCE_SAP_SOLUTION = dedent("""\
        Enhance the user experience, strengthen cybersecurity, and streamline administration – with SAP Single Sign-On. This SSO solution gives users secure access to SAP and non-SAP software with a single password, so you can improve both efficiency and IT security. Assign identity credentials for SSO authentication, enhance access control, and reduce helpdesk costs.
        Gives users secure access to applications and business information across all systems with just one password. This SSO solution gives users a better experience and increases security. In addition, it supports strong authentication, digital signatures and state-of-the-art encryption.""")
    COMMERCIAL_BANKING_BANKS_ACCOUNT_PRODUCTS_NEW = """The suite edition of the SAP® Transactional Banking package for commercial banking enables banks to offer their commercial banking customers current account, deposits account, and lending products as well as processing collaterals. The software helps banks reduce time to market through parameterization of changed or new offerings, increase revenue through new and innovative customer-centric products, and improve the cost-income right through standardization of processes and increased efficiency."""
    RECORDS_DELETION_NUMBER_SPARE_PARTS_ELIGIBLE = """Number of spare parts records eligible for processing with SAP SPEC 2000. All material master records with a manufacturer part number maintained on the ‘Basic Data 1’ view and not marked for deletion (no deletion flag set) are counted"""
    JIT_SAP_AUTOMOTIVE_ENGINE_MEASUREMENT_PROCESS = dedent("""\
        SAP FOR AUTOMOTIVE ENGINE MEASUREMENT
        JUST-IN-TIME PROCESS FOR SUPPLIERS (SEQ. JIT, DON, SUMMARIZED JIT CALLS)""")
    VEHICLE_SALES_SUPPORTS_MANAGEMENT_AUTOMOTIVE_DEALER = dedent("""\
        The SAP® Vehicle Management for Automotive package connects processes across business and functional boundaries – from sales and distribution to dealer vehicle ordering – to enable efficient operations and help ensure transparency. It supports an end-to-end, collaborative order-to-delivery process for new and used vehicle sales and provides a single, centralized way to procure, manage, sell, and track vehicles. It also supports the archiving of vehicle data.
        The SAP® Dealer Business Management for Automotive package and its industry-specific business process platform is integrated with the SAP ERP application, encompassing multiple functions of a dealer’s operation, including customer management; vehicle sales assistant to support the complete sales cycle, from lead to cash; vehicle administration to streamline vehicle logistics; vehicles service, from appointment booking through execution, including warranty claim management and parts management. SAP Dealer Business Management for Automotive supports the growing needs and volumes of any size automotive dealership – from a single, independent location to a large multi-brand, multilocation dealer group. It supports processes that make it easier for customers to buy vehicles and acquire needed services, parts, or accessories""")
    SAP_ARCHIVING_OPENTEXT_INFORMATION_SOLUTION_INCLUDES = dedent("""\
        SAP Archiving & Document Access by OpenText is an information management solution that integrates deeply with SAP. The solution includes an archive, which can store both unstructured content and SAP data and associate that information with SAP objects in a production environment. This association, combined with numerous viewers, allows SAP users to search, retrieve, view and comment on all relevant content from within SAP business processes.
        SAP Archiving by OpenText includes the usage of OpenText Archives for archiving scenarios like Archive Link, Print Lists or Data Archiving.""")
    SAP_INFORMATION_SOLUTION_CONTENT_ARCHIVING_DOCUMENT = """SAP Archiving & Document Access by OpenText is an information management solution that integrates deeply with SAP. The solution includes an archive, which can store both unstructured content and SAP data and then associate that information with SAP objects in a production environment. This association, combined with numerous viewers, allows SAP users to search, retrieve, view and comment on all relevant content from within the SAP business process."""
    SAP_INVOICE_MANAGEMENT_OPENTEXT_HELPS_MANAGE = """SAP Invoice Management by OpenText helps you manage invoice processing, meet critical payment and compliance deadlines, and avoid risks related to inaccurate business information"""
    EFM_DOCUMENTS_PROVIDES_ACCESS_SAP_EMPLOYEES = dedent("""\
        OpenText Employee File Management (EFM) provides employees in the Human Resources (HR) department access to all HR-related documents in an electronic personnel file. Thus, working with paper documents is reduced to a minimum.
        EFM offers data protection that guarantees only authorized employees can access the documents. Combined with OpenText Archive and Storage Services, EFM provides secure long-term storage.
        EFM provides a clear folder structure of content such as original documents, master data, employee-related emails and Microsoft Office documents in SAP. Double-click on a document opens it in the appropriate viewer. The search function makes retrieving information on employees easier.
        EFM provides a direct link to the SAP ERP Human Capital Management (HCM) objects. So, you can access the corresponding SAP transaction to view, change, or create data records. Creation of documents is supported by integration of an upload function in Employee-Self-Service (ESS) and Manager-Self-Service (MSS); a central Document Inbox manages typical document workflows.
        For quick and easy access to documents in a web-based environment, EFM offers the EFM Web UI, including a feature that allows you to browse through thumbnails of the documents. The EFM Web UI is based on the SAP Web Dynpro technology.
        For mobile access to documents, EFM provides a document viewer with extensive filtering capabilities. Currently, Android-based devices and the iPad are supported.""")
    INVOICE_INVOICES_PROCESSING_VENDOR_QUICKLY_EFFICIENTLY = """Transition from manual invoice processing to streamline invoice management. By processing vendor invoices quickly, accurately, and efficiently, you can enhance worker productivity, cash flow, and vendor relations. OpenText™ Vendor Invoice Management for SAP Solutions (VIM) optimizes and simplifies the process of receiving, managing, routing and monitoring invoices and related documentation. Stakeholders involved in any invoice problem quickly and efficiently access invoice information, such as relevant Po number, status of the invoice payment, and more. VIM routes invoices automatically to the right person for resolution, approval, and payment. Managers review and approve invoices using the modern SAP Fiori user experience. Running digital results in short approval cycles and helps vendors get paid sooner."""
    BUSINESS_PARTNERS_NUMBER_CUSTOMER_ACCOUNT_BUSINESS = dedent("""\
        Business Partners
        Number of customer account, business partners used by web user logging on to Biller Direct.""")
    ENGINES_RELEVANT_TERMS_COMPLIANCE_OBSOLETE = """These engines are not relevant in terms of compliance, as they are obsolete"""
    CREDIT_NUMBER_ACTIVE_ACCOUNTS_BUSINESS_PARTNER = """Number of active Credit Accounts or business partner in the SAP Credit Management."""
    CUSTOMER_CREDIT_HELPS_MANAGES_LINES_RISK = """Credit Management application helps assess a customer’s ability to pay and manages that company’s credit lines throughout the customer lifecycle. The software automates credit policy implementation and manages default risk by evaluating data from multiple sources – including external credit reporting agencies – and segments customers by their creditworthiness and payment history. It also helps mitigate risk by more effectively managing customer credit lines, which are key factors in customer relationship management."""
    DISPUTE_NUMBER_ACTIVE_CUSTOMERS_CASES_SAP = """Number of active customers who have Dispute Cases in SAP Dispute Management."""
    NUMBER_ACTIVE_BUSINESS_PARTNERS_SAP_COLLECTIONS = """Number of active business partners in SAP Collections Management"""
    APPLICATION_SAP_ALLOCATION_SOLUTION_MANAGEMENT_RETAIL = dedent("""\
        The SAP® Allocation Management for Retail application is a consuming application on the SAP Customer Activity Repository application. It manages the process of assigning individual product quantities to specific stores, based on analytical approaches that recognizes the performance of those items and their history or their potential at different stores right before physical distribution.
        The application supports the allocation by offering two important predefined business scenarios: • Target-driven initial allocation • Automatic in-season fill-in
        The solution includes planning, manual and automatic triggering of allocation as well as seamless sales analysis to optimize in-seasons fill-ins through final push.
        The solution uses historical, actual and forecast based data. It is connected to pre-season assortment planning and SAP Fashion Management / SAP Retail.
        The solution is active since November 2016.""")
    USAGE_SAP_MATERIAL_FLOW_SYSTEM_CONTROL = """The usage of SAP Material Flow System Control based on the number of warehouses with active usage is measured."""
    SAP_BANK_COMMUNICATION_MANAGEMENT_PAYMENT_SYSTEMS = """SAP Bank Communication Management, option for multisystem payment consolidation software provides an inbound interface with which you send payment medium files with standardized data formats from external systems or other SAP systems to SAP Bank Communication Management for processing. This means you can process release rules, workflows, and additional checks centrally in one system."""
    SUPPLIER_INCLUDING_CENTRALIZED_PUBLIC_REGULATED_MANAGEMENT = dedent("""\
        The SAP® Extended Procurement package, public sector and regulated industries extension, enables
        relationship management capabilities, including basic spend reporting and analysis, centralized sourcing,
        centralized contract management, and supplier enablement and functionality, to support public organizations’
        and other regulated organizations’ additional data, process, and integration requirements. It manages both
        materials and services; pricing models, including cost reimbursement, time and labor, fixed price, incentives,
        fees, and combinations of these; option line items; and hierarchies of lines up to six levels deep with
        receiving and invoicing to the lowest level. The centralized sourcing features support supplier qualification
        and evaluation, including bidder prequalification questionnaires and publication of opportunity synopsis
        notices as well as requests for proposal, supplier bidding, and reverse auctions that enable exchange of
        product specifications as well as the ability to award to a selected supplier.""")
    SAP_EXTENDED_WAREHOUSE_MANAGEMENT_APPLICATION_OFFERS = dedent("""\
        The SAP Extended Warehouse Management application offers you robust, flexible support for managing material flows in many types of warehousing operations, increasing efficiency and service levels.""")
    INVENTORY_PROCESSES_WAREHOUSE_OPERATIONS_DISTRIBUTION_EXTENDED = dedent("""\
        The SAP® Extended Warehouse Management application can help enhance your inventory and storage management processes and support
        goods movement by all modes of transportation.
        Manage high-volume warehouse operations and integrate complex supply chain logistics with your warehouse and distribution processes – delivering the ultimate in visibility and control. Optimize inventory tracking, cross-docking, distribution operations, multichannel fulfilment, and more – all in real time.""")
    CORE_RETAIL_SAP_MERCHANDISING_RETAIL_COMPREHENSIVE = dedent("""\
        SAP Merchandising for Retail is at the core of a comprehensive suite of retail offerings designed to help retailers meet the demands of a digital
        economy. It supports retail core processes end tend, starting with master data down to point of sales (POS) connectivity.""")
    BW_BWA_REPORTING_2006_SAP_RELEASED = """In 2006 SAP released the BW Accelerator (BWA) as a side-by-side in-memory appliance to speed up query performance for BW reporting. Since then many customers have invested in this solution and constantly increased end user productivity by accelerating reporting on top of BW by using BWA."""
    DATA_THIRD_PARTY_OPEN_HUB_ALLOWS = dedent("""\
        Open Hub allows provisioning of SAP BW data tother scenarios like:
        • Third party application (e.g. Hyperion)
        • Secondary data warehouse/ data mart (e.g. Cognos)
        • Third party reporting tool (e.g. MicroStrategy)""")
    FORMS_SAP_INTERACTIVE_SOFTWARE_BUSINESS_PROCESSES = dedent("""\
        Generate customizable forms directly from SAP applications – accessible anytime, anywhere, from any device – with our interactive form’s software by Adobe.
        Realize the power of electronic forms everywhere in your business processes. Develop, deploy, and manage interactive forms-driven business processes and automate paper-based activities. Extend SAP software systems to employees, customers, and partners – even on mobile devices.""")
    SAP_GATEWAY_SYSTEM_USERS_NUMBER_ACTIVE = dedent("""\
        SAP Multichannel Foundation for Utilities
        Auditing needs to be executed in the SAP Gateway system. The total number of active online users is aggregated by the function module, /IWFND/METERING_AUDIT_FOR_UTIL using the metric ID 1843 / Active users multichannel. If a third-party user management system is used instead of SAP Netweaver Gateway to manage active online B2C users, make sure that the table /iwfnd/i_met_tgu is maintained before executing an auditing run. The entries in this table can be maintained easily using the report /IWFND/R_METERING_TECH_USERS. Please check whether the note 2217744 has been applied to your system before executing an auditing run. Please check whether the note 2335435 has been implemented due to the measurement function module determinates an incorrect number of “Gateway user”.""")
    BUSINESS_CONTENT_MANAGEMENT_INTEGRATED_INTEGRATION_SUPPORT = """SAP NetWeaver Folder Management is a Content Integration Framework offering records and case management capabilities. It is based on Service-Oriented Architecture and can be extended. It has the flexibility to be integrated and aligned with your business processes. It gives you a single, integrated view for content generated across the business landscape. It is for a content integration platform and can be modelled to support the content integration and management along the business context. Due to SOA, it is able to support rapid prototyping."""
    INCENTIVE_PROGRAMS_BUSINESS_ENHANCE_SALES_IMPROVE = dedent("""\
        Enhance sales, improve production, and build customer satisfaction. Support a full range of simple and complex incentive agreements and programs.
        A strategic tool to align your business activities with your business objectives
        Manage commissions and other incentive programs with maximum efficiency
        Leverage extensive tools for analysing incentive programs and reporting results
        Set targets and quotas while managing actual performance against your budget""")
    SAP_XI_HIGHER_RELEASES_LICENSED_BASED = """SAP XI 3.0/PI 7.00 or higher releases can be licensed based on the total volume of messages in gigabytes (GB) that is processed per month. The size of the payload is determined in the integration server. The information is then aggregated according to sender and receiver system."""
    RESOURCE_DEFINED_SCHEDULING_SAP_CAPACITIVE_ACTIVE = """Resource is defined as follows: „A resource contributing to usage volume is defined as a resource planned during a given calendar year using SAP Multi-resource Scheduling or SAP Multi-resource Scheduling with Optimizer. Resources in Multi-resource Scheduling are divided in active and capacitive resources. An active resource is defined as resource which is used at least one time during the measured time frame. A capacitive resource is defined as resource which is derived from the schedule knot capacity which is lead over to MRS for capacitive planning. A resource is an employee in SAP ERP, HR, business partner, teams or tools. With Multi-resource Scheduling 9.0 this also includes so called N. N. resources and technical objects."""
    SAP_NETWEAVER_ADAPTER_LICENSING_ADAPTERS_EXCHANGE = """Licensing of adapters for SAP NetWeaver Exchange Infrastructure (SAP NetWeaver XI) 3.00 / SAP NetWeaver Process Integration (SAP NetWeaver PI) 7.00 or higher release can be licensed based on the request volume in gigabytes (GB) per month processed by the particular adapter. The size of the payload is determined in the integration server. Afterwards, the sender and receiver systems are aggregated and divided into the individual adapter types."""
    SAP_RIGHT_TIME_ACCESS_INFORMATION_PLACE = dedent("""\
        Access the right information in the right place at the right time by moving data in real time between different systems within the same network, wide-area networks, and in the cloud. SAP Landscape Transformation Replication Server integrates with software such as SAP HANA, SAP Data Hub, SAP S/4HANA for central finance foundation, and SAP BW/4HANA.""")
    PLANNING_PLANNING_USE_DEMAND_FORECASTING_SUPPLY = dedent("""\
        The supply network planning (SNP) functionality of the SAP® Advanced Planning & Optimization component integrates purchasing, manufacturing, distribution, and transportation so that comprehensive tactical planning and sourcing decisions can be simulated and implemented on the basis of a single, global consistent model. It uses advanced optimization techniques, based on constraints and penalties, to plan product flow along the supply chain. The result is optimal purchasing, production, and distribution decisions; reduced order fulfillment times and inventory levels; and improved customer service.

        You use this business scenario to forecast demand for your telecommunications company's products in accordance with various causal factors that influence requirements.
        You can use user-specific planning layouts and interactive planning books to include different departments as well as other companies in forecasting. The statistical forecasting procedures and enhanced macro technology available with Demand Planning in SAP APO give you access to the following functions:
        ·        Create forecasts based on demand histories and a wide range of different causal factors
        ·        Perform standard and customer-specific tests on forecasting models and results
        ·        Consolidate demand plans from various departments using a consensus-based approach
        You can use promotions and forecast corrections to adjust according to market intelligence and specifications from corporate governance. Integration with SAP APO Supply Network Planning supports an efficient Sales and Operations Planning (S&OP) process.""")
    SAP_RETENTION_SYSTEM_ILM_MANAGEMENT_LICENSE = dedent("""\
        SAP Information Lifecycle Management (SAP ILM) supports the following scenarios.
        • Retention management (management of retention periods in the live system)

        • Data Controller Rule Framework (automated definition and maintenance of retention rules)

        • System decommissioning (permanent shutdown of legacy systems and transfer of data that is subject to retention requirements to the ILM Retention Warehouse)

        Any license fee payable to SAP is usage-based. A measurement is carried out for retention management in each SAP system in which SAP ILM is used, and for system decommissioning for each legacy system that is to be shut down. The measurements take into account historic license / contract conditions and will be flexible to permit future license amendments.""")
    SAP_PLANNING_APPLICATION_BUSINESS_PLATFORM_BETTER = dedent("""\
        The SAP Business Planning and Consolidation application, version for the SAP NetWeaver® technology platform, streamlines planning, budgeting, forecasting, and consolidation processes, improving accuracy while reducing closing and budget cycle times. It supports better decision making by enabling capabilities for
        what-if analysis and scenario planning and enables a faster close while driving compliance with regulatory and financial standards. The application is built directly on the SAP Business Warehouse application to leverage existing skill sets and investments. It includes rights to use the planning applications kit to build
        centralized planning applications. It can leverage the SAP HANA® platform to plan better and act faster. (SAP HANA sold separately).""")
    SAP_CRM_SERVICE_SERVICE_TRANSACTIONS_PROCESS = dedent("""\
        SAP CRM Service for LSP. The service business is being documented in the SAP CRM system with so called service transactions or inquiries. Each of them is representing a single process step or a complete process depending on the customer’s configuration.
        The idea is to measure the usage of the SAP CRM Service, which is easiest modelled by counting the number of service transactions per year.""")
    OFTEN_MEASUREMENT_SAP_CRM_BASED_PRODUCTS = """Most often the measurement of SAP CRM based products is done by counting underlying technical objects that have been created in the last complete calendar year."""
    NUMBER_SAP_APPLICATION_INTERFACE_FRAMEWORK_MEASUREMENT = """With the SAP Application Interface Framework Measurement the number of AIF-Interface definitions and the number of processed AIF-Interfaces in specific AIF-Namespaces per client is measured."""
    DATA_CORE_OVERALL_POINTS_MANAGEMENT_ELEMENT = dedent("""\
        The data management element is the core component of the overall SAP® hybris® Marketing solution. It
        contains the 360 contact profile of individual customers, an overview of all contacts, visualization of interests
        and sentiment, and interaction traffic across all customer touch points, among others. It also provides core
        services for the overall platform, like the export functionality, integration points to other SAP hybris solutions,
        and data mining and predictive analytics.""")
    LOANS_RISK_MANAGEMENT_TREASURY_CUSTOMERS_MANAGEMENT = dedent("""\
        The treasury and risk option combines key components for customers interested in treasury and risk management functionalities.
        • SAP® Treasury and Risk Management application This allows customer to run an integrated treasury management system out of the SAP ERP application. It allows customer to deal with various financial instruments, to optimize the debt and investment management and to monitor and mitigate financial risks.
        • Hedge management for interest rates This offers a streamlined, integrated process for hedging interest rate risk.
        • SAP Loans Management application This enables customers to manage both simply structured loans, such as consumer loans, and complex loans, such as mortgage loans. This solution is fully integrated in SAP Treasury and Risk Management, allowing customers to measure the effects of loan activities on their liquidity or interest rate risk directly. The usage is limited to the use of up to 1,000 corporate loans.""")
    SAP_CRM_SALES_SERVICE_APPLICATIONS_ACTIVE = """For the SAP CRM Sales and SAP CRM Service applications, the active users are counted that have conducted activities on business objects within a defined time period."""
    PCA_LICENSE_MEASUREMENT_POST_COPY_AUTOMATION = """License measurement of Post Copy Automation (PCA). PCA is a part of SAP Landscape Virtualization Management."""
    SOLUTION_SAP_ADVANCED_TRACK_TRACE_PHARMACEUTICALS = dedent("""\
        SAP Advanced Track and Trace for Pharmaceuticals application provides a corporate repository and
        management solution for trade-item serialization, with regulatory reporting interfaces and country content,
        enabling compliance to international directives to fight falsified medicines.
        The solution integrates with ERP systems, packaging lines, and warehouse operations and supports serial
        number exchange and notifications between supply chain partners.""")
    COMPANIES_COMMITMENTS_SOLUTION_SAP_ADVANCED_ATP = dedent("""\
        With SAP S/4HANA® for advanced ATP, companies can respond quickly and accurately to orders and
        provide commitments in real time, simultaneously maintaining visibility to assure fulfilment. The solution
        helps companies streamline order-fulfilment processes, providing feasible commitments, while managing
        priorities and protecting their own profitability goals. Using this solution, companies can also plan and
        manage allocations in shortage situations to protect key customers and products and avoid penalties.""")
    HELPS_BUFFERS_REPLENISHMENT_DD_CUSTOMERS_PLAN = """Demand-driven replenishment (DD) helps customers to plan and manage supply chains efficiently based on customer demand, rather than through traditional MRP procedures. It helps create the basis for a reliable material flow by defining buffers at strategically important points and by adjusting these buffers regularly"""
    SAP_DATA_PRODUCT_WAREHOUSE_HANA_SOLUTION = """SAP® BW/4HANA is SAP’s next-generation data warehouse solution. It is a new product built entirely on one of the most advanced in-memory platforms today – SAP HANA. It provides a simple set of objects that is well suited for modelling an agile and flexible layered architecture of a modern data warehouse. SAP BW/4HANA manages all sorts of data, whether from SAP applications or other systems, structured or unstructured, and allows accessing of all models through an open SQL interface. BW/4HANA (product key is LPR577) is the BW product which runs exclusively on the HANA DB."""
    SAP_DIGITAL_DOCUMENTS_CORE_ACCESS_USE = dedent("""\
        The technology landscape and how customers consume and use SAP software has undergone dramatic changes. Not only are our customers’ employees using the Digital Core (i. e., SAP ERP, SAP S/4HANA and SAP S/4HANA Cloud), their business partners, consumers, third-party applications, IoT devices, automated systems, and RPA/bots are also using the Digital Core. Indirect/ Digital Access is when people or things use the Digital Core without directly logging into the system. It occurs when humans, any device or system, indirectly use the Digital Core via non-SAP intermediary software, such as a non-SAP frontend, a custom-solution, or any other third-party application. It also occurs when non-human devices, bots, automated systems, etc. use the Digital Core in any way. It is hard to measure use accessing via Indirect/Digital Access, hence SAP has modernized its pricing model to be more transparent and predictable.
        SAP has identified nine document types that represent system generated records of commonly valued business outcomes from the Digital Core. Use of the Digital Core through Indirect/Digital Access will be licensed based on these nine document types; there is no additional charge for other document types.
        Counting Documents:
        –– One time create cost. SAP counts and charges for the creation of documents triggered via Indirect/Digital Access.
        –– Read, update, delete included. All read, updates, and deletion of documents via Indirect/Digital Access do not incur an additional charge.
        –– Initial document creation only. SAP counts only the initial documents created. For example: a sales document created by Indirect/Digital Access is automatically processed in the Digital Core resulting in the creation of invoice, material or financial documents. SAP would charge only for the sales documents initially created and not for the subsequent documents.
        –– Multiplier. Not all documents are weighted equally. Most documents are weighted at 100% (multiplier =1),
        documents of lower value and more frequently used are weighted at 20% (multiplier = 0.2).""")
    DOCUMENTS_PURCHASE_SAP_PURCHASE_ORDER_PROCESSING = dedent("""\
        SAP Purchase Order Processing can be used to manage externally created procurement documents for goods or services that are loaded into an SAP® software system. Such documents include purchase requisitions, purchase orders, purchasing contracts, confirmations, advanced shipping notifications, and invoices.""")
    INFORMATION = """No information"""
    SALES_SERVICE_DOCUMENTS_CREATED_ORDERS_SAP = """SAP Sales and Service Order Processing can be used to manage externally created business documents for sales of goods and services within SAP® software. These can be created or changed via, for example, electronic data interchange (EDI) or external non-SAP applications. Such documents include sales quotations, sales and service contracts, sales orders and returns, delivery documents, sales and service billing documents, service notifications, service orders and service confirmations."""
    PROCUREMENT_SALES_SERVICE_ORDERS_NUMBER_CREATED = """In Procurement, Sales & Service Orders the number of created documents types is counted. They are assigned to certain metrics according to the properties of the users who create them."""
    SALES_CERTAIN_NUMBER_CREATED_DOCUMENTS_DOCUMENT = dedent("""\
        In sales, the number of created sales documents with certain document types is counted.
        They are assigned certain metrics according to the properties of the users who create them.""")
    CREATED_SAP_SALES_ORDER_ENGINE_ERP = """The Sales Order Engine in SAP ERP and SAP S/HANA is used to measure the number of relevant sales and distribution documents created in a given period. How these items are created is of central importance, especially when they are created in the background without user interaction."""
    MANAGEMENT_LEGAL_SAP_ENTERPRISE_CONTRACT_MANAGEMENT = dedent("""\
        SAP Enterprise Contract Management is designed for the management of contracts and other legal
        documents such as NDAs, policies, guidelines, patents etc. It is a core component of S/4HANA and
        it integrates seamlessly into core business processes and allows to store all legal documents in one
        central online repository. The design and creation of SAP Enterprise Contract Management includes
        transformation and digitalization within Legal operations and therefore offers full traceability of obligations,
        approvals, signatures and responsibilities internally and externally. The application is designed to
        manage legal contracts and strives for anytime, anywhere, device agnostic, automated and paperless
        contract management operations. For operational contract management we refer to procurement and
        sales solutions.""")
    MANAGEMENT_PROPERTY_OFFICE_RETAIL_INDUSTRIAL_LEASE = """SAP Real Estate Management application, office, retail, and industrial property management, supports portfolio management, lease administration, and space management scenarios for both commercial and corporate real estate. The lease accounting regulations IFRS16 and US GAAP ASC842 are supported by this solution. Office property management includes workspace utilization for corporate headquarters and branches. Retail property management includes the management of shopping malls, stores, and gas stations and related storage space. Industrial property management refers to the management of real estate that is used as a production facility as well as technical infrastructure facilities for the installation of cell phone antennas, public garages, hotels, and so on. Supporting office, retail, and industrial property analytics."""
    PAYMENTS_CASH_APPLICATION_USED_STREAMLINING_INTERCOMPANY = """The SAP® In-House Cash application is used for streamlining intercompany payments and the set-up of a payment factory for outgoing payments on behalf and central incoming payments."""
    SAP_LEARNING_LEARNING_BRING_POWER_SOLUTION = dedent("""\
        Bring the power of your SAP learning solution to your partners and vendors through extended learning management. By sharing your knowledge, you can collectively achieve higher quality, greater productivity, and faster time to market.
        The usage of SAP Learning Solution/ SAP Enterprise Learning is measured in terms of the no. of learners. The objective of this document is to explain how this metric is calculated.""")
    BUSINESS_SAP_DATA_EXPLORER_TOOLS_PORTAL = dedent("""\
        The SAP NetWeaver Business Intelligence Suite, SAP Business Explorer (SAP Bex), provides flexible reporting and analysis tools for strategic analyses and decision-making support within a business. These tools include query, reporting and analysis functions. As an employee with access authorization, you can evaluate historical or current data at various levels of detail and from different perspectives; both on the Web, in the portal and in Microsoft Excel.
        You can also use the SAP Business Explorer tools to create planning applications, and for planning and data entry in BW Integrated Planning. More information: Planning Business Data with BW Integrated Planning.
        You can use Bex Information Broadcasting to distribute objects created with Business Explorer by e-mail, either as recalculated documents with historical data, or as links with live data. You can also publish this content to the portal (in Knowledge Management folders or collaboration rooms).
        This is an indicator only engine – sit shows a result in the measurement as soon as a criterion has been met, in this case 1 email that has been sent or the number of entries made in the portal. But the actual figure is not verifiable without technical access and the users cannot be consolidated across systems.""")
    TEST_DATA_MIGRATION_SERVER_SOFTWARE_HELP = """SAP® Test Data Migration Server software can help you create small, easy-to-maintain non-production environments with consistent, relevant extracts of business data, minimizing infrastructure and maintenance expenses while maximizing the effectiveness and accuracy of your development, test, and training activities."""
    MARKETING_SALES_SERVICE_BANKING_PACKAGE_BUNDLES = dedent("""\
        The SAP® Marketing, Sales, and Service for Banking package bundles cross-industry functionalities of the SAP Customer Relationship Management application with industry-specific functionality for financial services. It covers all three major areas of customer relationship management: marketing, sales, and service.
        These engines are not relevant in terms of compliance""")
    MASTER_RECORDS_PA_APPLICANTS = """Master records PA applicants"""
    INTERACTION_CENTRE_NUMBER_APPLICATION_MEASUREMENTS_SERVICE = dedent("""\
        The measurements include:
        •	Number of Service Requests created in the Interaction Centre application in a Shared Service Centre scenarios. As there is a different pricing for ERP Financials and Human Capital Management measurements, these metrics needs to split up in two different units.
        •	Number of Interaction Records created in the Interaction Centre application.
        •	Number of off Transaction Launches launched from in the Interaction Centre application.""")
    NUMBER_BW_OBJECTS_INFOCUBES_MULTIPROVIDERS_QUERIES = """Number of the BW objects (InfoCubes, MultiProviders, Queries) that are currently released for use in SAP BusinessObjects Explorer and for which the BWA index has been activated and filled."""
    DATA_CONSOLIDATE_GOVERN_MASTER_ENSURE_QUALITY = dedent("""\
        Consolidate and govern your master data and ensure data quality and consistency across your organization with the SAP Master Data Governance application.
        Gain a single, trusted view of your data and address digital, analytical, and operational challenges head on. Simplify enterprise data management, increase data accuracy, and reduce your total cost of ownership.""")
    AC_DATA_VOLUME_NUMBERS_OBJECTS_USING = """The data volume in numbers AC 10.0 objects using the “AC 10.0 License Audit” service is extracted."""
    BW_PART_MEMORY_LICENSE_SYSTEM_PEAK = dedent("""\
        SAP HANA versions prior to Support Package 06 Rev66 and Support Package 05 Rev59.07 differentiate
        memory used in BW scenarios and memory used in non-BW scenarios for license audit purposes.
        During the hourly measurements, SAP HANA database first computes the license memory utilization as
        stated above. In a next step, system computes the ratio of the size of the persistent data used for BW
        versus the size of all data stored in the database.
        The value of the license memory measurement is subsequently split in a BW and a non-BW part
        according to this ratio. The computed value for the non-BW part is reported as part of ID 0672 (overall
        peak) and 0673 (monthly peak). The computed value for the BW part is reported as part of ID H010
        (overall peak) and H011 (monthly peak).
        A BW system always stores database content in non-BW schemas, e.g. system information such as
        catalog tables and statistics information stored by the SAP HANA internal statistics server. As a result,
        even on a pure BW system, license measurement will always report some non-BW usage.""")
    HANA_NUMBER_TABLES_CREATED_USERS_BW = dedent("""\
        Starting with Support Package 03 SAP HANA determines and stores the number of tables created by
        other users than the BW technical users that are found in the BW schemas and have been modified in
        the last 31 days. This number is reported as part of ID and is an indicator/threshold for customer created
        tables on the HANA Database.""")
    SCM_SAP_SAFEGUARDING_ADVANCED_PLANNING_SCHEDULING = dedent("""\
        Advanced Planning and Scheduling for Mission Critical Projects consists of Advanced Planning &
        Scheduling and Safeguarding SCM, which is a quality assurance program for the start-up phase of
        customers’ mySAP SCM solution. Safeguarding SCM includes: SAP Safeguarding for Implementation and
        SAP System Administration for SCM. Services are delivered at defined project phases to assess risk factors
        and to give recommendations to evaluate and mitigate the identified risks in terms of technology, operations
        and functionality. Furthermore it includes essential knowledge transfer for customers’ SAP APO
        administration staff and an automatic notification in certain critical system situations. An implemented SAP
        Solution Manager with activated Computing Center Management System (CCMS) is a pre-requisite for this
        offering.""")
    EHS_MANAGEMENT_SAP_MANAGEMENT_SAFETY_INCLUDING = dedent("""\
        SAP Environment, Health, and Safety Management (SAP EHS Management) is a comprehensive and integrated application that helps companies implement EHS strategies on a local and global level. With its
        range of functionality and capacity to scale globally, SAP EHS Management allows companies to overcome the challenges of disconnected systems, regions, and departments. It empowers executives to address
        regulatory compliance and enhance their company’s corporate reputation. It enables them to reduce costs by taking an integrated approach to operational risk management. SAP EHS Management serves as a
        foundation for companies to address the needs of their corporate sustainability initiatives and comprises the combined capabilities of SAP EHS Management, environmental compliance; SAP EHS Management,
        product safety; and SAP EHS Management, health and safety (see Descriptions below).

        Provision of basic EHS data, including a substance database; support for specification management,
        report definition, and phrase management; an EHS quality management interface; and tools such as
        import and export functions
        Support for environmental compliance, including air, water, and waste emissions and permit management

        Support for product safety, including management of material safety data sheets and labels; generation, shipping, and management of product safety documents; dangerous goods
        management; substance volume tracking; and support for bills of material transfer

        Support for health and safety, including support for managing incidents, hazardous substances, industrial hygiene and safety, and occupational health""")
    ORGANIZATIONS_TALENT_APPLICATION_OFFERS_RECRUITING_MANAGEMENT = dedent("""\
        The SAP® E-Recruiting application offers organizations recruiting management functions needed to locate
        appropriate talent, including intelligent electronic screening, filtering, sorting, and ranking. SAP E-Recruiting
        enables organizations to create multiple talent pools that can serve as effective sourcing channels and can
        help develop early relationships with a potential workforce inside and outside the organization""")
    COMPLIANCE_SAP_SOFTWARE_SOLUTION_VIRSA_CALIBRATOR = dedent("""\
        Virsa Compliance Calibrator for SAP software automates the real-time detection and prevention of security
        and controls violations to deliver continuous compliance with regulatory mandates and prevent internal fraud.
        The software reduces IT and audit costs and enables high standards of corporate governance. As the only
        solution of its kind that prevents cross-enterprise risk in real-time, the product is an important part of the
        overall SAP for Governance, Risk and Compliance solution set""")
    MANAGERS_MANAGEMENT_SAP_BUSINESSOBJECTS_ACCESS_CONTROL = dedent("""\
        SAP BusinessObjects Access Control delivers a comprehensive, crossenterprise set of access controls that
        enables all corporate compliance stakeholders – including business managers,auditors, and IT security
        managers – to collaboratively define and oversee proper segregation of duties (SoD) enforcement,
        enterprise role management, compliant provisioning, and superuser privilege management""")
    SAP_RISK_FINANCE_RISK_CURRENT_APPLICATION = dedent("""\
        The SAP Tresury and Risk Mangement applocaiton is geared towards analyzing and optimising business processes in the finance area of a company. It offers customers straight-through processing of the principa takss ion a finance department to help ensure optimim liquidity management as well as portfolio and risk mangement - in strick accordance with legal refulations. The softwarethus facilites decisition regarding future investments and borrowing, based on current liquidity analysis and risk positions. at the same time, the application takes into account the current condition in fincial markets in ordet to provide an integrated risk analysis. SAP Treasury and Risk Mangement offers parallel valuation areas to follow different legal requiremetns in parallel, for the  normal position mangement as well as for hedge accounting. Also, Sarbanes-Oxley act (SOX) has been taken and incorporated into the application.

        SAP Treasury and Risk Management application help you make more effective decision utilizing timely information on current market conditions. SAP Treasury and Risk Management is a serise of seolutions that are geared towards analyzing and optimising business processes in the finance area of a company""")
    PACKAGE_MANAGEMENT_PROMOTION_ACCOUNT_TRADE_SUPPORTS = dedent("""\
        The SAP® Account and Trade Promotion Management for Consumer Products package supports core
        account and customer marketing activities that support critical sales channels, including:
         Account management: The industry package supports the management of retailer-oriented activities on
        global and regional levels.
         Trade promotion management: The integrated set of SAP applications helps ensure that your trade
        promotion process is connected, from budgeting planning to pricing and settlement through to execution
        and evaluation. Plus our applications provide the information you need to base volume forecasting on
        historical facts. With the package, you may plan, fund, sell, deliver, execute, validate, track, monitor, pay,
        reconcile, and evaluate your promotion spend and volume plans. You may also create specific plans for
        key accounts""")
    FORECASTING_RETAIL_COMPANIES_REPLENISHMENT_REPLENISHMENT_RETAIL = dedent("""\
        The SAP® Forecasting and Replenishment for Retail application enables retail companies to optimize their
        inventories by supporting a demand-driven replenishment process. Forecasting and replenishment helps
        avoid stock-out situations while also reducing high reserves of stock by micro-forecasting the demand. This
        may have a significant potential for savings, since stock-outs lead to loss of sales and overstocks cause
        capital lockup for retail companies""")
    MAKING_SAP_POS_DATA_MANAGEMENT_RETAIL = dedent("""\
        SAP POS Data Management for Retail improves decision making by gathering facts and figures from your
        retail outlets and making them available throughout your enterprise. It also provides standardized reports
        through a Web-based user interface, enabling managers to access, explore, and analyze incoming sales
        information""")
    SAP_USER_WORKFLOW_SOLUTION_VIRSA_ACCESS = dedent("""\
        Virsa Access Enforcer for SAP is a web-based automated user authorization and approval workflow solution
        that offers continuous compliance for a business by eliminating security and controls violations before they
        are introduced into the system. Part of a complete SAP for Governance, Risk and Compliance solution set,
        the flexible dynamic workflow engine provides automation of user administration from hire to retire.""")
    PACKAGE_MANAGEMENT_PROMOTION_SAP_ACCOUNT_TRADE = dedent("""\
        The SAP Account and Trade Promotion Management for Consumer Products package supports core
        account and customer marketing activities that support critical sales channels, including:
        x Account management: The industry package supports the management of retailer-oriented activities
        on global and regional levels.
        x Trade promotion management: The integrated set of SAP applications helps ensure that your trade
        promotion process is connected, from budgeting planning to pricing and settlement through to
        execution and evaluation. Plus our applications provide the information you need to base volume
        forecasting on historical facts. With the package, you may plan, fund, sell, deliver, execute, validate,
        track, monitor, pay, reconcile, and evaluate your promotion spend and volume plans. You may also
        create specific plans for key accounts.""")
    COMPLIANCE_MANAGEMENT_CONTINUALLY_CHANGING_LANDSCAPE_INCREASINGLY = dedent("""\
        The continually changing compliance landscape increasingly relies on moreefficient and more-effective
        management approaches. SAP BusinessObjects Process Control enables companies to document multiple
        compliance initiatives using a top-down, risk-based approach that drives the development of an efficient and
        effective assessment, testing, and monitoring strategy. With the increased use of automated controls and
        shared evaluations, customers can reduce their cost of compliance, driving further operational efficiencies.
        Completing the solution offering, the management of compliance activities is also supported through the
        reporting of results, including analysis and remediation of issues and, finally, sign-off and certification""")
    SAP_BUSINESSOBJECTS_FINANCIAL_CONSOLIDATION_REPORTING_APPLICATION = dedent("""\
        The SAP BusinessObjects Financial Consolidation application provides CFOs at the world’s largest
        organizations with the speed, processing power, agility, and breadth of analysis needed to complete financial
        consolidation and reporting cycles faster. SAP BusinessObjects Financial Consolidation gives you full
        process control and data transparency, allowing you to simulate unlimited scenarios that address all of your
        performance management reporting requirements""")
    FIREFIGHTER_SAP_EMERGENCY_ACTIVITIES_CONTROLLED_ACCESS = dedent("""\
        Virsa Firefighter for SAP lets "superusers" perform emergency activities outside their role under a controlled
        and auditable environment with powerful controls. Through automated emergency access administration,
        Firefighter tracks, monitors and logs all emergency access activities. Running within SAP systems,
        Firefighter provides efficient usage as well as controlled accountability. Firefighter is a valuable component of
        the overall SAP for Governance, Risk and Compliance solution set""")
    SAP_INCENTIVE_ADMINISTRATION_APPLICATION_VISTEX_OFFERS = dedent("""\
        The SAP Incentive Administration application by Vistex offers a single point of access to the tools and
        information needed to calculate incentive amounts based on enterprise pricing data and user-defined rules
        and formulas. It gives the flexibility to base payouts on predetermined time schedules or when receiving
        customer payments""")
    SAP_MII_MANUFACTURING_PLANT_PROCESSES_APPLICATIONS = dedent("""\
        SAP Manufacturing Integration and Intelligence (SAP MII) application is an environment for creating
        composite applications within the manufacturing plant, specifically enabling multi-data-source analytics and
        transactions, manufacturing intelligence, and plant-to-enterprise integration. SAP MII drives plant-to_x0002_enterprise synchronization by linking ERP business processes to plant manufacturing processes and
        operations – giving production workers and plant management the ability to consume enterprise business
        processes in context to the shop floor. SAP MII enables applications that drive manufacturing excellence
        through performance management and continuous improvement initiatives supported by unique features in
        SAP MII. SAP MII has been designed to handle the unique requirements of plant applications, such as high
        volumes of time series data, multiple data stores, highly variable processes, hardware limitations, user
        interface simplification, and unique manufacturing graphical metaphors such as statistical process control
        (SPC)""")
    SOLUTION_MANAGEMENT_SAP_MERCHANDISING_RETAIL_MULTICHANNEL = dedent("""\
        SAP Merchandising for Retail is a multichannel, international solution suitable for retailers that have a mix of
        company owned stores, franchises, concessions, home shopping, and manufacturing facilities.
        It represents a merchandise management solution built on ERP, encompassing master data, assortment,
        pricing, promotion, and purchasing as well as inventory management and logistical capabilities""")
    DATA_COSTING_INCLUDING_SAP_BUSINESSOBJECTS_PROFITABILITY = dedent("""\
        SAP BusinessObjects Profitability and Cost Management is a Web-based, activity-centric business
        application with capabilities that include activity based costing, driver-based and activity-based resource and
        capacity planning, and objectives and metrics management. The application includes predefined
        dimensionality for model building, including five cost-object dimensions, capacity and revenue dimensions,
        and built-in capability for IT services costing. It offers rapid modeling through default assignments (with
        override options at multiple levels, including department, period, and version) and flexible allocation
        methodologies, including time-splits and timedriven costing, with built-in wizards to make writing time
        equations faster and easier. SAP BusinessObjects Profitability and Cost Management comes with its own
        data bridge and bulk data loader for extracting and loading data and a work manager tool to schedule and
        manage data collection and submission routines""")
    PRICE_BASE_PATTERNS_CUSTOMER_SAP_PRICE = dedent("""\
        The SAP Price Optimization for Retail application uses advanced analytics to determine the initial price and
        manage the optimal base price throughout the lifecycle, based on a client’s own customer-unique demand
        patterns. It examines these customer patterns down to the store-SKU level (segmented by customer if loyalty
        programs or granular data is available) and generates the best combination of base prices to meet category
        and business goals""")
    DUTIES_ACCESS_SEGREGATION_SAP_ACCESS_CONTROL = dedent("""\
        SAP GRC Access Control Package was replaced by SAP BusinessObjects Access Control (N005).
        SAP BusinessObjects Access Control delivers a comprehensive, crossenterprise set of access controls that enables all corporate compliance stakeholders – including business managers, auditors, and IT security
        managers – to collaboratively define and oversee proper segregation of duties (SoD) enforcement, enterprise role management, compliant provisioning, and superuser privilege management.

        Key capabilities
        Enable all corporate compliance stakeholders to collaboratively manage the enforcement of proper segregation of duties

        Detect and resolve violations of segregation of duties and user authorization control by removing access or mitigating situations in which duties cannot be segregated

        Jump-start compliance setup with a comprehensive library of best practices and rules for the segregation of duties

        Help ensure efficient and compliant provisioning of user access throughout the employee lifecycle

        Provide users with privileged but controlled access to quickly address emergency requirements""")
    PROCESSING_SAP_INDUSTRY_SERVICES_ORDER_APPAREL = dedent("""\
        The SAP Apparel and Footwear Solution for Consumer Products package provides a single, integrated
        platform, based on the SAP ERP application, that supports companies operating in the apparel, footwear,
        sports, and fashion industry in multiple lines of businesses − from managing supply chain, logistics,
        operation, and customer and consumer services to financial controlling and corporate services. The solution
        includes functionality tailored specifically to industry needs, like sales order processing, including availability
        check, pricing down to the SKU level, seasonal processing, allocation of stock and future receipts,
        intercompany transactions, third-party order processing, finished goods sourcing, subcontracting, inventory
        management, and in-house and external manufacturing""")
    RISK_TRADE_ENSURE_COMPLIANCE_CUSTOMS_PROCESSES = dedent("""\
        SAP BusinessObjects Global Trade Services (GTS) – Bundle helps companies to lower risk and cost of
        international trade, while helping to ensure full compliance with regional customs and security regulations.
        Companies can streamline complex import and export processes, automate regulatory compliance, help
        ensure expedited customs clearance, and gain the visibility needed to optimize trade processes for lowered
        risk while minimizing duties""")
    CLAIMS_APPLICATION_PROCESSING_SAP_PAYBACKS_CHARGEBACKS = dedent("""\
        SAP Paybacks and Chargebacks by Vistex is an application to manage timely and accurate claims
        processing and settlement actions. The focus is complex pricing contracts, promotional deals, and channel
        partner payback/chargeback rebate claims requiring processing. This application addresses the entire
        spectrum of these processes, from program inception and bill-back claims adjudication to real-time financial
        postings and advanced reporting and analytics""")
    RISK_ENTERPRISE_VALUE_SAP_BUSINESSOBJECTS_RISK = dedent("""\
        SAP BusinessObjects Risk Management provides a best-practice framework for enterprise risk identification,
        collaborative risk analysis, risk-response management, and continuous risk monitoring and reporting. It offers
        real-time insight into all categories of risk, helping you protect existing value, create new value, and increase
        enterprise transparency by aligning corporate strategy, business processes, and controls""")
    ROLE_ROLE_EXPERT_SAP_OWNERS_DEFINITIONS = dedent("""\
        Virsa Role Expert for SAP allows role owners to document enterprise role definitions, enforce best practices,
        perform automated risk assessments, and track changes. Business and technical owners collaborate to
        create compliant role definitions. A flexible methodology and automated mass maintenance capabilities
        provide for major efficiencies. Role Expert is an integrated part of the overall SAP for Governance, Risk and
        Compliance solution set""")
    PLANNING_RETAIL_PLANNING_APPLICATION_STORE_PERFORMANCE = dedent("""\
        The SAP® Planning for Retail application helps retailers define corporate budgets and efficient assortments
        per channel utilizing real-time what-if demand-driven forecasts that leverage week, product, customer, and
        store performance indicators.
        (Formerly: The SAP Merchandise and Assortment Planning for Retail package is an integrated retail planning application
        that brings together comprehensive, real-time performance metrics with powerful planning and simulation. Retailers may
        not only plan but also execute the results of the planning process with SAP Merchandise and Assortment Planning for
        Retail. The result is that employees in finance, merchandising, store operations, and trading-partner organizations may
        all plan and execute according to shared objectives.""")
    INVENTORY_SUPPLY_CHAIN_SAP_APPLICATION_LEVELS = dedent("""\
        The SAP Enterprise Inventory Optimization application by SmartOps works with SAP Business Suite
        software to help keep inventory levels low while maintaining target delivery service levels by enabling supply
        chain analysts to sense and respond to supply chain fluctuations. The application offers advanced features
        to dynamically and reliably determine optimal, demanddriven, and time-phased inventory targets for every
        item at every location throughout the supply chain, resulting in inventory cost savings""")
    REACH_SAP_PRODUCT_COMPLIANCE_EHS_MANAGEMENT = dedent("""\
        SAP REACH Compliance was replaced by SAP EHS Management: product and REACH compliance (N034).
        SAP EHS Management product and REACH compliance option, helps manage product compliance with
        global and local regulations such as Registration, Evaluation, Authorization, and Restriction of Chemicals
        (REACH) and the directive on the restriction of the use of certain hazardous substances in electrical and
        electronic equipment (RoHS). It helps companies identify, manage, track, document, and communicate
        properties, registrations, and uses of materials, products, and substances""")
    PRICING_APPLICATION_HELPS_CUSTOMERS_MARGIN_ACROSS = dedent("""\
        The SAP® Price and Margin Management application by Vendavo helps customers significantly boost
        revenue and profitability through optimized pricing. The application helps you understand your actual
        realized price and margin across multiple dimensions, including product lines, territories, and customers.
        Profit-and-loss owners and business leaders can set margin targets and develop the right pricing strategies
        with confidence. Brand and product owners are given insights to set list and target pricing across their
        portfolio to be as competitive as possible. For salespeople, the solution provides simple, actionable guidance
        to the front lines, enabling them to negotiate confidently, secure deal approvals quickly, and sell more
        profitably""")
    PLANNING_SAP_APPLICATION_CONSOLIDATION_ANALYSIS_CONSOLIDATION = dedent("""\
        SAP BusinessObjects Planning and Consolidation application, version for SAP NetWeaver, is the only
        unified planning, budgeting, forecasting, and consolidation application that is built directly on the SAP
        NetWeaver technology platform and designed specifically for the SAP software user. The application
        supports every function for planning and consolidation, including:
        • Business planning – Budgeting and planning for sales and revenue, capital expenditures,
        headcount and staffing, expenses, and cash flow
        • Forecasting – Rolling forecasts, continuous planning, and collaboration
        • Consolidation – Intercompany eliminations, currency translation, allocations, and management
        and legal consolidation
        • Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver
        analysis (for example, industry, growth, and capacity)""")
    EHS_MANAGEMENT_PRODUCT_COMPLIANCE_MANAGEMENT_SAP = dedent("""\
        SAP EHS Management, product and REACH compliance option, helps manage product compliance
        with global and local regulations such as Registration, Evaluation, Authorization, and Restriction of
        Chemicals (REACH) and the directive on the restriction of the use of certain hazardous substances in
        electrical and electronic equipment (RoHS). It helps companies identify, manage, track, document,
        and communicate properties, registrations, and uses of materials, products, and substances.

        substances and substances of very high concern (SVHC)
        Support of REACH processes, including substance and material management, end-point management, and registration management

        Product compliance reporting

        Management of product compliance documents

        Support for supply chain collaboration, including task and campaign management

        Note: SAP EHS Management, product and REACH compliance, includes the rights to use the following, and only the following, EHS management functionality for use in conjunction with SAP EHS
        Management, product and REACH compliance: substance database, specification management, report definition for creation of substance and material declarations, and substance volume tracking.
        No other use or application of the functionality of SAP EHS Management or SAP EHS Management, product safety, is permitted.""")
    SAP_PROMOTION_OPTIMIZATION_PROMOTIONS_RETAIL_KEY = dedent("""\
        SAP Promotion Optimization for Retail offers functions for gaining insight into sales transactions and key
        figures for affinity, cannibalization, non-promotion purchases, and other product relationships. The
        information provided by SAP Promotion Optimization helps with predictions about which combination of
        product prices and promotions can achieve a sustained improvement in financial results. Users can display
        key figures from previous promotions and plan future promotions. They can determine targets, select
        promotion articles, plan advertising, and analyze vendor business.
        SAP Promotion Optimization for Retail was replaced by SAP Promotion Optimization and Merchandising
        Layout for R and WD.""")
    PROJECTS_MAY_SAP_RESOURCE_MANAGEMENT_PROFESSIONAL = dedent("""\
        The SAP Resource Management for Professional Services package is software for searching, allocating,
        and optimizing internal and external professionals to projects. Resources may be allocated based on
        individual personal skills maintained in the human resource system, improving the retrieval of adequate
        personnel. Professionals may be leveled across projects to optimize utilization""")
    SAP_BUSINESSOBJECTS_INTERCOMPANY_BUSINESS_UNITS_RECONCILE = dedent("""\
        SAP BusinessObjects Intercompany enables business units to reconcile intercompany balances in real time
        via the Web and allows corporations to close their books faster. It provides the tools for business units to
        debate and reconcile balances directly with one another (peer to peer), eliminating extra work and delays at
        the corporate and divisional levels. This removes intercompany reconciliation from the critical path, improving
        both the speed and the accuracy of the closing process. SAP BusinessObjects Intercompany is a stand_x0002_alone application that works alongside any consolidation application – both SAP and non-SAP""")
    MARKDOWNS_USERS_MARKDOWN_SAP_MARKDOWN_OPTIMIZATION = dedent("""\
        The SAP Markdown Optimization for Retail package establishes the optimum frequency, timing, and depth of
        clearance or markdowns. When managed as a lifecycle approach, markdowns are minimized and gross
        margin and sell-through is maximized. Users can determine which items to mark down and when the
        markdowns should occur. Users can also specify the locations where markdown events should be executed
        and manage to an inventory or profitability goal for the overall markdown even""")
    CLOSING_AUTOMATE_CLOSE_FINANCIAL_CLOSING_COCKPIT = dedent("""\
        The SAP® Financial Closing cockpit helps you to coordinate, automate, monitor, and analyze closing tasks
        for the (legal) entities of your group, even in heterogeneous SAP software system landscapes. It provides a
        “global game plan” for the entity financial close and enables organizations to standardize and automate their
        best practices for the closing process. It can reduce the time to close and the effort involved in closing
        activities while improving data quality, reducing error rates, and providing complete visibility into what is
        being done when and by whom""")
    WORKFORCE_DEPLOYMENT_WFD_BUSINESS_SAP_WORKFORCE = """SAP Workforce Deployment for Retail and Wholesale Distribution (WFD) offers functions for demand-driven workforce deployment planning in a retail environment at corporate, store, and department level. For example, WFD makes it possible to map the automatic creation of workforce schedules based on company variables entered during implementation and to map connections to external systems. The core element of WFD, the Optimization Engine, calculates workforce deployment on the basis of the demand forecast and of weighted variables such as personnel requirements, budget constraints, employee qualifications, employee availability, and workplace regulations. Recurring activities and campaigns can also be included in planning. Thus, workforce deployment becomes an automated process that enables optimized and efficient personnel deployment through compliance with business goals. For information purposes, extensive analysis options are available to support business process management and to display target/actual deviations. SAP Multisite Workforce Deployment provides consistent processes to support efficient workforce deployment and, therefore, to help companies achieve their business goals"""
    SAP_BUSINESSOBJECTS_DATA_FINANCIAL_MANAGEMENT_INFORMATION = dedent("""\
        With SAP BusinessObjects Financial Information Management, finance professionals can manage the
        process of accessing, mapping, and loading information from source systems and between the SAP
        BusinessObjects Financial Consolidation, the SAP BusinessObjects Profitability and Cost Management, and
        the SAP BusinessObjects Planning and Consolidation applications. The software combines an intuitive user
        interface with functionality that facilitates full compliance, builds trust, and helps ensure data reliability – from
        source to disclosure. SAP BusinessObjects Financial Information Management provides extensive
        connectivity to SAP and non-SAP applications. As a result, you gain robust data collection capabilities
        combined with strong finance controls, data validation functions, and comprehensive auditability, thereby
        helping to ensure the delivery of quality financial data""")
    SAP_BUSINESSOBJECTS_GLOBAL_TRADE_SERVICES_GTS = dedent("""\
        SAP BusinessObjects Global Trade Services (GTS) – Export automates and streamlines complex export
        processes to help ensure faster delivery to customers by minimizing delays at national borders while
        ensuring compliance with relevant regulations and mitigating the financial risk of global transactions""")
    CONTRACT_SAP_MANAGEMENT_MANAGEMENT_CLM_ENABLES = dedent("""\
        SAP Contract Lifecycle Management (SAP CLM) enables proactive management of all aspects of the life of
        a contract, from strategy and creation to negotiations and finalization and from contract visibility to internal
        and external compliance and performance management. SAP CLM supports the contract management
        process and also enables contract execution and compliance with operational contracts in the underlying
        Materials Management system via packaged integration""")
    COMPLIANCE_SAP_PROCESS_CONTROL_BUSINESSOBJECTS_EFFICIENT = dedent("""\
        SAP GRC Process Control was replaced by SAP BusinessObjects Process Control (N013).
        The continually changing compliance landscape increasingly relies on more efficient and more-effective
        management approaches. SAP BusinessObjects Process Control enables companies to document multiple
        compliance initiatives using a top-down, risk-based approach that drives the development of an efficient and
        effective assessment, testing, and monitoring strategy. With the increased use of automated controls and
        shared evaluations, customers can reduce their cost of compliance, driving further operational efficiencies.
        Completing the solution offering, the management of compliance activities is also supported through the
        reporting of results, including analysis and remediation of issues and, finally, sign-off and certification.""")
    TRADE_SAP_BUSINESSOBJECTS_GLOBAL_SERVICES_GTS = dedent("""\
        SAP BusinessObjects Global Trade Services (GTS) – Trade Preferences helps make the most of
        international trade agreements, with capabilities to solicit vendor declarations, determine the eligibility of
        products for preferential treatment, and issue certificates of origin to customers""")
    SALES_SALES_PACKAGE_SUPPORTS_CUSTOMER_PROCESS = dedent("""\
        The SAP® Product Sales and Distribution for Media package enables product sales through multiple
        channels. Comprising both subscription sales and single-copy sales, it supports publishers in attracting new
        subscribers, rewarding loyalty, and providing premium customer service. Sales professionals can process
        orders, issue invoices, manage renewals, redirect, handle donations, terminate or suspend subscriptions,
        and analyze and process complaints while instantly identifying the customer, newspaper carrier, single-copy
        agent, or retail outlet with whom they are dealing. The package also includes the distribution logistics for
        shipping publications as well as third-party products, such as packaging for mail and home delivery, auditing
        postal services charges, processing payments to carriers, and managing returns. It supports total market
        coverage and merging internal and partner address lists""")
    SAP_ERP_DATA_MAINTENANCE_VISTEX_PRICING = dedent("""\
        SAP Data Maintenance for ERP by Vistex – Pricing is a frontend tool that provides a flexible user interface to
        manipulate and automate mass pricing data updates in SAP ERP""")
    SAP_ERP_DATA_MAINTENANCE_VISTEX_RESOURCES = dedent("""\
        SAP Data Maintenance for ERP by Vistex – Resources is a frontend tool that provides a flexible user
        interface to manipulate and automate mass data updates in SAP ERP""")
    REVENUE_MEDIA_PRODUCT_ADVERTISING_SALES_FULFILLMENT = dedent("""\
        Media Product and Advertising Sales Fulfillment (IS-M/SD, IS-M/AM) supports the following functions:
        circulation planning, delivery execution, billing, settlements (contracts, commissions, etc.) and statistics
        (ABC, IVW, ...). Pricing is based on the customer’s current gross annual revenue. If the functionality will be
        used within a sub-organization (affiliate or division) of the corporation then the applicable revenue of this
        sub-organization applies.""")
    SUPPLY_CHAIN_SAP_BUSINESSOBJECTS_SUPPLY_CHAIN = dedent("""\
        The SAP BusinessObjects Supply Chain Performance Management application helps companies achieve
        measurable improvements in supply chain effectiveness, by focusing on actionable, operational process
        metrics that impact supply chain performance""")
    PERFORMANCE_ORGANIZATIONS_ECONOMIC_SOCIAL_ENVIRONMENTAL_SET = dedent("""\
        The SAP BusinessObjects Sustainability Performance Management application helps organizations manage
        economic, social, and environmental risk and pursue opportunities to increase profitability. You can
        communicate performance, set goals and objectives, monitor activities, and cut data collection and reporting
        time and complexity. The solution provides a reporting and management framework to set and track social,
        environmental, and economic key performance indicators (KPIs). With this support, organizations can focus
        on driving sustainability performance rather than on collecting data and compiling reports""")
    PLANNING_SAP_NETWEAVER_USER_BUSINESSOBJECTS_PLANNING = dedent("""\
        SAP BusinessObjects Planning, version for SAP NetWeaver, is part of the only unified planning, budgeting,
        forecasting, and consolidation application that is built directly on the SAP NetWeaver technology platform
        and designed specifically for the SAP software user. With the planning capabilities provided by SAP
        BusinessObjects Planning, version for SAP NetWeaver, you get support for:
         Business planning – Budgeting, sales and revenue planning, capital expenditure planning,
        headcount and staffing, expense planning, and cash flow planning
         Forecasting – Rolling forecasts, continuous planning, and collaboration
         Management reporting and analysis Key Capabilities
         Intelligent action panes to guide users through the application, driving user productivity, efficiency,
        and effectiveness
         The ability to include discussion threads and unstructured data to provide more context to reports
        and other documents
         Use of familiar desktop tools, such as Microsoft Office, to accelerate user adoption
         A fully documented audit trail to reduce external audit cost""")
    CLOSING_AUTOMATE_LOCAL_CLOSE_SAP_FINANCIAL = dedent("""\
        The SAP Financial Closing cockpit helps you to coordinate, automate, and monitor local closing tasks even
        in heterogeneous system landscapes. It provides a “global game plan” for the local financial close and
        enables organizations to standardize and automate their best practices for the closing process. It can reduce
        the time to close and the effort involved in closing activities while improving data quality, reducing error rates,
        and providing complete visibility into what is being done when and by whom""")
    PROMOTIONAL_EVENTS_SAP_PROMOTION_MANAGEMENT_RETAIL = dedent("""\
        The SAP Promotion Management for Retail application allows retailers to plan, visualize, organize, and
        execute promotional events, to maximize profitability, minimize errors, and help ensure accurate and timely
        execution. It streamlines the promotion planning business process and provides a retailer with features to
        deliver innovative and effective promotional events to the end consumer.""")
    PLANNING_SAP_BUSINESSOBJECTS_CONSOLIDATION_MICROSOFT_ANALYSIS = dedent("""\
        SAP BusinessObjects Planning and Consolidation, version for the Microsoft platform, is one of the
        SAP BusinessObjects enterprise performance management solutions. The application helps you
        create efficiency across planning, budgeting, forecasting, and consolidation activities. The software
        provides native support for Microsoft Office applications, giving users access to a familiar software
        environment to further boost productivity. With SAP BusinessObjects Planning and Consolidation,
        version for the Microsoft platform, you get support for:
         Business planning – Budgeting and planning for sales and revenue, capital expenditures, headcount
        and staffing, expenses, and cash flow
         Forecasting – Rolling forecasts, continuous planning, and collaboration
         Consolidation – Intercompany eliminations, currency translation, allocations, and management and
        legal consolidation
         Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver
        analysis (for example, industry, growth, and capacity""")
    SAP_RECYCLING_ADMINISTRATION_APPLICATION_HELPS_ORGANIZATION = dedent("""\
        The SAP Recycling Administration application helps your organization ensure compliance with worldwide
        environmental legislation on packaging waste, batteries, and WEEE (Waste Electrical and Electronic
        Equipment) and to meet standards set by distributors, such as on-packaging sustainability""")
    PRODUCT_SAFETY_HAZARDOUS_SAP_EHS_MANAGEMENT = dedent("""\
        SAP EHS Management, product safety option, helps producers and distributors of hazardous and regulated
        products and goods meet requirements for authoring and distributing outbound material safety data sheets,
        labels, shipping documents, and other product-related documents. The software supports substance volume
        tracking and general product safety processes such as the safe storage, handling, and shipping of
        hazardous materials. Refer to SAP EHS Management, product and REACH (Registration, Evaluation,
        Authorization, and Restriction of Chemicals) compliance (described below), for capabilities specifically
        related to REACH and RoHS (restriction of hazardous substances)""")
    BUSINESS_CATEGORY_MANAGEMENT_SOLUTION_ENABLES_CP = dedent("""\
        The Category Management solution enables CP companies to collaborate with their business partners to
        create business plans, monitor results, and fine-tune their strategies.""")
    PLANNING_MICROSOFT_SAP_BUSINESSOBJECTS_PLANNING_VERSION = dedent("""\
        SAP BusinessObjects Planning, version for the Microsoft platform, is one of the SAP BusinessObjects
        enterprise performance management solutions. The planning elements of the application help you create
        efficiency across planning, budgeting, and forecasting activities. The software provides native support for
        Microsoft Office applications, giving users access to a familiar software environment, to further boost
        productivity. With the planning capabilities provided by SAP BusinessObjects Planning, version for the
        Microsoft platform, you get support for:
         Business planning – Budgeting and planning for sales and revenue, capital expenditures, headcount and
        staffing, expenses, and cash flow
         Forecasting – Rolling forecasts, continuous planning, and collaboration
         Management reporting and analysis Key Capabilities
         Business process flows to help get work completed consistently across the enterprise, thereby improving
        budget cycle times and accuracy
         Intelligent action panes to guide users through the application, driving user productivity, efficiency, and
        effectiveness
         The ability to include discussion threads and unstructured data to provide more context to reports and
        other documents
         Use of familiar desktop tools, such as Microsoft Office, to accelerate user adoption
         A fully documented audit trail to reduce external audit costs""")
    INITIATIVES_SAP_MANAGEMENT_MANAGERS_CORPORATE_EXECUTIVES = dedent("""\
        SAP BusinessObjects Strategy Management is an application that helps both line-of-business managers and
        corporate executives drive strategic execution to achieve better results. By clearly linking corporate strategy
        to prioritized initiatives, weighted measures, performance targets, and people, customers can translate
        strategies into understandable priorities and tasks that employees at all levels can execute with confidence.
        It provides executives with the tools to communicate and manage goals, initiatives, and metrics – from initial
        definition to completed execution. And because the software enables managers to distill strategies down to
        initiatives and tasks, it provides all employees with actionable plans that they can understand and adopt.
        Companies can also link employee incentives in the SAP ERP Human Capital Management solution to
        individual objectives, to increase motivation and help ensure an even greater chance of success""")
    EXPORT_SAP_BUSINESSOBJECTS_GLOBAL_TRADE_SERVICES = dedent("""\
        SAP BusinessObjects Global Trade Services (GTS) – Restitution manages and calculates the restitution for
        the export of common agricultural products (CAP) out of the European Union, with capabilities to assign
        securities, manage export licenses, maintain recipes, and calculate and apply for refunds""")
    SAP_CONSOLIDATION_NETWEAVER_CONSOLIDATION_ANALYSIS_BUSINESSOBJECTS = dedent("""\
        SAP BusinessObjects Consolidation, version for SAP NetWeaver, is part of the only unified planning,
        budgeting, forecasting, and consolidation application that is built directly on the SAP NetWeaver technology
        platform and designed specifically for the SAP software user. With the consolidation capabilities provided by
        SAP BusinessObjects Consolidation, version for SAP NetWeaver, you get support for:
         Consolidation – Intercompany eliminations, currency translation, allocations, and management and legal
        consolidation
         Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver analysis
        (for example, industry, growth, and capacity""")
    ADVERTISING_PRINT_SINGLE_TYPES_ADS_SAP = dedent("""\
        The SAP Advertising Sales for Media package automates advertising operations of newspapers, magazines,
        and other print publishers. It comprises a single platform that offers a range of advertising types, including
        both online and print ads as well as classified and display ads. It can be used to create cross-media
        advertising packages and up-sells in a single invoice for all types of advertising services. It also enables
        sophisticated contract management, sales agent commission and revenue recognition, and distribution
        capabilities, integrated with financial controls""")
    ACCESS_ACROSS_SAP_BUSINESSOBJECTS_ACCESS_CONTROL = dedent("""\
        SAP BusinessObjects Access Control, version for midsize companies, enables efficient protection of
        information and prevention of fraud by controlling access and authorizations across the company. The
        application minimizes the time and cost of enforcing segregation of duties across applications and prevents
        improper access to IT systems""")
    DRM_FUNCTIONALITY_SELLING_COMPONENTS_ASSEMBLIES_END = dedent("""\
        The Distributor Reseller Management (DRM) functionality provides a business management solution for the
        High Tech manufacturer/supplier selling components, assemblies, and/or end items through
        distributors/resellers, as well as for the distributor/reseller buying components, assemblies, and end items
        from various manufacturer/suppliers, and selling these products through to customers. Business processes
        supported include: sell-in, sell-through, special buys, ship and debit, lot/batch tracking, and price protection.
        Pricing for DRM is based on the customer's current gross annual revenue. If the functionality will be used
        within a sub-organization (affiliate or division) of the corporation then the revenue of this sub-organization
        applies""")
    APPLICATION_CUSTOMERS_SAP_PROMOTIONS_AGREEMENTS_VISTEX = dedent("""\
        The SAP Promotions and Agreements application by Vistex offers visibility across the trade agreement and
        promotion lifecycle. It allows the reconciliation of special pricing or spending programs that are offered as
        incentive to retailers, distributors, or end customers. The ERP-based application is targeted toward
        midmarket customers in consumer products and wholesale distribution""")
    PORTFOLIO_STRATEGY_PLANNING_PROFESSIONAL_SERVICES_MANAGEMENT = dedent("""\
        The SAP® Strategy and Planning for Professional Services package gives you access to comprehensive
        portfolio planning and optimization processes. Using a portal-based user interface, SAP Strategy and
        Planning for Professional Services provides functions for portfolio management, expertise management, and
        portfolio monitoring""")
    CONSOLIDATION_SAP_BUSINESSOBJECTS_CONSOLIDATION_MICROSOFT_ANALYSIS = dedent("""\
        SAP BusinessObjects Consolidation, version for the Microsoft platform, is one of the SAP BusinessObjects
        enterprise performance management solutions. The consolidation elements of the application help create
        efficiency across consolidation activities. The software provides native support for Microsoft Office
        applications, giving users access to a familiar software environment to further boost productivity. With the
        consolidation capabilities provided by SAP BusinessObjects Consolidation, version for the Microsoft
        platform, you get support for:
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
    TICKET_OFFERS_FUNCTIONS_REVENUES_SALES_SAP = dedent("""\
        SAP Ticketing Revenue Management for Railways offers functions for consolidating revenues from ticket
        sales at different points of sale. Revenues can then be analyzed, assigned, and forwarded to the financial
        systems. It is also possible to view revenues from ticket sales in real time. In addition, the software offers
        functions for analyzing detailed ticket information (route, distance, and price).""")
    HELPS_COMPLIANCE_SYSTEMS_SAP_BRAZIL_NOTA = dedent("""\
        Nota Fiscale Electronica helps ensure lasting comprehensive compliance with Brazil’s electronic invoicing
        requirements and provides ongoing support for evolving Brazilian e-trade and tax regulation. It helps reduce
        compliance costs with automated, certified, and secure interfaces to state and federal level government
        systems, while efficiently utilizing existing IT investments by connecting to SAP and non-SAP software
        systems.
        SAP® Electronic Invoicing for Brazil (SAP Nota Fiscal Electronica) for SAP S/4HANA® (outbound) helps
        ensure compliance with Brazil’s electronic invoicing requirements and provides ongoing support for evolving
        Brazilian e-trade and tax regulation. It helps reduce compliance costs with automated, certified, and secure
        interfaces to state- and federal-level government systems while efficiently utilizing existing IT investments by
        connecting to SAP and non-SAP software systems""")
    HELPS_COMPLIANCE_SYSTEMS_SAP_ELECTRONIC_NOTA = dedent("""\
        Nota Fiscale Electronica helps ensure lasting comprehensive compliance with Brazil’s electronic invoicing requirements and provides ongoing support for evolving Brazilian e-trade and tax regulation. It helps reduce compliance costs with automated, certified, and secure interfaces to state and federal level government systems, while efficiently utilizing existing IT investments by connecting to SAP and non-SAP software systems.

        Key capabilities
        Electronic invoice filing

        Electronic acknowledgement and authorization

        Ability to connect with SAP and non-SAP enterprise solutions

        Conformance with validation standards""")
    SAP_TELECOMMUNICATIONS_BILLING_SOLUTION_CONVERGENT_CSPS = dedent("""\
        With the SAP Billing for Telecommunications package, communications service providers (CSPs) can
        optimize their billing, invoicing, and settlement processes, charge in real time, and manage receivables and
        payables with full transparency while operating in a customer-centric and partner-centric manner.
        SAP Billing for Telecommunications is an integrated solution for service-provider billing that comprises SAP
        Convergent Charging for Postpaid Telecommunications, the SAP Convergent Invoicing for
        Telecommunications, SAP Customer Financials Management for Telecommunications, and SAP Convergent
        Charging for Prepaid Telecommunications (please see solution descriptions below). This underlying
        modularity allows CSPs to license this complete solution and deploy it all at once or in value-based phases
        over time.
        SAP Billing for Telecommunications includes application interfaces that allow it to be implemented with the
        SAP Customer Relationship Management (SAP CRM) application or non-SAP CRM software and SAP or
        non-SAP general ledger solutions""")
    PACKAGE_COMPLETE_PROCESS_BILLING_INVOICING_HELP = dedent("""\
        With the SAP Charging and Billing for High Tech package, you can achieve a complete solution for the
        consume-to-cash business process – from real-time pricing, rating, and charging to convergent billing,
        invoicing, and collections – while gaining the power to handle high volumes of transactions and data. The
        modular software package can help your company optimize its billing and invoicing process, charge in real
        time, and manage receivables and payables in compliance with applicable regulations and with full
        transparency. It can also help you obtain a single, complete view of customer and partner activities""")
    SAP_BUSINESSOBJECTS_SPEND_PERFORMANCE_MANAGEMENT_PROVIDES = dedent("""\
        SAP BusinessObjects Spend Performance Management provides full visibility into direct and indirect spend.
        The software helps procurement business users to proactively identify measurable cost-savings
        opportunities, analyze supplier risk factors, and plan supply and sourcing strategies""")
    PRICING_ANALYTICS_SAP_PRICE_MARGIN_MANAGEMENT = dedent("""\
        SAP Price and Margin Management by Vendavo, pricing dashboard & analytics option, is a preconfigured
        solution combining the best of pricing analytics and embedded best practices to quickly identify profit
        improvement opportunities and guide pricing strategy. Pricing dashboard & analytics is a subset of the SAP
        Price and Margin Management application and a high value first step to find specific areas of margin leakage
        and profit opportunity.""")
    SAP_MANAGEMENT_PRICING_PRICE_MARGIN_APPLICATION = dedent("""\
        SAP Price and Margin Management by Vendavo, deal pricing analysis option, gives sales users deal-specific
        context, history and scorecards (within existing SAP Customer Relationship Management [SAP CRM]
        application or quote systems) to support better negotiation outcomes. Deal pricing analytics is a subset of
        the SAP Price and Margin Management application and an add-on to pricing dashboard and analytics.""")
    PRICING_DEAL_SAP_PRICE_MARGIN_MANAGEMENT = dedent("""\
        SAP Price and Margin Management by Vendavo, deal pricing optimization option, builds on deal pricing
        analytics to deliver fine-grained segmentation, segment-specific optimized target prices for sales, and
        enhanced price performance analysis. Deal pricing optimization is a subset of the SAP Price and Margin
        Management application and an add-on to deal pricing analytics.""")
    PRICE_BASED_SAP_TRADE_PROMOTION_OPTIMIZATION = dedent("""\
        SAP Trade Promotion Optimization enables trade marketing and sales teams to leverage advanced
        predictive modeling to suggest optimal price and merchandising decisions based on goals and objectives, or
        to assess revenue, volume & profitability potential based on promotional period, promotion vehicles,
        products, price points & other factors""")
    CLOCK_WORKFORCE_SCHEDULE_EMPLOYEES_ITIME_FUNCTIONALITY = dedent("""\
        SAP Workforce Management for Retail is a centrally managed and integrated solution that enables retailers
        to optimize Workforce processes to help increase productivity, improve customer service, and reduce labor
        costs.
        The software provides robust schedule optimization, allowing alignment of business needs more closely with
        employees while producing effective and efficient scheduling at a quarter-hour workload model based on a
        historically trended forecast.
        iTime clock functionality allows employees to clock in and out, validating against their schedules, and offers
        online access to both schedule and punch information. iTime clock administration functionality allows
        managers to reconcile employee punches with real-time exception notification, view hour calculations, and
        apply benefits.""")
    RISK_ENTERPRISE_VALUE_SAP_GRC_RISK = dedent("""\
        SAP GRC Risk Management provides a best-practice framework for enterprise risk identification,
        collaborative risk analysis, risk-response management, and continuous risk monitoring and reporting. It offers
        real-time insight into all categories of risk, helping you protect existing value, create new value, and increase
        enterprise transparency by aligning corporate strategy, business processes, and controls.""")
    SALES_OPERATIONAL_BUSINESS_PROCESS_SAP_BUSINESSOBJECTS = dedent("""\
        SAP BusinessObjects Sales and Operational Planning rapid deployment solution.
        Use of this Software is limited to the Sales and Operational business planning process such as consensus
        demand management, supply visibility, rough cut capacity aggregation, and monitoring business process
        utilizing forecast input from Sales, Marketing, Operations and Finance.""")
    PLANNING_X_SAP_BUSINESSOBJECTS_CONSOLIDATION_MICROSOFT = dedent("""\
        SAP BusinessObjects Planning and Consolidation, version for the Microsoft platform, is one of the
        SAP BusinessObjects enterprise performance management solutions. The application helps you
        create efficiency across planning, budgeting, forecasting, and consolidation activities. The software
        provides native support for Microsoft Office applications, giving users access to a familiar software
        environment to further boost productivity. With SAP BusinessObjects Planning and Consolidation,
        version for the Microsoft platform, you get support for:
        x Business planning – Budgeting and planning for sales and revenue, capital expenditures, headcount
        and staffing, expenses, and cash flow
        x Forecasting – Rolling forecasts, continuous planning, and collaboration
        x Consolidation – Intercompany eliminations, currency translation, allocations, and management and
        legal consolidation
        x Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver
        analysis (for example, industry, growth, and capacity)""")
    PLANNING_SAP_X_APPLICATION_CONSOLIDATION_ANALYSIS = dedent("""\
        SAP BusinessObjects Planning and Consolidation application, version for SAP NetWeaver, is the only
        unified planning, budgeting, forecasting, and consolidation application that is built directly on the SAP
        NetWeaver technology platform and designed specifically for the SAP software user. The application
        supports every function for planning and consolidation, including:
        x Business planning – Budgeting and planning for sales and revenue, capital expenditures, headcount
        and staffing, expenses, and cash flow
        x Forecasting – Rolling forecasts, continuous planning, and collaboration
        x Consolidation – Intercompany eliminations, currency translation, allocations, and management and
        legal consolidation
        x Financial reporting and analysis – Ad hoc reporting, automated variance analysis, and driver
        analysis (for example, industry, growth, and capacity)""")
    SUPPORTS_SALES_MANAGEMENT_AGENTS_BROKERS_NEW = dedent("""\
        The SAP® Incentive and Commission Management application, powered by the SAP HANA® platform,
        supports innovative sales management. It supports all common types of payments, incentives, and
        cancellations based on product, policy, or other specific information. Sales structures may be created for
        different distribution channels, such as captive agents, brokers, or independent agents. It offers functions for
        planning sales activities, promoting new business, and making changes in response to new market conditions.
        Support for compensation management is complemented by portfolio definition and management functionality
        with which insurance portfolios or customers can be assigned to agents or brokers. New entries or
        reassignments can be realized quickly. In addition, credentialing functionality manages sales force
        qualifications, including licenses and certificates, and supports credential checks during relevant work
        processes – when issuing policies or calculating commissions, for example""")
    PLANNING_RETAIL_CONNECTION_PACKAGE_MERCHANDISE_ASSORTMENT = dedent("""\
        The Connection package for merchandise and assortment planning provides retail customers using 3rd party
        planning solutions the ability to leverage the integration points available to SAP Merchandising for Retail.
        Specifically, the usage of the Planning for Retail Release Workbench and Budget Monitor to integrate
        approved plans with Purchase Order Management and Open to Buy""")
    SAP_LOSS_PREVENTION_ANALYTICS_RETAIL_COMBATS = dedent("""\
        SAP Loss Prevention Analytics for Retail combats fraud by identifying high-risk transactions and behaviors
        with a completely automated store-auditing tool, and by investigating suspicious situations through access to
        extensive, highly detailed point-of-sale (POS) data, down to each keystroke.""")
    MANAGEMENT_PROJECT_SAP_INCLUDING_LIBRARY_PACKAGE = dedent("""\
        This package enables capabilities for advanced sourcing and supplier qualification, end-user bid solicitation,
        contract management, project management, and operational analysis and reporting. Its features support
        complex supplier qualification and evaluation processes, including a broad library of predefined project and
        RFx event templates, auction tools, complex question types, multicurrency bidding, tiered pricing, total cost
        modeling, robust automated and team-based proposal scoring, constraint-based bid optimization, and the
        ability to award to selected suppliers.
        Features from the SAP Contract Lifecycle Management application are included within the SAP Extended
        Sourcing package and provide the ability to create and manage procurement contracts through an extensive
        template library, a sophisticated clause library, integration with Microsoft Word, and advanced workflow
        review and approval.
        The project management features provide centralized project workspaces, including task and team
        management, collaboration tools, and reporting views into all sourcing activities based on role and system
        authorizations.
        Integration with operational procurement and contracts in the SAP Supplier Relationship Management and
        SAP ERP applications is enabled via standard integrations, including master data synchronization and
        closed-loop process support.""")
    SUPPLIER_FEATURES_CENTRALIZED_CENTRALIZED_ENABLEMENT_SPEND = dedent("""\
        This enables capabilities that include centralized sourcing, centralized contract management, supplier enablement, and basic spend reporting and analysis. Its functionality covers all categories of spend for both materials and services. All features can be used in single- and multi-back-end deployment.
        Centralized sourcing features requests for proposal, supplier bidding, and reverse auctions that enable exchange of product specifications, online supplier negotiations, and the ability to award to selected suppliers. Basic supplier qualification and evaluation capabilities are also supported.
        Centralized operational contracts can be used for direct decentralized call-offs out of connected SAP ERP application systems as well as for distribution to multiple back ends. Contract monitoring for centralized contracts is also supported.
        Spend reporting and analysis features cover standard analytics, including purchasing-group and supplier-level data.
        The supplier enablement features enable a company to interact and collaborate with its suppliers to automate the entire procure-to-pay process. It improves the order handling process by increasing efficiency and transparency from the issue of the purchase order to the invoice.

        Centralized RFx and auctions
        Centralized contract management
        Supplier collaboration and enablement
        Basic supplier qualification
        Standard spend reporting and analysis""")
    PROCESS_SUPPLIER_APPLICATION_ENABLES_SUPPLIER_ENABLEMENT = dedent("""\
        The SAP® Supplier Self-Service application enables supplier enablement capabilities that allow a Web_x0002_based interaction and collaboration with suppliers to automate the entire procure-to-pay process. It improves
        the order-handling process by increasing efficiency and transparency from the issue of the purchase order to
        the invoice.""")
    SUPPLIER_SUPPLIERS_SUPPLIER_MANAGEMENT_SUPPLY_REGISTRATION = dedent("""\
        The SAP® Supplier Lifecycle Management application offers a holistic approach to managing supplier
        relationships. It deals with the supply base as a whole to constantly determine the right mix of suppliers. It
        encompasses the whole lifecycle of individual suppliers – registration, on-boarding, qualification,
        classification, evaluation, and supplier distribution. SAP Supplier Life Cycle Management serves as a
        resource and decision center, offering a single point of entry for all supplier management activities across the
        enterprise. A collaborative platform enables enterprises to build stronger ties between information and supply
        decisions benefitting the supplier relations.
        SAP Supplier Lifecycle Management allows for both self-registration of supplier and buyer-initiated
        registration. A buyer cockpit enables the ability to manage and monitor the potential suppliers and the
        complete registration and on-boarding process. A question library and flexible questionnaire tool support the
        creation of requests for information (RFIs) for supplier qualification. The complete RFI process, including
        comparison of RFI responses, can be monitored in a cockpit. Approved potential suppliers can be distributed
        to multiple back-end systems. Suppliers can be classified using both standard and customer-defined
        attributes and criteria. Supplier evaluation can be started manually or automatically to obtain a basis for
        promoting business relationships with suppliers and for optimizing the supply base.""")
    SPEND_SPEND_PERFORMANCE_MANAGEMENT_ANALYTIC_APPLICATION = dedent("""\
        The SAP® Spend Performance Management analytic application gives you the spend visibility you need to
        proactively identify savings opportunities, reduce supplier risk, and lower spend. Our spend performance
        management software provides comprehensive reporting and process functionality – for smarter purchasing
        decisions throughout your organization.""")
    TREATY_CONDITIONS_PROPORTIONAL_NONPROPORTIONAL_BUSINESS_ASSUMED = dedent("""\
        The SAP® Reinsurance Management Foundation (for active) package comprises the treaty administration
        for assumed proportional and nonproportional business according to periods (with their individual conditions)
        and the participating business partners and brokers. The treaty management encompasses all data for
        controlling settlements as well as important information about the assumed business. Customers may use
        adjustable dialogs to administer proportional and nonproportional treaty types. The flexible condition
        management facilitates the definition of reinsurance conditions for the entire treaty or for components of the
        treaty. Automatic retrocession may also be processed as standard functionality. The enclosed claims_x0002_handling functionality allows the creation of individual losses and loss events, thus providing the basis for
        loss analyses and further accumulation calculations. Loss-dependent conditions are automatically applied to
        the corresponding treaties. The technical accounting for all forms of proportional and nonproportional treaties
        is done automatically, taking into account specific treaty conditions. The application also supports fast-close
        activities and multi-GAAP (Generally Accepted Accounting Principles) accounting""")
    TREATY_CONDITIONS_PROPORTIONAL_NONPROPORTIONAL_BUSINESS_CEDED = dedent("""\
        The SAP® Reinsurance Management Foundation (for passive) package comprises the treaty administration
        for ceded proportional and nonproportional business according to periods (with their individual conditions)
        and the participating business partners and brokers. The treaty management encompasses all data for
        controlling settlements as well as important information about the ceded business. Customers may use
        adjustable dialogs to administer proportional and nonproportional treaty types. The flexible condition
        management facilitates the definition of reinsurance conditions for the entire treaty, for components of the
        treaty, or for the share for each partner participating in the treaty. The enclosed claims-handling functionality
        allows the creation of individual losses and loss events, thus providing the basis for loss analyses and further
        accumulation calculations. Loss-dependent conditions are automatically applied to the corresponding
        treaties. The technical accounting for all forms of proportional and nonproportional treaties is done
        automatically, taking into account specific treaty conditions. The application also supports fast-close activities
        and multiple-GAAP (Generally Accepted Accounting Principles) accounting. Report tools permit the creation
        of evaluations and statistics, delivering full transparency and control over the risks.""")
    SYSTEM_REINSURANCE_ACTIVE_PACKAGE_BUSINESS_FACULTATIVE = dedent("""\
        The SAP® Reinsurance Risk Manager (for active) package is an add-on to the SAP® Reinsurance
        Management Foundation (for active) package and handles the key business processes for risk-based
        reinsurance and facultative business in the main nonlife lines. The administration, claims handling, and
        accounting functionalities, as well as the report tools of the basic system, are fully available when using the
        risk manager functionality for nonlife lines. The system endorses the functions of the basic system with the
        administration and accounting of assumed facultative risks. Additionally, things such as accumulation
        situations or open demand for retrocession are identified and handled automatically by the system.""")
    FACULTATIVE_SYSTEM_REINSURANCE_PASSIVE_PACKAGE_BUSINESS = dedent("""\
        The SAP® Reinsurance Risk Manager (for passive) package is an add-on to the SAP Reinsurance
        Management Foundation (for passive) package and handles the key business processes for risk-based
        reinsured and facultative business in the main nonlife lines. The administration, claims handling, and
        accounting functionalities, as well as the report tools of the basic system, are fully available when using the
        risk manager functionality for nonlife lines. The system endorses the functions of the basic system with the
        administration and accounting of ceded facultative risks. Policies are automatically allocated to the
        corresponding reinsurance treaties, and additional need for facultative coverage is identified.""")
    SUPPORTS_JOINT_PACKAGE_PROCESSES_RELATING_SHARING = dedent("""\
        The SAP® Upstream Contracts Management for Oil & Gas package supports business processes for the
        management and execution of upstream activities relating to joint operating agreements, joint ventures, and
        production sharing contracts (PSCs). The package supports joint venture management processes, including
        partner billings, overhead calculations, and cash calls, according to joint operating agreement terms. To
        support asset portfolio activities, it also supports the farm in/out, earn in/out, and equity redetermination
        accounting requirements. SAP Upstream Contracts Management for Oil & Gas supports the complex
        contractual terms relating to PSCs, including calculations for gross production revenue and royalties as well
        as shares of the petroleum profits (“profit oil”) from the remaining revenue available for sharing. It supports
        the complex accounting processes to calculate, categorize, and recover contractors’ costs. It also supports
        contractualterms relating to sharing of the profits, entitlements, or other costs. The package provides the
        flexibility to configure the handling of unusual contractual terms, which may vary by contract, company, and""")
    DATA_OPERATIONAL_WELL_APPLICATION_SUPPORTS_PRODUCTION = dedent("""\
        The SAP® Upstream Operations Management application supports the total operations for producing an
        asset through the convergence of production, maintenance, engineering, and financials. It supports a
        comprehensive operational data process by integrating all operational data sources. It enables enhanced  data quality and field engineer productivity through data validation and error management as well as  enhanced well downtime management through integration with the SAP Plant Maintenance Rapid Mart
        package. The application natively links production with costing to provide profitability analysis at each well. It provides an integrated hydrocarbon allocation solution that satisfies both operational and accounting needs,
        and it also includes comprehensive and flexible reporting capability.""")
    SUPPLY_CHAIN_PROCESSES_BULK_MANAGEMENT_EXECUTION = dedent("""\
        This package covers business processes for the management and execution of the set of bulk supply chain
        activities, from initial planning to operations and scheduling right through to final settlement. This applies for
        both the midstream supply chain sector (for example, crude oil, from its release out of upstream processes to
        the handover to the refinery) as well as the primary supply chain sector (refined products from the refinery to
        the final bulk terminal or customer). The spectrum of bulk supply chain hydrocarbons may be managed
        within this scenario group, from crude oil to refined products to natural gas and liquid gases. Key processes
        include planning and optimization, operations and scheduling, execution and settlement, and trading and risk
        management.""")
    PACKAGE_PRODUCTS_SUPPORTS_LIFECYCLE_POLICY_ADMINISTRATION = dedent("""\
        This package supports the lifecycle of policy administration based on defined products for the automotive
        line of business. Typical products (for the German-speaking market) are delivered as templates. If a
        customer wants to license this, the SAP® Policy Management Foundation for Insurance package has to be
        licensed as well.""")
    INSURANCE_POLICY_MANAGEMENT_FOUNDATION_SAP_PACKAGE = dedent("""\
        The SAP® Policy Management Foundation for Insurance package supports insurance companies with a line
        of business–independent generic platform to define products and processes for customer-specific needs.
        This speeds up the individual enhancements by using SAP Policy Management Foundation for Insurance
        building blocks that are line-of-business independent. Essential integration interfaces with SAP for Insurance
        solutions are predefined and facilitate the implementation.""")
    POLICY_MANAGEMENT_INSURANCE_LIFE_PACKAGE_PRODUCTS = dedent("""\
        The SAP® Policy Management Life for Insurance package supports the lifecycle of policy administration
        based on defined products for the life and pensions line of business. Typical products (for the German_x0002_speaking market) are delivered as templates. If a customer wants to license SAP Policy Management Life for
        Insurance, the SAP Policy Management Foundation for Insurance package has to be licensed as well.""")
    POLICY_MANAGEMENT_INSURANCE_PROPERTY_CASUALTY_PACKAGE = dedent("""\
        The SAP® Policy Management Property and Casualty for Insurance package supports the lifecycle of policy
        administration based on defined products for the property and casualty (P&C) line of business. Typical
        products (for the German-speaking market) are delivered as templates. If a customer wants to license SAP
        Policy Management Property and Casualty for Insurance, the SAP Policy Management Foundation for
        Insurance package has to be licensed as well.""")
    PLANNING_SOLUTION_TRANSPORTATION_EXECUTION_BULK_LIKE = dedent("""\
        This is a solution for the advanced planning of inbound, outbound, and internal transportation planning,
        scheduling, and execution of bulk materials (like coal, ores, and others) for different modes of transport (like
        marine, rail. or truck). This solution covers the special requirements for bulk transportation for planning and
        execution. It covers all functionality within the SAP Trader’s and Scheduler’s Workbench application.""")
    PLANNING_SOLUTION_TRANSPORTATION_EXECUTION_LIKE_COVERS = dedent("""\
        This is a solution for the advanced planning of inbound, outbound, and internal transportation planning,
        scheduling, and execution of non-bulk materials (like cathodes and others) for different modes of transport
        (like marine, rail, or truck). This solution covers the special requirements for bulk transportation for planning
        and execution. It covers all functionality within the SAP® Trader’s and Scheduler’s Workbench application.""")
    PUBLIC_SECTOR_ORGANIZATIONS_SUPPORT_GOVERNMENT_PROCUREMENT = dedent("""\
        SAP Procurement for Public Sector provides Public Sector organizations a capability to support a wide
        variety of government procurement practices. The software is tailored to support simplified acquisition
        processes as well as the complex processes managed by most government organizations. It includes a
        document builder function to produce complex procurement documents quickly and easily""")
    CONTENT_SAP_EXTENDED_ECM_COMPLETE_MANAGEMENT = dedent("""\
        The SAP® Extended Enterprise Content Management (SAP Extended ECM) application by Open Text is a complete suite of ECM functionalities designed and optimized for deep integration with SAP enterprise applications. The solution has the features to manage all forms of content throughout the entire lifecycle of the content. It combines secure, automated capture, storage, and organization of documents with archiving, data archiving, records management, and imaging functionality. In addition, it provides team collaboration, content centric-workflow, and search-and-retrieval features.
        4. Key capabilities
        Incoming document integration.
        Content-creation and access – With a comprehensive document management and collaboration toolset, SAP Extended ECM helps ensure information workers can quickly brainstorm, develop, share, comment on, and approve any type of unstructured content. Content can be retrieved from any authorized source and viewed through numerous interfaces.
        Integration with SAP software – Once complete, content can be embedded in processes enabled by SAP software and metadata around the content automatically uploaded to SAP software. Conversely, transaction data or metadata or both can be automatically associated with content stored in SAP Extended ECM.
        Content archiving – Once complete, content can be stored in a secure archive, reducing operational costs and improving performance.
        Scanning – Paper documents can be scanned and input into the system, reducing processing costs.
        Records management – SAP Extended ECM’s DoD 5015.2-certified records management functionality allows you to control the complete lifecycle of unstructured content.""")
    MANAGEMENT_DIGITAL_MEDIA_ASSETS_ACROSS_DIGITAL = dedent("""\
        The SAP® Digital Asset Management application by OpenText serves as the single point of management for
        all digital media files and their underlying information. It extends the value of digital assets by enabling users
        to reuse and repurpose media assets across many enterprise workflows without the cost of manual re_x0002_creation or repackaging. In addition, built-in workflow features save time by helping to simplify the
        management, tracking, and contributions to projects across the organization""")
    MARKETING_MARKETING_SAP_INSURANCE_SOLUTION_DESIGN = dedent("""\
        SAP Marketing for Insurance is a solution to design, execute, coordinate, and monitor marketing campaigns
        to communicate with customers across multiple interaction channels. Marketing management helps to improve
        the effectiveness of your marketing activities, enhance resource efficiencies, and empower marketers to
        acquire and develop longterm customer relationships""")
    SALES_SAP_INSURANCE_SOLUTION_IMPROVING_SALES = dedent("""\
        SAP Sales for Insurance is a solution for improving the sales force’s productivity with customer, contact, and
        opportunity management as well as handling of contracts, quotations, and integrated application processing.
        Sales Management is multichannel, including mobile devices and interaction centers. It also leverages
        ecommerce capabilities""")
    CONTENT_MANAGEMENT_PORTAL_PROCESSES_WORKFLOWS_CONTENT = dedent("""\
        The SAP® Portal Content Management application by OpenText helps customers to streamline content
        management processes by integrating content with the workflows and resources available in the SAP
        NetWeaver® Portal component.
        It improves the efficiency of content creation, management, and storage processes while supporting user
        collaboration and communication. Centralized access minimizes inconsistent, erroneous data, while
        document audit trails and permission management features enhance content security.
        * Read-only version does allow editing new content or initiation workflows on existing content.""")
    CONTENT_MANAGEMENT_PORTAL_PROCESSES_CONTENT_MANAGEMENT = dedent("""\
        The SAP® Portal Content Management application by OpenText helps customers to streamline content
        management processes by integrating content with the workflows and resources available in the SAP
        NetWeaver® Portal component.
        It improves the efficiency of content creation, management, and storage processes while supporting user
        collaboration and communication. Centralized access minimizes inconsistent, erroneous data, while
        document audit trails and permission management features enhance content security""")
    CONTENT_MULTIPLE_PORTAL_SITE_MANAGEMENT_APPLICATION = dedent("""\
        The SAP® Portal Site Management application by OpenText enables organizations to build and run multiple
        portals using a comprehensive, integrated Web content management (WCM) system.
        Business users can author content, incorporate content approval workflows, streamline translation, and
        make content readily accessible to employees, customers, and partners via multiple channels. The result?
        Faster time to market, enhanced online business, and greater customer satisfaction.""")
    DAIRY_INTEGRATED_ERP_APPLICATION_SAP_PROCESSES = dedent("""\
        To be able to withstand competitive pressure, dairy companies need fast decision-making processes that are
        supported by highly integrated and easy-to-use milk-specific tools. Additionally, the competition for qualified
        employees is a big industry challenge and employees expect optimal support in their daily work with an
        attractive and intuitive user interface.
        Therefore, the dairy industry requires an integrated, milk-focused SAP® ERP application, which helps plan
        the cycle, from raw material via various processing steps to the finished product and finally to the consumer.
        Due to ongoing internationalization, a global solution is needed that supports consistent global processes
        while at the same time respecting local differences and requirements.
        The SAP Dairy Management application by msg is a scalable and integrated SAP ERP add-on functionality
        for consumer products dairy customers. It is specifically configured for raw material planning, balancing,
        simulation, controlling, valuation, and utilization and addresses known white spaces within the standard SAP
        ERP application""")
    DATA_ANALYTICS_HEALTHCARE_DATA_CONNECT_COMPONENT = dedent("""\
        The E-Care Data Connect component offers comprehensive support for vendor-neutral, multi-venue
        analytics, encompassing clinical and administrative domains. This covers healthcare standards–based data
        integration services to load data into the data warehouse and business intelligence tools to visualize key
        performance indicators, allow for analysis and drill-down, and build customer-specific analytics where
        necessary. It enables both the analytic requirements of collaborative e-care management applications and
        of healthcare provider organizations.""")
    SAP_BUSINESSOBJECTS_MICROSOFT_CONSOLIDATION_CONSOLIDATION_VERSION = dedent("""\
        SAP BusinessObjects Consolidation, version for the Microsoft platform, is one of the SAP BusinessObjects
        enterprise performance management solutions. The consolidation elements of the application help create
        efficiency across consolidation activities. The software provides native support for Microsoft Office
        applications, giving users access to a familiar software environment to further boost productivity. With the
        consolidation capabilities provided by SAP BusinessObjects Consolidation, version for the Microsoft
        platform, you get support for:""")
    COMPLIANCE_CONTROL_MANAGEMENT_PROCESSES_RISKS_CONTROLS = dedent("""\
        The SAP® Process Control application automates compliance and control management processes to support expanding regulatory needs and business growth. Our software also aligns compliance and internal control activities with critical risk. By enabling accurate and timely assessment of process risks and related controls, finance and compliance decision makers can fully address compliance requirements and avoid duplicate effort.
        Key capabilities:
        • Documentation of organizations, processes, controls, risks, policies and regulations
        • Manual and automated control evaluations with issue identification and remediation
        • Automated control monitoring
        • Policy management
        • Dashboards and reporting
        4. Additional information (e.g. how to determinate the relevant metric)
        Please have a look at the following note for information on how to determine the number of users for this product: 2397260""")
    SAP_WEB_MANAGEMENT_PRODUCT_APPLICATION_CHANNEL = dedent("""\
        The® SAP Web Channel Experience Management (WCEM) application is the new Web channel solution
        offering from SAP. The application combines both business-to-business (B2B) and business-to-consumer
        (B2C) processes on one single platform that is easily configurable and extendible to meet our customers
        individual business needs. SAP Web Channel Experience Management supports the complete range of fully
        integrated Web channel processes, including e-marketing, e-commerce, and e-service. E-marketing includes
        support for loyalty management and demand generation and provides the ability for organizations to
        personalize content for their customer’s internet experiences. E-commerce enables rich selling processes on
        the Internet, including the ability for customers to browse and select products and services, shopping basket
        management, and streamlined checkout processes. E-service includes the ability for customers to perform
        service tasks online, such as appointment scheduling, complaint and return creation, and product
        registration. Customers can also perform service-related tasks, such as checking the status of an order,
        obtaining order-tracking information, account management, researching products, and resolving issues. The
        Web channel builder (WCB) tool is used by business users to more easily configure, preview, approve, and
        deploy Web applications without the need for IT involvement. The solution has been designed to help
        companies grow their online business as it evolves over time.
        As part of the runtime license for SAP Web Channel Experience Management, customers are able to use the
        master data management (MDM) product catalog powered by SAP NetWeaver® technology platform.
        Please note that this is not applicable for web channel enablement (WCE), as this solution leverages either
        the SAP Customer Relationship Management application or SAP ERP application product catalog only. The
        SAP NetWeaver Master Data Management component runtime license includes all tools to create and
        maintain product master data and the product catalog structure(s) (that is, data manager, import manager,
        MDM console).""")
    PUBLIC_SOLUTION_SECTOR_SAP_COMMERCE_GOVERNMENT = dedent("""\
        The public sector accelerator provides you with an accelerated path to deploying the SAP Hybris®
        Commerce solution in a public sector organization, such as government department, local council, municipal
        authority, or welfare agency. It is a ready-to-use omnichannel digital experience solution complete with
        working front-end templates and the business tools you need to create an exceptional citizen experience. It’s
        a starter solution based on the proven platform and architecture of SAP Hybris Commerce with a public
        sector–specific data model, best practice user interface design, and a focus on government service use
        cases.""")
    EXAMPLE_MANAGE_SERVICE_POSSIBLE_PRODUCT_BUNDLES = dedent("""\
        The subscriptions module enables you to provide subscription-based pricing models (for example, weekly,
        monthly, yearly) and lets end customers view and manage subscription orders. It allows you to manage
        different service-plan levels, standard terms of service, and renewal types. It is also possible to set up
        subscription-based promotions (for example, freemium, trial access, discounted bundled items). You can set
        up combinations of one-time, recurring, and per-usage charges and manage multiple price periods.
        Furthermore, the bundling module provides you with the opportunity to more easily create product or service
        bundles by adding physical products as well as digital offerings and services (for example, magazine
        packages, media packages, gaming bundles) to a certain bundle category, governed by a rule engine, in the
        product cockpit. This functionality makes it possible to provide guided selling and dynamic configuration
        through the storefront for packages and bundles and enables you to support rule-based discounts. The
        complexity of bundle management (that is, the many possible combinations of a product and a service) is
        reduced through templates and a comprehensive inheritance mechanism""")
    MANAGEMENT_SALES_SPECIALIZED_COMMERCE_FUNCTIONALITY_DESIGNED = dedent("""\
        This is specialized commerce functionality designed for B2B businesses, including account management,
        cost center and budget management, price management, sales reporting, reseller integration, credit
        management, and sales quotations""")
    COMMERCE_B2C_PRODUCTS_SPECIALIZED_FUNCTIONALITY_DESIGNED = dedent("""\
        This is specialized commerce functionality designed for B2C businesses. The SAP B2C commerce solution
        makes it easier for consumers to find, learn about, and purchase products. It unifies customer interactions
        and transactions across products, brands, geographies, and communications channels.""")
    MOBILE_MODULE_SUPPORTS_PROCESSES_RICH_PRODUCT = dedent("""\
        The mobile module supports all m-commerce processes, from rich product presentation over search and
        navigation to mobile payment and fulfillment. It is fully integrated into the SAP® hybris B2B Commerce
        solution to more easily integrate mobile as part of a holistic omni-channel strategy. It also supports barcode
        and near-field communication (NFC) integration. The module requires the mobile module.""")
    CACHING_HYBRIS_COMMERCE_MODULE_PROVIDES_INTEGRATED = dedent("""\
        The high-performance module provides integrated caching for your SAP® hybris B2B Commerce or SAP
        hybris B2C Commerce solution. It helps ensure high-speed performance by caching queries in multiple
        layers upstream from the database.""")
    SAP_PROCESS_NETWEAVER_ORCHESTRATION_BUSINESS_BUSINESS = """SAP NetWeaver® Process Orchestration software provides a user-friendly and flexible middleware platform to design, model, implement, execute, and monitor business processes by helping to ensure full connectivity to multiple, different business and technical systems and applications (SAP and non-SAP). SAP NetWeaver Process Orchestration offers three products under one umbrella: SAP NetWeaver Process Integration offering, SAP NetWeaver Business Process Management component, and SAP NetWeaver Business Rules Management component."""
    SUPPLY_PLANNING_PURCHASING_DISTRIBUTION_DECISIONS_NETWORK = """The supply network planning (SNP) functionality of the SAP® Advanced Planning and Optimization component integrates purchasing, manufacturing, distribution, and transportation so that comprehensive tactical planning and sourcing decisions can be simulated and implemented on the basis of a single, global consistent model. It uses advanced optimization techniques, based on constraints and penalties, to plan product flow along the supply chain. The result is optimal purchasing, production, and distribution decisions; reduced order fulfillment times and inventory levels; and improved customer service."""
    ELECTRONIC_INVOICES_INBOUND_ASSOCIATED_COMPANY_RECEIVING = """Inbound: Associated with a company receiving electronic invoices from suppliers related to purchase orders. The solution automates the receipt and processing of the those received electronic invoices, including the triggering of subsequent processes such as a Goods Receipt and Invoice Creation in the SAP ERP back-end system."""
    LOANS_RISK_TREASURY_CUSTOMERS_MANAGEMENT_APPLICATION = dedent("""\
        The treasury and risk option bundles key components for customers interested in treasury and risk functionalities:
        • SAP® Treasury and Risk Management application – This allows customer to run an integrated treasury management system out of the SAP ERP application. It allows customer to deal with various financial instruments, to optimize the debt and investment management and to monitor and mitigate financial risks.
        • Hedge management for interest rates – This offers a streamlined, integrated process for hedging interest rate risk. This specific enhancement was initially designed for the insurance industry but is required in many corporate cases as well.
        • SAP Loans Management application – This enables customers to manage both simply structured loans, such as consumer loans, and complex loans, such as mortgage loans. This solution is fully integrated in SAP Treasury and Risk Management, allowing customers to measure the effects of loan activities on their liquidity or interest rate risk directly. The bundle is limited to the use of 1,000 corporate loans.""")
    IDENTITY_MANAGEMENT_INTEGRATES_BUSINESS_PROCESSES_WITHIN = """This integrates identity management with the business processes within and beyond your enterprise. It uses identity federation to facilitate joint authentication and single sign-on solutions for a secure identity management solution across company boundaries."""
    SAP_SINGLE_IDENTITY_MANAGEMENT_ACROSS_MULTIPLE = """The SAP Identity Management component provides a central mechanism to securely and efficiently grant and manage user access in accordance with his or her current business roles across multiple systems and applications in a heterogeneous landscape. SAP NetWeaver Identity Management also supports related processes like password management, self-service, approvals workflow, centralized audit, and reporting as well as synchronization of identity data between heterogeneous systems. It offers virtual directory functionality (providing a single view of identity data from multiple sources, as if presented from a single directory server) and is integrated with the SAP BusinessObjects Access Control application. The support of single sign-on based on open standards enables process flows across companies."""
    CHECK_ATP_REQUESTED_CUSTOMER_GLOBAL_FUNCTIONALITY = """Global available-to-promise (ATP) functionality is used to carry out the so-called “available-to-promise” checks in the SAP® Advanced Planning and Optimization component. The ATP check – also known as the availability check – represents a supply network–wide search-and-match process that should help ensure that your company can provide the requested product at the requested time in the quantity requested by the customer. The ATP check can determine, using one or many of the so-called “check methods,” if a customer requirement can be confirmed or not based on current inventory balances, production schedules, and purchasing activities."""
    MANAGEMENT_PORTFOLIO_PORTFOLIO_PLANNING_PORTFOLIOS_PROJECTS = """The SAP® Portfolio and Project Management application gives high-level visibility over the entire project portfolio, portfolio analytics, and resources. Portfolio management involves five basic areas: strategic planning, resource and schedule planning, cost management and control, information transparency, and improved management oversight. This allows the alignment of portfolios with corporate objectives, including portfolios of projects, programs, and services within R & D, professional services, for capital investment projects, and IT"""
    ISSUES_TRIGGERED_QUALITY_ISSUE_MANAGEMENT_SAP = """The SAP® Quality Issue Management (SAP QIM) application is an on-premise solution for creating, processing, and monitoring quality-related issues and activities triggered by any event from multiple business scenarios – for example, internal or external complaints or issues during product development, manufacturing, or triggered by services. It can also be used to cover use cases beyond traditional quality management due to its generic and flexible nature."""
    DISCLOSURE_MANAGEMENT_APPLICATION_ENABLES_COLLABORATIVE_FLEXIBLE = """The SAP® Disclosure Management application enables a collaborative, flexible disclosure process across distributed teams and multiple data sources, to facilitate an auditable, compliant workflow. It reduces the time, risk, and cost associated with the production and approval of both financial and nonfinancial regulatory"""
    PRODUCT_APPLICATION_BATCH_BATCHES_EXTERNAL_GLOBAL = """The SAP® Global Batch Traceability application provides a solution to efficiently and transparently monitor your company-wide batch managed product supply chain across IT-system boundaries, including procured batches from external suppliers. The application thereby records complete product batch genealogies, from raw material to finished product batches, together with the respective internal and external distribution."""
    SAP_PLATFORM_TAX_BRAZIL_LEGAL_DATA = """The SAP® Tax Declaration Framework for Brazil application is a platform for tax management that facilitates the legal compliance and increases the productivity of a company’s tax and financial departments. It consists of a central tax repository on the SAP HANA® platform that centralizes fiscally relevant data from SAP and non-SAP ERP and legacy systems and a governance layer on the SAP NetWeaver® technology platform that allows audit, traceability, generation of legal obligations, analysis, and planning on that data. It interfaces to complementary applications by SAP partners. It includes enhancements in SAP ERP Central Component to improve overall quality of an end-to-end fiscal process in Brazil."""
    MANUFACTURING_PLANT_PROCESSES_SAP_APPLICATIONS_MII = """The SAP® Manufacturing Integration and Intelligence (SAP MII) application is an environment for creating composite applications within the manufacturing plant, specifically enabling multi-data-source analytics and transactions, manufacturing intelligence, and plant-to-enterprise integration. It drives plant-to-enterprise synchronization by linking enterprise resource planning (ERP) business processes to plant manufacturing processes and operations – giving production workers and plant management the ability to consume enterprise business processes in context to the shop floor. It enables applications that drive manufacturing excellence through performance management and continuous improvement initiatives supported by unique features. SAP MII has been designed to handle the unique requirements of plant applications, such as high volumes of time series data, multiple data stores, highly variable processes, hardware limitations, user interface simplification, andunique manufacturing graphical metaphors such as statistical process control (SPC). It is integration with SAP Business Suite software as well as with other ERP solutions."""
    SAP_MANUFACTURING_MII_PROCESSES_PLANT_APPLICATIONS = """The SAP® Manufacturing Integration and Intelligence (SAP MII) application enables development of composite applications for manufacturing – delivering manufacturing intelligence, multi-data-source analytics, and plant-to-enterprise integration. SAP MII drives manufacturing excellence through real-time performance management supporting continuous improvement initiatives across plants. It drives plant-to-enterprise synchronization by linking enterprise resource planning (ERP) business processes to plant manufacturing processes and operations – giving production workers and plant management the ability to post order confirmations, record scrap and waste, manage material movements, deliver inspection results, and trigger maintenance notifications. SAP MII was designed to handle the unique requirements of plant applications, such as high volumes of proprietary time series data, multiple data stores, highly variable processes, user interface simplification, andunique manufacturing analytics, including statistical process control (SPC). SAP MII integrates with SAP Business Suite software as well as third-party ERP solutions."""
    CASH_MANAGEMENT_CASH_MANAGEMENT_POWERED_SAP = """SAP® Cash Management powered by SAP HANA® enables group treasury or the cash department to manage cash and liquidity centrally. The major features include bank account management and cash management"""
    SAP_LANDSCAPE_VIRTUALIZATION_SOFTWARE_NETWEAVER_MGMT = dedent("""\
        SAP NetWeaver Landscape Virtualization Mgmt enterprise:
        SAP NetWeaver® Landscape Virtualization Management software is a platform to centrally manage technical SAP software landscape and tasks and de-risks transformation to virtualization.""")
    SAP_OPTION_NETWEAVER_LANDSCAPE_VIRTUALIZATION_MGMT = """SAP NetWeaver Landscape Virtualization Mgmt enterprise, copy/refresh option: This option automates SAP software system copy and refresh (from days to a few hours)."""
    SAP_APPLICATION_ACCESS_COMPLIANT_ACCESS_CONTROL = """The SAP® Access Control for SAP S/4HANA® application is optimized for and can be co-deployed on the same SAP NetWeaver® technology platform instance for SAP S/4HANA. With the application, you can move beyond manual processes for managing access risk. The application enables you to manage segregation of duties (SoD), critical and sensitive access, and super-user access effectively and efficiently. It automates the compliant provisioning of users, periodic user and role certifications, and the maintenance of compliant roles."""
    MANUFACTURING_WELL_EXTENDED_MANUFACTURING_APPLICATION_SUPPORTS = """The Extended Manufacturing application supports industry-specific manufacturing planning and scheduling and execution within and across different manufacturing locations. It may be used to plan against available capacity as well as provide simulation features that support investigation of various scenarios. It is integrated with exception management and enables tracking and monitoring of exceptions as well as reporting based on manufacturing performance."""
    PLANNING_DEMAND_DIFFERENT_DP_PROCESS_DEPARTMENTS = """Demand planning (DP) functionality is a powerful and flexible tool that supports the demand planning process in your company. User-specific planning layouts and interactive planning books enable you to integrate people from different departments – and even different companies – into the forecasting process. Using the DP library of statistical forecasting and advanced macro techniques, you can create forecasts based on demand history as well as any number of causal factors, carry out predefined and self-defined tests on forecast models and forecast results, and adopt a consensus-based approach to reconcile the demand plans of different departments."""
    SAP_MANAGEMENT_CASH_MANAGEMENT_BANK_COMMUNICATION = dedent("""\
        The SAP® Cash Management application, powered by the SAP HANA® platform, enables group treasury or
        the cash department to centrally manage cash and liquidity. The major features include bank account
        management and cash management as well cash operations and liquidity management. This solution is now
        bundled with the SAP Bank Communication Management application.
        SAP Bank Communication Management is used for optimized payment processing, including monitoring of
        outgoing and incoming payments, payment approvals, and status management, including monitoring of bank
        statements and increased compliance.
        SAP Process Orchestration technology is also included for the usage of corporate-to-bank connectivity, to
        bridge the communication between the SAP software landscape (ERP) and the external SWIFT network
        (bidirectional) (use is limited to SAP Bank Communication Management only).""")
    KNOWLEDGE_CONTENT_LEADING_ENTIRE_PERFORMANCE_SUPPORT = """SAP® Enable Now is SAP’s leading knowledge content management solution, supporting the entire extended workforce by providing fast and efficient production of any kind of enablement materials – formal and informal training and performance support – unleashing the full knowledge and productivity of all employees and increasing the potential ROI for the entire IT landscape. The author option is designed for dedicated authors and didactical experts. With its next-generation capabilities, it allows you to create multi-modal content in a redundancy-free content architecture, leading to low efforts for creation and maintenance of corporate knowledge assets. Author users will be able to use the full-blown authoring environment to create, edit, and distribute e-learning, documentation, and performance support contents."""
    CUSTOMER_DISPUTES_COLLECTIONS_SAP_AUTOMATED_INTEGRATED = dedent("""\
        SAP Receivables Management:
        This provides automated, integrated, and collaborative processes for lowering customer credit risk, accelerating the resolution of invoice disputes, and managing customer cash collections. As a result, finance operations teams decrease the amount of cash and effort tied up in disputes and collections, days sales outstanding, and bad debt write-offs. This is the SAP® Business Suite license.
        SAP S/4HANA Finance for receivables management:
        This enables automated, integrated, and collaborative processes for receivables management to better manage collections and disputes and lower customer credit risk.""")
    TAX_COMPLIANCE_APPLICATION_CONTROL_SYSTEM_AUTOMATICALLY = dedent("""\
        The SAP Tax Compliance application is a company-wide control system to automatically detect and correct
        wrong tax postings.""")
    EXTENDED_WAREHOUSE_MANAGEMENT_SIZE_WAREHOUSE = dedent("""\
       The SAP Extended Warehouse Management application offers you robust, flexible support for managing
        material flows in many types of warehousing operations, increasing efficiency and service levels.""")
    TheSAPCommodityRiskManagementapplication= dedent("""\
    The SAP Commodity Risk Management application includes strategies and operational financial instruments to mitigate financial risks resulting from commodities and their changing market prices. It covers commodity exposure management, risk assessment, commodity paper trading, and hedging, including integration into accounting, helping to ensure compliance to regulatory standards, mark-to-market reporting, and risk analysis, such as value at risk and net present value calculation""")
    POINTS_BUFFERS_PLANNING_DEMAND_DRIVEN_DDMRP = dedent("""\
        SAP S4HANA for extended planning provides advanced planning capabilities above and beyond standard
        material requirements planning (MRP) functionality. The key component available is the Demand Driven
        Replenishment (DDR) capability, which supports the Demand Driven MRP (DDMRP) methodology as
        promoted by the Demand Driven Institute.
        Using this solution, companies can execute the 5-step DDMRP methodology:
        Use the product classification analytics of SAP S4HANA to best determine which materials and locations
        should be configured as 'decoupling points,' where stock buffers are positioned to provide a responsive
        supply chain replenishment model
        Determine the correct sizes of the buffers at the decoupling points based on demand, variability, and lead
        time
        Dynamically resize buffers based on actual demand and lead times, and allow manual adjustment factor
        corrections
        Automatically generate replenishment orders at the decoupling points based on the DDMRP 'net flow'
        equation, and propagate dependent demand upstream to the next decoupling points
        Prioritize replenishment orders according to the buffer penetration priorities of the target buffers, and
        provide monitoring and alerting services to assure order execution""")
    SAPCommercialProjectManagementOptionforWorkspacesRev = dedent("""\
    The SAP Commercial Project Management application, option for cost and revenue planning, allows
    planning and forecasting of quantities, costs, and revenues along the complete project lifecycle.""")
    SAPCommercialProjectManagementOptionforIssueandChangeManagementRev = dedent("""\
    The SAP Commercial Project Management application, option for issue and change management, allows
    managing and tracking project issues and change requests.""")
    SAPCommercialProjectManagementOptionforWorkspacesExp = dedent("""\
    The SAP Commercial Project Management for SAP S4HANA application, option for workspaces,
    provides a work environment for project-related roles like project managers or engagement managers with
    an integrated view across systems and applications.""")
    SAPCommercialProjectManagementOptionforCostandRevenuePlanningExp = dedent("""\
    The SAP Commercial Project Management for SAP S4HANA application, option for cost and revenue
    planning, allows planning and forecasting of quantities, costs, and revenues along the complete project
    lifecycle.""")
    SAPCommercialProjectManagementOptionforIssueandChangeManagementExp = dedent("""\
    The SAP Commercial Project Management for SAP S4HANA application, option for issue and change
    management, allows managing and tracking project issues and change requests.""")
    SAPCommercialProjectManagementMasterProjects = dedent("""\
    In the CA-CPD component for SAP Commercial Project Management 1.1, the number of master projects created within a specified period of time is measured.""")
    SAPIncentivesandPaybacksbyVistex = dedent("""\
    SAP® Incentive Administration by Vistex helps manage, track, and analyze your incentive programs, rebates, and royalties.
    SAP® Paybacks and Chargebacks by Vistex provides End-to-end management of agreements, contracts and pricing for all your claim processes – from initiation to validation, settlement and analysis.
    Products covered under this measurement are: SAP Incentives Administration by Vistex
     SAP Paybacks and Chargebacks by Vistex
     SAP Promotions and Agreements by Vistex
    SAP Incentives Administration by Vistex
    SAP Paybacks and Chargebacks by Vistex
    Vistex Chargebacks/Billbacks
    Vistex Sales Commission/Incentive Comp by Vistex
    Vistex Incentive & Payback Solution
    SAP Promotions and Agreements by Vistex""")
    SAPIncentivesandPaybacksVistexPricing = dedent("""\
    SAP® Data Maintenance Pricing by Vistex helps manage complex pricing challenges with ease and
    reliability – covering everything from agreement initiation to analytics for buy- and sell-side pricing.
    The licensed product SAP Con. Record Mgmt. by Vistex is also covered under this measurement.""")
    SAPDataMaintenanceforERPbyVistexResources = dedent("""\
    SAP Data Maintenance Resources by Vistex streamlines the maintenance of material, customer, and
    vendor master data.""")
    ExtendedWarehouseManagement = dedent("""\
    The SAP Extended Warehouse Management application offers you robust, flexible support for managing
    material flows in many types of warehousing operations, increasing efficiency and service levels.""")
    SAPBANKINGBANKANALYZER = dedent("""\
    All financial transactions, business transactions and imported subledger documents are counted according to
    the following requirements:
    Requirements
    • Financial Transaction
    o status unequal to ‘Archived’
    o value date is before or equal to the system measurement date
    • Financial Instruments
    o status unequal to ‘Archived’
    o value date is before or equal to the system measurement date
    • Business Transactions
    o relate to financial instruments or financial transactions
    o have not been archived
    o value date is within the last 12 months before or equal to the system measurement date
    • Imported Subledger Documents
    o have not been archived
    o creation date is within the last 12 months before or equal to the system measurement date
    • Financial Positions
    o Financial position type = P (Primary) or C (Common) or A (Aggregated Account)
    Results
    1. SAP Credit Risk Management for Banking
    • ID1742 = sum of Financial Transactions and Financial Instruments
    2. SAP Accounting for Financial Instruments for Banking - Contracts
    • ID 1740 = Financial Transactions
    3. SAP Accounting for Financial Instruments for Banking – Transactions
    • ID 1741 = Business Transactions
    • ID 1744 = Imported Subledger Documents
    4. SAP Financial Database for Banking
    • ID 1743 = sum of Financial Transactions and Financial Instruments (FDB)
    5. SAP Funds Transfer Pricing and Standard Costing for Banking
    • ID 1745 = Financial Positions""")
    SAPS4HANAERPforFinancialProductsSubledgerBankingOptionMeasurement = dedent("""\
    The option for the banking industry is a comprehensive multi-GAAP and multi-entity application for financial
    instruments. The solution provides a central hub to manage data between operational and finance systems,
    streamlining accounting flows and supporting increased transparency and control.""")
    SAPS4HANAManufacturingforProductionEngineeringOperations = dedent("""\
    Manufacturing for production engineering and operations provides you with the features you require to define
    the production process in more detail, to provide more detailed instructions for your production operators, to
    verify that the production process has been executed properly, and to record production progress data. It
    provides features that address the needs of the following roles:
    • Production engineer
    • Production operator
    • Production process specialist
    • Production supervisor
    • Quality engineer""")
    SAPS4HANASupplyChainforExtendedWarehouseManagementMeasurement = dedent("""\
    The SAP® Extended Warehouse Management in SAP S/4HANA application offers you robust, flexible
    support for managing material flows in many types of warehousing operations, helping increase efficiency
    and service levels.""")
    SAPDOCUMENTCOMPLIANCE = dedent("""\
    Measurement of usage of SAP Document Compliance, on-premise edition based on the number of
    documents that are processed by the framework in the last complete calendar year.""")
    EMPTY_KEY = """ """
