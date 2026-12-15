# %%
from functools import partial

from raw_data_loading import base_processors, validators
from raw_data_loading.middleware.info import processors, regexes

SECTIONS = [
    {
        'name': 'Script Info',
        'regex': regexes.SCRIPT_INFO,
        'valid_if': all,
        'matchers': [
            {
                'name': 'Script Name',
                'regex': regexes.SCRIPT_NAME,
                'processor': processors.process_script_name,
            },
            {
                'name': 'Script Version',
                'regex': regexes.SCRIPT_VERSION,
                'processor': processors.process_script_version,
            },
            {
                'name': 'Script Command options',
                'regex': regexes.SCRIPT_COMMAND_OPTIONS,
                'processor': processors.process_script_command_options,
            },
            {
                'name': 'Script Info - Additional',
                'valid_if': validators.valid,
                'matchers': [
                    {
                        'name': 'Script Command shell',
                        'regex': regexes.SCRIPT_COMMAND_SHELL,
                        'processor': base_processors.dummy_processor,
                    },
                    {
                        'name': 'Script Command user',
                        'regex': regexes.SCRIPT_COMMAND_USER,
                        'processor': processors.process_script_command_user,
                    },
                    {
                        'name': 'OS Name',
                        'regex': regexes.OS_NAME,
                        'processor': processors.process_os_name,
                    },
                    {
                        'name': 'Available drives and types',
                        'regex': regexes.AVAILABLE_DRIVES_AND_TYPES,
                        'valid_if': validators.only_one,
                        'matchers': [
                            {
                                'name': 'Available drives and types - Windows',
                                'regex': regexes.FILESYSTEM_WINDOWS,
                                'processor': processors.process_available_drives_and_types_windows,
                            },
                            {
                                'name': 'Available drives and types - Unix',
                                'valid_if': validators.only_one,
                                'matchers': [
                                    {
                                        'name': 'Available drives and types - Unix variant 1',
                                        'regex': regexes.FILESYSTEM_UNIX_1,
                                        'processor': partial(
                                            processors.process_available_drives_and_types_unix,
                                            regex_variant=regexes.FILESYSTEM_UNIX_EACH_1,
                                        ),
                                    },
                                    {
                                        'name': 'Available drives and types - Unix variant 2',
                                        'regex': regexes.FILESYSTEM_UNIX_2,
                                        'processor': partial(
                                            processors.process_available_drives_and_types_unix,
                                            regex_variant=regexes.FILESYSTEM_UNIX_EACH_2,
                                        ),
                                    },
                                    {
                                        'name': 'Available drives and types - Unix variant 3 (German)',
                                        'regex': regexes.FILESYSTEM_UNIX_3,
                                        'processor': partial(
                                            processors.process_available_drives_and_types_unix,
                                            regex_variant=regexes.FILESYSTEM_UNIX_EACH_1,
                                        ),
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        'name': 'Script Filter File options',
                        'regex': regexes.SCRIPT_FILTER_FILE_OPTIONS,
                        'processor': processors.process_script_filter_file_options,
                    },
                ],
            },
        ],
    },
    {
        'name': 'Search Info',
        'regex': regexes.SEARCH_INFO,
        'valid_if': all,
        'matchers': [
            {
                'name': 'Search start',
                'regex': regexes.SEARCH_START,
                'processor': processors.process_search_start_date,
            },
            {
                'name': 'Search finish',
                'regex': regexes.SEARCH_FINISH,
                'processor': processors.process_search_finish_date,
            },
            {
                'name': 'Search Info - Additional',
                'valid_if': validators.valid,
                'matchers': [
                    {
                        'name': 'Search nfs',
                        'regex': regexes.SEARCH_NFS,
                        'processor': processors.process_search_nfs,
                    },
                ],
            },
        ],
    },
    {
        'name': 'Optional sections',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Machine Info',
                'regex': regexes.MACHINE_INFO,
                'processor': base_processors.dummy_processor,
            },
            {
                'name': 'Oracle Process Info',
                'regex': regexes.ORACLE_PROCESS_INFO,
                'matchers': [
                    {
                        'name': 'Oracle Process Info - Windows',
                        'regex': regexes.ORACLE_PROCESS_INFO_WINDOWS,
                        'processor': processors.process_process_info_windows,
                    },
                    {
                        'name': 'Oracle Process Info - Unix',
                        'regex': regexes.ORACLE_PROCESS_INFO_UNIX,
                        'processor': partial(
                            processors.process_process_info_unix,
                            mapping={
                                0: 'user',
                                1: 'pid',
                                2: 'ppid',
                                3: 'c',
                                4: 'start',
                                5: 'tty',
                                6: 'time',
                                (7, None): 'command',
                            },
                            hpux_mapping={
                                0: 'user',
                                1: 'pid',
                                2: 'ppid',
                                3: 'c',
                                (4, 6): 'start',
                                6: 'tty',
                                7: 'time',
                                (8, None): 'command',
                            },
                        ),
                    },
                ],
            },
        ],
    },
]
