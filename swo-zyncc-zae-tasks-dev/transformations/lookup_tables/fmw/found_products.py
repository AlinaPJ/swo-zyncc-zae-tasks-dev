# %%
from inventory import software
from transformations.utils import escape_keys

FOUND_MIDDLEWARE_PRODUCTS = {
    'epm_system11r1': {**software.ORACLE_APPLICATION, 'name': 'enterprise performance management', 'version': '11.1'},
    'epmsystem11r1': {**software.ORACLE_APPLICATION, 'name': 'enterprise performance management', 'version': '11.1'},
    'hypohs': {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'oam': {**software.ORACLE_MIDDLEWARE, 'name': 'access manager'},
    'ohs': {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'oid':  {**software.ORACLE_MIDDLEWARE, 'name': 'internet directory'},
    'prdohs': {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'sitfohs': {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'sitpohs':  {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'uatohs': {**software.ORACLE_MIDDLEWARE, 'name': 'http server'},
    'wls_bi': {**software.ORACLE_MIDDLEWARE, 'name': 'business intelligence'},
    'wls_reim': {**software.ORACLE_APPLICATION, 'name': 'retail invoice matching'},
    'wls_resa': {**software.ORACLE_APPLICATION, 'name': 'retail sales audit'},
    'wls_retail': {**software.ORACLE_APPLICATION, 'name': 'retail'},
    'wls_rib': {**software.ORACLE_APPLICATION, 'name': 'retail integration bus'},
    'wls_rpm': {**software.ORACLE_APPLICATION, 'name': 'retail price management'},
    'wls_sim': {**software.ORACLE_APPLICATION, 'name': 'retail store inventory management'},
    'wls_wcp': {**software.ORACLE_MIDDLEWARE, 'name': 'webcenter portal'},
}

ESCAPED_PRODUCTS = {
    **escape_keys(FOUND_MIDDLEWARE_PRODUCTS),
    r'.*': {},
}
