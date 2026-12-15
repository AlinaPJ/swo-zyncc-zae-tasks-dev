# %%
from functools import partial

from zae_data_models import oracle_db

from raw_data_loading import validators
from raw_data_loading.review_lite.session import processors, regexes

SECTIONS = [
    {
        'name': 'Session',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'Sessions Information',
                'regex': regexes.SECTION.format(section='INFORMATION'),
                'processor': partial(
                    processors.process_csv_with_header,
                    mappings=[
                        (
                            oracle_db.VSession,
                            {
                                'SID': 'sid',
                                'USER#': 'serial',
                                'USERNAME': 'username',
                                'S.STATUS': 'status',
                                'COMMAND': 'command',
                                'SERVER': 'server',
                                'SCHEMANAME': 'schemaname',
                                'OSUSER': 'osuser',
                                'PROCESS': 'process',
                                'MACHINE': 'machine',
                                'TERMINAL': 'terminal',
                                'PROGRAM': 'program',
                                'TYPE': 'type',
                                'MODULE': 'module',
                                'ACTION': 'action',
                                'CLIENT_INFO': 'client_info',
                                'LAST_CALL_ET': 'last_call_et',
                                'LOGON_TIME': 'logon_time',
                            },
                        ),
                        (
                            oracle_db.Dual,
                            {
                                'SYSDATE': 'sysdate',
                            },
                        ),
                    ],
                ),
            },
        ],
    },
]
