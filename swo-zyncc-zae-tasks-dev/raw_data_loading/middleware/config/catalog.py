# %%
from raw_data_loading import validators
from raw_data_loading.middleware import versions
from raw_data_loading.middleware.config import xpaths

SECTIONS = [
    {
        'name': 'Domain',
        'xpath': xpaths.PASSTHROUGH,
        'valid_if': validators.only_one,
        'matchers': [
            *[
                {
                    'name': name,
                    'xpath': domain_xpath,
                    'valid_if': all,
                    'code': code,
                    'versions': versions.WebLogic_V10_14,
                    'matchers': [
                        {
                            'name': 'Server',
                            'xpath': f'{domain_xpath}{xpaths.SERVER_DOMAIN}',
                            'code': 'weblogic_server',
                        },
                        {
                            'name': 'App deployment',
                            'xpath': f'{domain_xpath}{xpaths.APP_DEPLOYMENT_DOMAIN}',
                            'code': 'weblogic_app_deployment',
                        },
                        {
                            'name': f'{name} - Optional',
                            'xpath': xpaths.PASSTHROUGH,
                            'valid_if': validators.valid,
                            'matchers': [
                                {
                                    'name': 'Admin server',
                                    'xpath': f'{domain_xpath}{xpaths.ADMIN_SERVER_DOMAIN}',
                                    'code': 'weblogic_admin_server',
                                },
                                {
                                    'name': 'Server Cluster',
                                    'xpath': f'{domain_xpath}{xpaths.SERVER_CLUSTER_DOMAIN}',
                                    'code': 'weblogic_server_cluster',
                                },
                                {
                                    'name': 'Cluster',
                                    'xpath': f'{domain_xpath}{xpaths.CLUSTER_DOMAIN}',
                                    'code': 'weblogic_cluster',
                                },
                                {
                                    'name': 'Machine',
                                    'xpath': f'{domain_xpath}{xpaths.MACHINE_DOMAIN}',
                                    'code': 'weblogic_machine',
                                },
                                {
                                    'name': 'Sub-app deployment',
                                    'xpath': f'{domain_xpath}{xpaths.SUB_DEPLOYMENT_DOMAIN}',
                                    'code': 'weblogic_subapp_deployment',
                                },
                            ],
                        },
                    ],
                }
                for name, domain_xpath, code in [
                    (
                        'Domain with name and domain-version',
                        xpaths.DOMAIN,
                        'weblogic_domain',
                    ),
                    (
                        'Domain with name and no domain-version',
                        xpaths.DOMAIN_NO_VERSION,
                        'weblogic_domain_no_version',
                    ),
                ]
            ],
            {
                'name': 'Domain with name',
                'xpath': xpaths.DOMAIN_v8,
                'valid_if': all,
                'code': 'weblogic_domain_v8',
                'versions': versions.WebLogic_V7_9,
                'matchers': [
                    {
                        'name': 'Server v7-9',
                        'xpath': xpaths.SERVER_v8,
                        'code': 'weblogic_server_v8',
                    },
                    {
                        'name': 'Application',
                        'xpath': xpaths.APPLICATION_v8,
                        'code': 'weblogic_app_deployment_v8',
                    },
                    {
                        'name': 'Domain with name - Optional',
                        'xpath': xpaths.PASSTHROUGH,
                        'valid_if': validators.valid,
                        'matchers': [
                            {
                                'name': 'Cluster v7-9',
                                'xpath': xpaths.CLUSTER_v8,
                                'code': 'weblogic_cluster_v8',
                            },
                        ],
                    },
                ],
            },
        ],
    },
]
