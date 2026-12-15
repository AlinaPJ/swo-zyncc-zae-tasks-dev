# %%
from raw_data_loading import validators
from raw_data_loading.middleware import versions
from raw_data_loading.middleware.registry import xpaths

SECTIONS = [
    # bea-product-information
    {
        'name': 'bea-product-information',
        'xpath': xpaths.PASSTHROUGH,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'bea-product-information root',
                'xpath': xpaths.BEA_ROOT,
                'valid_if': all,
                'versions': versions.Middleware_BEA,
                'matchers': [
                    {
                        'name': 'Host',
                        'xpath': xpaths.HOST,
                        'code': 'middleware_registry_host',
                    },
                    {
                        'name': 'Product with version',
                        'xpath': xpaths.PRODUCT,
                        'code': 'middleware_registry_lessv12120',
                    },
                    {
                        'name': 'Component',
                        'xpath': xpaths.COMPONENT,
                        'code': 'middleware_registry_components',
                    },
                    {
                        'name': 'bea-product-information root - Optional',
                        'xpath': xpaths.PASSTHROUGH,
                        'valid_if': validators.valid,
                        'matchers': [
                            {
                                'name': 'Java Installation',
                                'xpath': xpaths.JAVA_INSTALLATION,
                                'code': 'middleware_registry_java_installation',
                            },
                            {
                                'name': 'Nested Component',
                                'xpath': xpaths.NESTED_COMPONENT,
                                'code': 'middleware_registry_nested_components',
                            },
                        ],
                    },
                ],
            },
            # registry
            {
                'name': 'Registry root',
                'xpath': xpaths.REGISTRY_ROOT,
                'valid_if': all,
                'versions': versions.Middleware_REGISTRY,
                'matchers': [
                    {
                        'name': 'Distribution',
                        'xpath': xpaths.DISTRIBUTION,
                        'code': 'middleware_registry_distribution',
                    },
                    {
                        'name': 'Distribution feature component',
                        'xpath': xpaths.FEATURE_COMPONENT,
                        'code': 'middleware_registry_feature_component',
                    },
                    {
                        'name': 'Registry root - Optional',
                        'xpath': xpaths.PASSTHROUGH,
                        'valid_if': validators.valid,
                        'matchers': [
                            {
                                'name': 'Product-family',
                                'xpath': xpaths.PRODUCT_FAMILY,
                                'code': 'middleware_registry_product_family',
                            },
                        ],
                    },
                ],
            },
        ],
    },
]
