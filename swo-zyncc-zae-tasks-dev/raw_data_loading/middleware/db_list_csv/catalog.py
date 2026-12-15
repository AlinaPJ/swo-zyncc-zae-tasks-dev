# %%
from functools import partial

from zae_data_models import generic, unix, windows

from raw_data_loading import validators
from raw_data_loading.middleware.db_list_csv import processors, regexes

SECTIONS = [
    {
        'name': 'DB List CSV file',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'UNIX',
                'regex': regexes.UNIX_DB_LIST,
                'processor': partial(
                    processors.process_unix_csv,
                    mappings=[
                        (
                            unix.Ps,
                            {
                                'ORACLE_SID': 'command',  # (Value is trimmed)
                                'OS_USER': 'user',
                            },
                        ),
                        (
                            unix.Uname,
                            {
                                'MACHINE_NAME': 'n',
                            },
                        ),
                        (
                            generic.ProcessedMetadata,
                            {
                                'SQL': 'script_command_options',
                            },
                        ),
                        # The ORACLE_HOME_SERVER column is not stored as
                        # there is no DB collection for system environment variables.
                    ],
                ),
            },
            {
                'name': 'WINDOWS',
                'regex': regexes.WINDOWS_DB_LIST,
                'processor': partial(
                    processors.process_windows_csv,
                    mappings=[
                        (
                            windows.RegistryValues,
                            {
                                'ORACLE_SID__path': 'path',
                                'ORACLE_SID__name': 'name',
                                'ORACLE_SID__reg_type': 'registry_type',
                                'ORACLE_SID': 'data',  # OracleService name (Value is trimmed)
                            },
                        ),
                        (
                            windows.RegistryValues,
                            {
                                'OS_USER__path': 'path',
                                'OS_USER__name': 'name',
                                'OS_USER__reg_type': 'registry_type',
                                'OS_USER': 'data',  # %USERNAME%
                            },
                        ),
                        (
                            windows.RegistryValues,
                            {
                                'MACHINE_NAME__path': 'path',
                                'MACHINE_NAME__name': 'name',
                                'MACHINE_NAME__reg_type': 'registry_type',
                                'MACHINE_NAME': 'data',  # %ComputerName%
                            },
                        ),
                        (
                            generic.ProcessedMetadata,
                            {
                                'SQL': 'script_command_options',
                            },
                        ),
                        # The ORACLE_HOME_SERVER column is not stored as
                        # there is no DB collection for system environment variables.
                    ],
                ),
            },
            {
                'name': 'Empty',
                'regex': regexes.EMPTY_DB_LIST,
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[],
                ),
            },
        ],
    },
]
