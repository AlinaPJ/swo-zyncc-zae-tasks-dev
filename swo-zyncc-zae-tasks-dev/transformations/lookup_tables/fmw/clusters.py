# %%
from inventory import software

WEBLOGIC_CLUSTERS = {
    'bi_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'business intelligence'},
    'bip_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'business intelligence publisher'},
    'cluster_disco': {**software.ORACLE_MIDDLEWARE, 'name': 'discoverer'},
    'cluster_forms': {**software.ORACLE_MIDDLEWARE, 'name': 'forms'},
    'cluster_ods': {**software.ORACLE_MIDDLEWARE, 'name': 'directory services'},
    'cluster_oif': {**software.ORACLE_MIDDLEWARE, 'name': 'identity federation'},
    'cluster_portal': {**software.ORACLE_MIDDLEWARE, 'name': 'portal'},
    'cluster_reports': {**software.ORACLE_MIDDLEWARE, 'name': 'reports'},
    'epmserver': {**software.ORACLE_APPLICATION, 'name': 'enterprise performance management'},
    'essbaseadminservices': {**software.ORACLE_MIDDLEWARE, 'name': 'essbase administration services'},
    'forms-c4ws_cluster1': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs default cluster'},
    'forms_cluster1': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs default cluster'},
    'oacore_cluster1': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs default cluster'},
    'oacore_cluster2': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs non-standard cluster'},
    'oaea_cluster1': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs non-standard cluster'},
    'oafm_cluster1': {**software.ORACLE_MIDDLEWARE, 'name': 'ebs default cluster'},
    'oam_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'access manager'},
    'odi_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'data integrator'},
    'odicluster': {**software.ORACLE_MIDDLEWARE, 'name': 'data integrator'},
    'oim_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'identity manager'},
    'osb_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'service bus'},
    'osbcluster': {**software.ORACLE_MIDDLEWARE, 'name': 'service bus'},
    'soa_cluster': {**software.ORACLE_MIDDLEWARE, 'name': 'soa suite'},
}
