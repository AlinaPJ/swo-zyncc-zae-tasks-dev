# %%
from inventory.entitlements import Db
from inventory.licenses import License
from inventory.products import ProductName
from licensing.quantifiers import Quantifier

QUANTIFICATIONS = [
    *[
        {
            'name': f'Oracle - {name.value} - {edition}',
            'filters': {
                'publisher': 'oracle',
                'name': name.value,
                'edition': edition,
            },
            'quantifier': quantifier.name,
        }
        for name, edition, quantifier in [
            (ProductName.DATABASE, 'standard', Quantifier.PROC_SE),
            (ProductName.DATABASE, 'standard 1', Quantifier.PROC_SE_12),
            (ProductName.DATABASE, 'standard 2', Quantifier.PROC_SE_12),
            (ProductName.DATABASE, 'enterprise', Quantifier.PROC),
            (ProductName.DATABASE, 'enterprise extreme performance', Quantifier.PROC),
        ]
    ],
    *[
        {
            'name': f'Oracle - {name.value} option / management pack',
            'filters': {
                'publisher': 'oracle',
                'name': name.value,
            },
            'quantifier': Quantifier.PROC.name,
        }
        for name in [
            ProductName.ORACLE_DB_OPTION_ACTIVE_DATA_GUARD,
            ProductName.ORACLE_DB_OPTION_ADVANCED_ANALYTICS,
            ProductName.ORACLE_DB_OPTION_ADVANCED_COMPRESSION,
            ProductName.ORACLE_DB_OPTION_ADVANCED_SECURITY,
            ProductName.ORACLE_DB_OPTION_AUDIT_VAULT,
            ProductName.ORACLE_DB_OPTION_DATABASE_IN_MEMORY,
            ProductName.ORACLE_DB_OPTION_DATABASE_VAULT,
            ProductName.ORACLE_DB_OPTION_LABEL_SECURITY,
            ProductName.ORACLE_DB_OPTION_MULTITENANT,
            ProductName.ORACLE_DB_OPTION_PARTITIONING,
            ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_CLUSTERS,
            ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_TESTING,
            ProductName.ORACLE_EM_PACK_CHANGE_MANAGEMENT,
            ProductName.ORACLE_EM_PACK_CLOUD_MANAGEMENT,
            ProductName.ORACLE_EM_PACK_CONFIG_MANAGEMENT,
            ProductName.ORACLE_EM_PACK_DATA_MASKING_SUBSETTING,
            ProductName.ORACLE_EM_PACK_DIAGNOSTICS,
            ProductName.ORACLE_EM_PACK_LIFECYCLE_MANAGEMENT,
            ProductName.ORACLE_EM_PACK_PROVISIONING,
            ProductName.ORACLE_EM_PACK_TEST_DATA_MANAGEMENT,
            ProductName.ORACLE_EM_PACK_TUNING,
        ]
    ],
    *[
        {
            'name': f'Oracle Middleware licensed by Processor - {license.full_name}',
            'filters': {
                'publisher': 'oracle',
                'name': license.full_name,
                'edition': license.edition,
            },
            'quantifier': Quantifier.PROC.name,
        }
        for license in [
            # Oracle Application Servers
            License.API_G,
            License.BPEL_PM,
            License.COH_EE,
            License.COH_GE,
            License.EP,
            License.ER,
            License.FORM,
            License.GFS,
            License.IAS_EE,
            License.MFT,
            License.OFR,
            License.OSA,
            License.REP,
            License.SOA_NOM,
            License.SR,
            License.TADF,
            License.UBPM_NOM,
            License.WBL_EE,
            License.WBL_I,
            License.WBL_ST,
            License.WT,
            # WebLogic Suite Options
            License.BPEL_PMO,
            License.OSB,
            License.SOA,
            License.UBPM,
            License.WBL_COH_GE,
            # Application Server Enterprise Management
            License.COH_MGMT,
            License.CLOUD_MGMT_4FMW,
            License.GG_MGMT,
            License.ODI_MGMT,
            License.SOA_MGMT_EE,
            License.WBL_MGMT_EE,
            # Application ADAPTERS
            License.AA_SIEBEL,
            License.AA_JDE,
            License.AA_PSFT,
            License.AA_SAP,
            License.AA_4DDATA_INTEGRATION,
            License.AA_4WB,
            License.B2B_EDI_ADAPTER,
            License.B2B_ROSETTANET_ADAPTER,
            License.B2B_EBXML_ADAPTER,
            License.CDC_ADAPTERS,
            License.CLOUD_ADAPTER,
            License.EBS_ADAPTER,
            License.GG_ADAPTERS,
            License.IA_JDEW,
            License.IA_SAP_R3,
            License.IA_SIEBEL,
            License.MAINFRAME_TPMONITOR_ADAPTERS,
            # Data Integration Technology
            License.DSI,
            License.EDQ_AV,
            License.EDQ_AD,
            License.EDQ_BP,
            License.EDQ_P,
            License.EDQ_RTP,
            License.GG_ME,
            License.GG_NO,
            License.GG_ST,
            License.GG_TRS,
            License.GG_VE,
            License.ODI_EE,
            License.ODI_ST,
            License.OEMM,
            License.WBE_ETL,
            # Tuxedo and ADAPTERS
            License.MQ,
            License.TSAM_PLUS,
            License.TUX,
            License.TUX_ARW,
            License.TUX_B,
            License.TUX_CICS,
            License.TUX_IMS,
            License.TUX_J,
            License.TUX_JCA,
            License.TUX_MQ,
            License.TUX_SALT,
            License.TUX_SNA,
            License.TUX_TCP,
            # Application Integration Architecture
            License.AIA_FP,
            # Oracle Business Intelligence Technology
            License.ESSBASE_PLUS,
            License.OAS,
            License.OAS_P,
            License.OAS_SA,
            License.OBI_DA,
            License.OBI_EE,
            License.OBI_FS,
            License.OBI_M,
            License.OBI_MGMT,
            License.OBI_P,
            License.OBI_SA,
            License.OBI_SSM,
            License.OBI_STEE_PLUS,
            License.OBI_ST_FOUNDATION,
            License.ODI_4OBI,
            License.OMM_4OBI,
            License.RTD,
            # WebCenter Products
            License.WBC_AF,
            License.WBC_APP_ADAPTER,
            License.WBC_C,
            License.WBC_CA,
            License.WBC_DC,
            License.WBC_EC,
            License.WBC_FR,
            License.WBC_I,
            License.WBC_MGMT,
            License.WBC_P,
            License.WBC_RTC,
            License.WBC_S,
            License.WBC_SSS,
            License.WBC_ST_PLUS,
            License.WBC_S_Mobile,
            License.WBC_S_Mobility,
            License.WBC_UCM,
            # Identity Management Products
            License.AM,
            License.AMSP,
            License.DSP,
            License.EISS,
            License.ES,
            License.ESSM,
            License.ESSOSP,
            License.IAMS,
            License.IAMSP,
            License.IDM_MGMT_PLUS,
            License.IF,
            License.IGS,
            License.IM,
            License.IMC,
            License.MSS,
            # Tools
            License.PROGRAMMER,
            License.IDS,
            # Application Specific Technology
            License.APP_MGMT_4FA,
            License.BPEL_PMO_4OA,
            License.COH_EE_4OA,
            License.GG_4OA,
            License.IAMSP_4OA,
            License.OAS_4OA,
            License.OAS_P_4OA,
            License.ODI_EE_4OA,
            License.SOA_4OA,
            License.UBPM_4OA,
            License.WBC_I_4OA,
            License.WBC_P_4OA,
            License.WBL_ST_4OA,
            # Application Testing
            License.OATS,
            # Java Products
            License.JAVA_SE_S,
            License.JAVA_SE_A,
            License.JAVA_SE_ST,
        ]
    ],
    {
        'name': f'Informatica licensed by Processor - {License.INFORMATICA.full_name}',
        'filters': {
            'publisher': 'informatica',
            'name': License.INFORMATICA.full_name,
            'edition': License.INFORMATICA.edition,
        },
        'quantifier': Quantifier.PROC.name,
    },
    *[
        {
            'name': f'Oracle Middleware licensed by SE Processor - {license.full_name}',
            'filters': {
                'publisher': 'oracle',
                'name': license.full_name,
                'edition': license.edition,
            },
            'quantifier': Quantifier.PROC_SE.name,
        }
        for license in [
            # Oracle Application Servers
            License.BPM_SE,
            License.COH_SE,
            License.IAS_SE,
            License.IAS_SE1,
            License.WBL_SE,
            # Oracle Business Intelligence Technology
            License.OAS_SE1,
            License.OBI_SE,
            License.OBI_SE1,
        ]
    ],
    *[
        {
            'name': f'Oracle licensed by NUP - {name}',
            'filters': {
                'publisher': 'oracle',
                'name': name,
                'edition': edition,
            },
            'quantifier': Quantifier.NUP_ASSUMED_USAGE.name,
        }
        for name, edition in [
            # Java Products
            (License.JAVA_SE_DS.full_name, License.JAVA_SE_DS.edition),
            # Personal Edition DB
            (ProductName.DATABASE.value, 'personal'),
        ]
    ],
    *[
        {
            'name': f'Oracle licensed by NUP per Server and Client - {name}',
            'filters': {
                'publisher': 'oracle',
                'name': name,
                'edition': edition,
            },
            'quantifier': quantifier.name,
        }
        for name, edition, quantifier in [
            # Oracle Database
            (ProductName.DATABASE.value, 'enterprise extreme performance', Quantifier.NUP_CLIENT_5),
            (ProductName.DATABASE.value, 'standard 1', Quantifier.NUP_CLIENT_5),
            (ProductName.DATABASE.value, 'standard 2', Quantifier.NUP_SERVER_10),
            (ProductName.DATABASE.value, 'standard', Quantifier.NUP_CLIENT_5),
            # Oracle Application Servers
            (License.IAS_SE.full_name, License.IAS_SE.edition, Quantifier.NUP_CLIENT_5),
            (License.IAS_SE1.full_name, License.IAS_SE1.edition, Quantifier.NUP_CLIENT_5),
            # Oracle Business Intelligence Technology
            (License.OAS.full_name, License.OAS.edition, Quantifier.NUP_CLIENT_20),
            (License.OAS_4OA.full_name, License.OAS_4OA.edition, Quantifier.NUP_CLIENT_25),
            (License.OBI_MGMT.full_name, License.OBI_MGMT.edition, Quantifier.NUP_CLIENT_25),
            (License.OBI_ST_FOUNDATION.full_name, License.OBI_ST_FOUNDATION.edition, Quantifier.NUP_CLIENT_20),
            (License.ODI_4OBI.full_name, License.ODI_4OBI.edition, Quantifier.NUP_CLIENT_20),
            # Other Products
            (Db.AUDIT_VAULT_AND_DATABASE_FIREWALL.product_name, None, Quantifier.NUP_CLIENT_25),
        ]
    ],
    {
        'name': f'Informatica licensed by NUP per Server and Client - {License.INFORMATICA.full_name}',
        'filters': {
            'publisher': 'informatica',
            'name': License.INFORMATICA.full_name,
            'edition': License.INFORMATICA.edition,
        },
        'quantifier': Quantifier.NUP_CLIENT_20.name,
    },
    *[
        {
            'name': f'Oracle licensed by 10 NUP per Processor - {name}',
            'filters': {
                'publisher': 'oracle',
                'name': name,
                'edition': edition,
            },
            'quantifier': quantifier.name,
        }
        for name, edition, quantifier in [
            # Application Server Products
            (License.BPEL_PM.full_name, License.BPEL_PM.edition, Quantifier.NUP_PROC_10),
            (License.COH_EE.full_name, License.COH_EE.edition, Quantifier.NUP_PROC_10),
            (License.COH_GE.full_name, License.COH_GE.edition, Quantifier.NUP_PROC_10),
            (License.GFS.full_name, License.GFS.edition, Quantifier.NUP_PROC_10),
            (License.IAS_EE.full_name, License.IAS_EE.edition, Quantifier.NUP_PROC_10),
            (License.MFT.full_name, License.MFT.edition, Quantifier.NUP_PROC_10),
            (License.OFR.full_name, License.OFR.edition, Quantifier.NUP_PROC_10),
            (License.OSA.full_name, License.OSA.edition, Quantifier.NUP_PROC_10),
            (License.SOA_NOM.full_name, License.SOA_NOM.edition, Quantifier.NUP_PROC_10),
            (License.TADF.full_name, License.TADF.edition, Quantifier.NUP_PROC_10),
            (License.UBPM_NOM.full_name, License.UBPM_NOM.edition, Quantifier.NUP_PROC_10),
            (License.WBL_SE.full_name, License.WBL_SE.edition, Quantifier.NUP_PROC_10_SE),
            (License.WBL_EE.full_name, License.WBL_EE.edition, Quantifier.NUP_PROC_10),
            (License.WBL_ST.full_name, License.WBL_ST.edition, Quantifier.NUP_PROC_10),
            (License.WT.full_name, License.WT.edition, Quantifier.NUP_PROC_10),
            (License.WBL_ST_4OA.full_name, License.WBL_ST_4OA.edition, Quantifier.NUP_PROC_10),
            (License.COH_EE_4OA.full_name, License.COH_EE_4OA.edition, Quantifier.NUP_PROC_10),
            (License.WBC_I_4OA.full_name, License.WBC_I_4OA.edition, Quantifier.NUP_PROC_10),
            # Fusion Middleware Adapters
            (License.AA_JDE.full_name, License.AA_JDE.edition, Quantifier.NUP_PROC_10),
            (License.AA_PSFT.full_name, License.AA_PSFT.edition, Quantifier.NUP_PROC_10),
            (License.AA_SAP.full_name, License.AA_SAP.edition, Quantifier.NUP_PROC_10),
            (License.AA_SIEBEL.full_name, License.AA_SIEBEL.edition, Quantifier.NUP_PROC_10),
            (License.B2B_EBXML_ADAPTER.full_name, License.B2B_EBXML_ADAPTER.edition, Quantifier.NUP_PROC_10),
            (License.B2B_EDI_ADAPTER.full_name, License.B2B_EDI_ADAPTER.edition, Quantifier.NUP_PROC_10),
            (License.B2B_ROSETTANET_ADAPTER.full_name, License.B2B_ROSETTANET_ADAPTER.edition, Quantifier.NUP_PROC_10),
            (License.CLOUD_ADAPTER.full_name, License.CLOUD_ADAPTER.edition, Quantifier.NUP_PROC_10),
            (License.EBS_ADAPTER.full_name, License.EBS_ADAPTER.edition, Quantifier.NUP_PROC_10),
            # Tuxedo and Adapters
            (License.TUX.full_name, License.TUX.edition, Quantifier.NUP_PROC_10),
            # WebCenter Products
            (License.WBC_C.full_name, License.WBC_C.edition, Quantifier.NUP_PROC_10),
            (License.WBC_CA.full_name, License.WBC_CA.edition, Quantifier.NUP_PROC_10),
            (License.WBC_EC.full_name, License.WBC_EC.edition, Quantifier.NUP_PROC_10),
            (License.WBC_FR.full_name, License.WBC_FR.edition, Quantifier.NUP_PROC_10),
            (License.WBC_I.full_name, License.WBC_I.edition, Quantifier.NUP_PROC_10),
            (License.WBC_P.full_name, License.WBC_P.edition, Quantifier.NUP_PROC_10),
            (License.WBC_RTC.full_name, License.WBC_RTC.edition, Quantifier.NUP_PROC_10),
            (License.WBC_S.full_name, License.WBC_S.edition, Quantifier.NUP_PROC_10),
            (License.WBC_SSS.full_name, License.WBC_SSS.edition, Quantifier.NUP_PROC_10),
            (License.WBC_ST_PLUS.full_name, License.WBC_ST_PLUS.edition, Quantifier.NUP_PROC_10),
            (License.WBC_S_Mobile.full_name, License.WBC_S_Mobile.edition, Quantifier.NUP_PROC_10),
            (License.WBC_UCM.full_name, License.WBC_UCM.edition, Quantifier.NUP_PROC_10),
            # Identity Management Products
            (License.ES.full_name, License.ES.edition, Quantifier.NUP_PROC_10),
            (License.ESSM.full_name, License.ESSM.edition, Quantifier.NUP_PROC_10),
            (License.AMSP.full_name, License.AMSP.edition, Quantifier.NUP_PROC_10),
            (License.IGS.full_name, License.IGS.edition, Quantifier.NUP_PROC_10),
        ]
    ],
    *[
        {
            'name': f'Oracle licensed by 25 NUP per Processor - {name}',
            'filters': {
                'publisher': 'oracle',
                'name': name,
                'edition': edition,
            },
            'quantifier': quantifier.name,
        }
        for name, edition, quantifier in [
            # Oracle Database
            (License.NOSQL_EE.full_name, License.NOSQL_EE.edition, Quantifier.NUP_PROC_25),
            (License.TT.full_name, License.TT.edition, Quantifier.NUP_PROC_25),
            (ProductName.DATABASE.value, 'enterprise', Quantifier.NUP_PROC_25),
            # Data Integration Technology
            (License.GG_BIGDATA.full_name, License.GG_BIGDATA.edition, Quantifier.NUP_PROC_25),
            (License.GG_FS.full_name, License.GG_FS.edition, Quantifier.NUP_PROC_25),
            (License.GG_ME.full_name, License.GG_ME.edition, Quantifier.NUP_PROC_25),
            (License.GG_NO.full_name, License.GG_NO.edition, Quantifier.NUP_PROC_25),
            (License.GG_ST.full_name, License.GG_ST.edition, Quantifier.NUP_PROC_25),
            (License.GG_TRS.full_name, License.GG_TRS.edition, Quantifier.NUP_PROC_25),
            (License.GG_VE.full_name, License.GG_VE.edition, Quantifier.NUP_PROC_25),
            (License.ODI_EE.full_name, License.ODI_EE.edition, Quantifier.NUP_PROC_25),
            # Application ADAPTERS
            (
                License.AA_4DDATA_INTEGRATION.full_name,
                License.AA_4DDATA_INTEGRATION.edition,
                Quantifier.NUP_PROC_25,
            ),
            # Enterprise Edition Options
            (ProductName.ORACLE_DB_OPTION_ACTIVE_DATA_GUARD.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_ADVANCED_COMPRESSION.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_ADVANCED_SECURITY.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_DATABASE_IN_MEMORY.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_DATABASE_VAULT.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_LABEL_SECURITY.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_MULTITENANT.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_PARTITIONING.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_CLUSTERS.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_DB_OPTION_REAL_APPLICATION_TESTING.value, None, Quantifier.NUP_PROC_25),
            # Database Enterprise Management
            (ProductName.ORACLE_EM_PACK_CLOUD_MANAGEMENT.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_EM_PACK_DATA_MASKING_SUBSETTING.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_EM_PACK_DIAGNOSTICS.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_EM_PACK_LIFECYCLE_MANAGEMENT.value, None, Quantifier.NUP_PROC_25),
            (ProductName.ORACLE_EM_PACK_TUNING.value, None, Quantifier.NUP_PROC_25),
            # TimesTen
            (Db.TIMESTEN_APPLICATION_TIER_DATABASE_CACHE.product_name, None, Quantifier.NUP_PROC_25),
            # Rdb Products
            (Db.CODASYL_DBMS.product_name, None, Quantifier.NUP_PROC_25),
            (Db.RDB_ENTERPRISE_EDITION.product_name, None, Quantifier.NUP_PROC_25),
        ]
    ],
]

