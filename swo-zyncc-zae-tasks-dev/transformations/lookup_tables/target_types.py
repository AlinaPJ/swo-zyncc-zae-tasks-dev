# %%
from zae_data_models.infrastructure import SoftwareComponentType

from transformations.utils import IGNORED

TARGET_TYPES = {
    'aggregate_service': IGNORED,  # Aggregate Service
    'cluster': IGNORED,  # Cluster
    'composite': IGNORED,  # Group
    'composite_application_system': {'publisher': 'oracle', 'name': 'application server', 'type': SoftwareComponentType.MIDDLEWARE},  # Oracle Composite Application Server
    'formsapp': IGNORED,  # formsapp
    'generic_redundancy_group': IGNORED,  # Redundancy Group
    'generic_service': IGNORED,  # Generic Service
    'generic_system': IGNORED,  # System
    'host': IGNORED,  # Host
    'host_group': IGNORED,  # Host Group
    'java_virtual_machine_pool': IGNORED,
    'oc4j': IGNORED,  # OC4J
    'oracle_apache': IGNORED,  # HTTP Server
    'oracle_application': IGNORED,  # Oracle Application
    'oracle_apps_system': IGNORED,  # Oracle Apps
    'oracle_bc4j': IGNORED,  # Business Components for Java
    'oracle_bi_instance': IGNORED,  # Oracle Business Intelligence
    'oracle_coherence': IGNORED,  # Oracle Application Server
    'oracle_database': {'publisher': 'oracle', 'name': 'database', 'type': SoftwareComponentType.DATABASE},  # Database Instance
    'oracle_database_group': IGNORED,  # Database Group
    'oracle_emd': IGNORED,  # Agent
    'oracle_emrep': IGNORED,  # OMS and Repository
    'oracle_eps_server': IGNORED,  # Directory Integration Platform Server
    'oracle_forms': {'publisher': 'oracle', 'name': 'forms', 'type': SoftwareComponentType.MIDDLEWARE},
    'oracle_ias': {'publisher': 'oracle', 'name': 'application server', 'type': SoftwareComponentType.MIDDLEWARE},  # Oracle Application Server
    'oracle_ias_farm': IGNORED,  # Oracle Application Server
    'oracle_ldap': {'publisher': 'oracle', 'name': 'internet directory', 'type': SoftwareComponentType.MIDDLEWARE},  # OID LDAP Server
    'oracle_listener': IGNORED,  # Listener
    'oracle_oam': {'publisher': 'oracle', 'name': 'access manager server', 'type': SoftwareComponentType.MIDDLEWARE},
    'oracle_oam_cluster': {'publisher': 'oracle', 'name': 'access manager cluster', 'type': SoftwareComponentType.MIDDLEWARE},
    'oracle_omys_database': IGNORED,  # MyQSL Enterprise Manager Credential Agent
    'oracle_portal': IGNORED,  # Portal
    'oracle_soainfra': IGNORED,  # Oracle SOA Infrastructure
    'oracle_sso_server': {'publisher': 'oracle', 'name': 'single sign-on server', 'type': SoftwareComponentType.MIDDLEWARE},  # Single Sign-On Server
    'oracle_webcache': {'publisher': 'oracle', 'name': 'web cache', 'type': SoftwareComponentType.MIDDLEWARE},  # Web Cache
    'osb_server': {'publisher': 'oracle', 'name': 'secure backup', 'type': SoftwareComponentType.MIDDLEWARE},  # Oracle Secure Backup
    'osm_instance': IGNORED,  # Automatic Storage Management
    'rac_database': {'publisher': 'oracle', 'name': 'database', 'type': SoftwareComponentType.DATABASE},  # Cluster Database
    'weblogic_domain': IGNORED,  # Middleware
    'weblogic_domanin': IGNORED,  # Middleware
    'weblogic_j2eeserver': IGNORED,  # Java SE server
    'website': IGNORED,  # Web Application
}
