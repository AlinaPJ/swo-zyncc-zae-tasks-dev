# %%
from functools import partial

from raw_data_loading.middleware.mwcollection import processors, regexes

SECTIONS = [
    {
        'name': 'MW Collection Output',
        'matchers': [
            {
                'name': 'Sorted files count - Unix',
                'regex': regexes.SORTED_FILES,
                'processor': processors.process_sorted_files,
            },
            {
                'name': 'Processed files - Unix',
                'regex': regexes.PROCESSED_FILES_UNIX,
                'processor': partial(
                    processors.save_file_information_unix,
                    mapping={
                        0: 'permissions',
                        1: 'links',
                        2: 'owner',
                        3: 'group',
                        4: 'size',
                        (5, -1): 'modifieddate',
                        -1: 'name',
                    },
                ),
            },
            {
                'name': 'Processed files - Windows',
                'regex': regexes.PROCESSED_FILES_WINDOWS,
                'processor': processors.save_file_information_windows,
            },
        ],
    },
]