QUANTIFICATIONS_INDIVIDUALS = [
    *[
        {
            'name': f'SAP - {name.value}',
            'filters': {
                'publisher': 'sap',
                'name': name.value,
            },
            'quantifier': Quantifier.INDIVIDUALS.name,
        }
        for name in [
            ProductName.SAP_53,
            ProductName.SAP_54,
            ProductName.SAP_56,
            ProductName.SAP_FD,
            ProductName.SAP_FN,
            ProductName.SAP_FO,
            ProductName.SAP_FX,
        ]
    ],
    *[
        {
            'name': f'EBS - {name.value}',
            'filters': {
                'publisher': 'ebs',
                'name': name.value,
            },
            'quantifier': Quantifier.INDIVIDUALS.name,
        }
        for name in [
            ProductName.ADVANCED_SUPPLY_CHAIN_PLANNING_COST,
            ProductName.CUSTOM_MODULE_APPLICATION_USER,
            ProductName.DEMAND_PLANNING,
            ProductName.DISCRETE_MANUFACTURING_APPLICATION_READ_ONLY_USER,
            ProductName.DISCRETE_MANUFACTURING_APPLICATION_USER,
            ProductName.FINANCIALS_APPLICATION_READ_ONLY_USER,
            ProductName.FINANCIALS_APPLICATION_USER,
            ProductName.HUMAN_RESOURCES_ENTERPRISE_EMPLOYEE,
            ProductName.INTERNET_EXPENSES_EXPENSE_REPORTS,
            ProductName.INVENTORY_MANAGEMENT_APPLICATION_USER,
            ProductName.IPROCUREMENT_APPLICATION_USER,
            ProductName.IRECRUITMENT_ENTERPRISE_EMPLOYEE,
            ProductName.ISUPPLIER_PORTAL_APPLICATION_USER,
            ProductName.ISUPPLIER_PORTAL_EXTERNAL_USAGE_APPLICATION_USER,
            ProductName.LEARNING_MANAGEMENT_ENTERPRISE_TRAINEE,
            ProductName.ORDER_MANAGEMENT_APPLICATION_USER,
            ProductName.PAYROLL_ENTERPRISE_EMPLOYEE,
            ProductName.PROCUREMENT_CONTRACTS_APPLICATION_USER,
            ProductName.PROJECT_BILLING_APPLICATION_USER,
            ProductName.PROJECT_COSTING_APPLICATION_USER,
            ProductName.PURCHASING_APPLICATION_READ_ONLY_USER,
            ProductName.PURCHASING_APPLICATION_USER,
            ProductName.SELF_SERVICE_HR_ENTERPRISE_EMPLOYEE,
            ProductName.SOURCING_APPLICATION_USER,
            ProductName.SOURCING_EXTERNAL_USAGE_APPLICATION_USER,
            ProductName.SUCCESSION_PLANNING_ENTERPRISE_EMPLOYEE,
            ProductName.TIME_AND_LABOR_ENTERPRISE_EMPLOYEE,
        ]
    ],
]
