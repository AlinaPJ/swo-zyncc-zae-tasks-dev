# %%
from raw_data_loading import validators
from raw_data_loading.middleware.comps import xpaths

SECTIONS = [
    {
        'name': 'Components',
        'xpath': xpaths.PASSTHROUGH,
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'PRD_LIST',
                'xpath': xpaths.PRD_LIST,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'COMP NAME from TL_LIST',
                        'xpath': xpaths.TL_LIST_COMP,
                        'code': 'tl_list_comp_name',
                    },
                    {
                        'name': 'COMP NAME from COMP_LIST',
                        'xpath': xpaths.COMP_LIST_COMP,
                        'code': 'comp_list_comp_name',
                    },
                ],
            },
            {
                'name': 'COMP NAME from LMS Collection Tool',
                'xpath': xpaths.LMS_COMP,
                'code': 'lms_comp_name',
            },
        ],
    },
]
