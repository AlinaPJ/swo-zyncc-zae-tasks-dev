from zae_data_models.infrastructure import SoftwareComponentType

# General Oracle Publisher and Type
ORACLE_APPLICATION = {'publisher': 'oracle', 'type': SoftwareComponentType.APPLICATION}
ORACLE_DATABASE = {'publisher': 'oracle', 'type': SoftwareComponentType.DATABASE}
ORACLE_MIDDLEWARE = {'publisher': 'oracle', 'type': SoftwareComponentType.MIDDLEWARE}
ORACLE_OTHER = {'publisher': 'oracle', 'type': SoftwareComponentType.OTHER}

# Oracle Middleware and Apps Components
WEBLOGIC_SERVER = {**ORACLE_MIDDLEWARE, 'name': 'weblogic server'}
WEBLOGIC_SERVER_OUI_BEA = {**ORACLE_MIDDLEWARE, 'name': 'weblogic server unspecified (oui & bea)'}
ENTERPRISE_MANAGER_AGENT = {**ORACLE_APPLICATION, 'name': 'enterprise manager agent'}

# Java Components with unknown publisher/distribution
GENERIC_JAVA_PLATFORM = {'name': 'java platform', 'type': SoftwareComponentType.MIDDLEWARE, 'edition': 'standard'}
GENERIC_JAVA_VM = {'name': 'java virtual machine', 'type': SoftwareComponentType.MIDDLEWARE, 'edition': 'standard'}
GENERIC_JDK = {'name': 'java development kit', 'type': SoftwareComponentType.MIDDLEWARE, 'edition': 'standard'}
GENERIC_JRE = {'name': 'java runtime environment', 'type': SoftwareComponentType.MIDDLEWARE, 'edition': 'standard'}
GENERIC_OPENJDK = {'name': 'open java development kit', 'type': SoftwareComponentType.MIDDLEWARE, 'edition': 'standard'}
GENERIC_JMC = {'name': 'java mission control', 'type': SoftwareComponentType.MIDDLEWARE}

# Oracle Java Components
ORACLE_JAVA_PLATFORM = {**ORACLE_MIDDLEWARE, 'name': 'java platform', 'edition': 'standard'}
ORACLE_JAVA_PLATFORM_PUBLIC = {**ORACLE_MIDDLEWARE, 'name': 'java platform (public)', 'edition': 'standard'}
ORACLE_JAVA_VM = {**ORACLE_MIDDLEWARE, 'name': 'java virtual machine', 'edition': 'standard'}
ORACLE_JDK = {**ORACLE_MIDDLEWARE, 'name': 'java development kit', 'edition': 'standard'}
ORACLE_JDK_PUBLIC = {**ORACLE_MIDDLEWARE, 'name': 'java development kit (public)', 'edition': 'standard'}
ORACLE_JFR = {**ORACLE_MIDDLEWARE, 'name': 'java flight recorder'}
ORACLE_JMC = {**ORACLE_MIDDLEWARE, 'name': 'java mission control'}
ORACLE_JRE = {**ORACLE_MIDDLEWARE, 'name': 'java runtime environment', 'edition': 'standard'}
ORACLE_JRE_PUBLIC = {**ORACLE_MIDDLEWARE, 'name': 'java runtime environment (public)', 'edition': 'standard'}
ORACLE_JROCKIT_JDK = {**ORACLE_MIDDLEWARE, 'name': 'jrockit java development kit'}
ORACLE_JROCKIT_JMC = {**ORACLE_MIDDLEWARE, 'name': 'jrockit java mission control'}
ORACLE_JROCKIT_JRE = {**ORACLE_MIDDLEWARE, 'name': 'jrockit java runtime environment'}
ORACLE_OPENJDK = {**ORACLE_MIDDLEWARE, 'name': 'open java development kit', 'edition': 'standard'}
SUN_JAVA_PLATFORM = {'publisher': 'sun', 'name': 'java platform', 'edition': 'standard', 'type': SoftwareComponentType.MIDDLEWARE}
SUN_JAVA_PLATFORM_PUBLIC = {'publisher': 'sun', 'name': 'java platform (public)', 'edition': 'standard', 'type': SoftwareComponentType.MIDDLEWARE}
SUN_JDK = {'publisher': 'sun', 'name': 'java development kit', 'edition': 'standard', 'type': SoftwareComponentType.MIDDLEWARE}
SUN_JRE = {'publisher': 'sun', 'name': 'java runtime environment', 'edition': 'standard', 'type': SoftwareComponentType.MIDDLEWARE}

# Components from other publishers
AMDOCS_APPLICATION = {'publisher': 'amdocs', 'type': SoftwareComponentType.APPLICATION}
IBM_APPLICATION = {'publisher': 'ibm', 'type': SoftwareComponentType.APPLICATION}
IBM_DATABASE = {'publisher': 'ibm', 'type': SoftwareComponentType.DATABASE}
IBM_MIDDLEWARE = {'publisher': 'ibm', 'type': SoftwareComponentType.MIDDLEWARE}
IBM_OTHER = {'publisher': 'ibm', 'type': SoftwareComponentType.OTHER}
SAP_APPLICATION = {'publisher': 'sap', 'type': SoftwareComponentType.APPLICATION}
SAP_MIDDLEWARE = {'publisher': 'sap', 'type': SoftwareComponentType.MIDDLEWARE}

# Microsoft SQL Server Components
MICROSOFT_DATABASE = {'publisher': 'microsoft', 'type': SoftwareComponentType.DATABASE}
SQL_SERVER = {**MICROSOFT_DATABASE, 'name': 'sql server'}
SQL_SERVER_ANALYSIS_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server analysis services'}
SQL_SERVER_DATA_QUALITY_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server data quality services'}
SQL_SERVER_DATABASE_ENGINE_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server database engine services'}
SQL_SERVER_INTEGRATION_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server integration services'}
SQL_SERVER_MASTER_DATA_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server master data services'}
SQL_SERVER_REPORTING_SERVICES = {**MICROSOFT_DATABASE, 'name': 'sql server reporting services'}
