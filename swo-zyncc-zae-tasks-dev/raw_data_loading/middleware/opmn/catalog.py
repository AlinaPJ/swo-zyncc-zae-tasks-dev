# %%
from raw_data_loading import validators
from raw_data_loading.middleware.opmn import xpaths

SECTIONS = [
    {
        'name': 'IAS instance',
        'xpath': xpaths.PASSTHROUGH,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'IAS instance',
                'xpath': xpaths.IAS_INSTANCE,
                'code': 'ias_instance',
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'IAS component',
                        'xpath': xpaths.IAS_COMPONENT,
                        'code': 'ias_component',
                    },
                ],
            },
            {
                'name': 'IAS instance from LMS Collection Tool',
                'xpath': xpaths.LMS_IAS_INSTANCE,
                'code': 'lms_ias_instance',
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'IAS component from LMS Collection Tool',
                        'xpath': xpaths.LMS_IAS_COMPONENT,
                        'code': 'lms_ias_component',
                    },
                ],
            },
        ],
    },
]
