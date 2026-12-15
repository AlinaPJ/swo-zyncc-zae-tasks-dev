# %%
PASSTHROUGH = '/*'

DOMAIN_ELEMENT = '/wl_dom:domain'
DOMAIN = '/wl_dom:domain[wl_dom:name][wl_dom:domain-version]'

#  This XPath captures a variation for when we encounter config files without a domain-version.
#  This is not a standard in terms of structure, but it happens for domains where other expected nodes are missing as well
DOMAIN_NO_VERSION = '/wl_dom:domain[wl_dom:name][count(wl_dom:domain-version)=0]'

# These regexes should be prefixed by the DOMAIN or DOMAIN_NO_VERSION
SERVER_DOMAIN = '/wl_dom:server[wl_dom:name]'
APP_DEPLOYMENT_DOMAIN = '/wl_dom:app-deployment[wl_dom:name]'
ADMIN_SERVER_DOMAIN = '/wl_dom:admin-server-name'
SERVER_CLUSTER_DOMAIN = f'{SERVER_DOMAIN}/wl_dom:cluster'
CLUSTER_DOMAIN = '/wl_dom:cluster[wl_dom:name]'
MACHINE_DOMAIN = '/wl_dom:machine[wl_dom:name]'
SUB_DEPLOYMENT_DOMAIN = f'{APP_DEPLOYMENT_DOMAIN}/wl_dom:sub-deployment[wl_dom:name]'

# For config.xml of WBL v.7.x, 8.x, 9.x

DOMAIN_v8 = '/Domain[@Name]'

SERVER_v8 = f'{DOMAIN_v8}/Server[@Name]'

CLUSTER_v8 = f'{DOMAIN_v8}/Cluster[@Name]'

APPLICATION_v8 = f'{DOMAIN_v8}/Application[@Name]'
