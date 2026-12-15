# %%
from raw_data_loading.middleware.domain_registry import xpaths

SECTIONS = [
    {
        'name': 'domain-registry root',
        'xpath': xpaths.DOMAIN_REGISTRY_ROOT,
        'valid_if': all,
        'matchers': [
            {
                'name': 'Domain',
                'xpath': xpaths.DOMAIN,
                'code': 'weblogic_domain_from_domain_registry',
            },
        ],
    },
]
