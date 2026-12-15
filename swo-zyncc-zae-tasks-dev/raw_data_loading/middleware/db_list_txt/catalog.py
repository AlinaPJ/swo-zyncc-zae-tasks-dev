# %%
from functools import partial

from zae_data_models import generic, unix, windows

from raw_data_loading import validators
from raw_data_loading.middleware.db_list_txt import processors, regexes

SECTIONS = [
    {
        'name': 'DB List TXT file',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'UNIX',
                'regex': regexes.UNIX_DB_LIST,
                'processor': partial(
                    processors.process_db_list,
                    row_regex=regexes.UNIX_DB_LIST_ROW,
                    mappings=[
                        (
                            unix.Uname,
                            {
                                0: 'n',  # Machine name
                            },
                        ),
                        (
                            unix.Ps,
                            {
                                1: 'command',  # (The command is trimmed)
                            },
                        ),
                        # The 2nd column ($ORACLE_HOME_ENV) is not stored as
                        # there is no DB collection for system environment variables.
                        (
                            generic.File,
                            {
                                3: 'permissions',
                                4: 'links',
                                5: 'owner',
                                6: 'group',
                                7: 'size',
                                8: 'modifieddate',
                                9: 'path',
                            },
                        ),
                    ],
                ),
            },
            {
                'name': 'Windows',
                'regex': regexes.WINDOWS_DB_LIST,
                'processor': partial(
                    processors.process_db_list,
                    row_regex=regexes.WINDOWS_DB_LIST_ROW,
                    mappings=[
                        (
                            windows.RegistryValues,
                            {
                                'ComputerName__RegistryValues': '',
                                0: 'data',  # Machine name
                            },
                        ),
                        (
                            windows.RegistryValues,
                            {
                                'REG_SID__RegistryValues': '',
                                1: 'data',  # OracleService name (data is trimmed)
                            },
                        ),
                        (
                            generic.File,
                            {
                                2: 'path',  # This is also a system environment variable ($ORACLE_HOME_ENV)
                                3: 'modifieddate',  # This is actually the creation date
                                4: 'size',
                                5: 'name',
                            },
                        ),
                    ],
                ),
            },
        ],
    },
]
