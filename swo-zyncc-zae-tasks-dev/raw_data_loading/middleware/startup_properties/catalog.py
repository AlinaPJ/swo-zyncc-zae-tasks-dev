# %%
from functools import partial

from raw_data_loading.middleware.startup_properties import processors, regexes

SECTIONS = [
    {
        'name': 'StartUp Properties File',
        'regex': regexes.PASSTHROUGH,
        'processor': partial(
            processors.process_startup_properties,
            mapping={
                'JavaHome': 'java_home',
                'Arguments': 'arguments',
                'ClassPath': 'class_path',
                'SSLArguments': 'ssl_arguments',
                'RestartMax': 'restart_max',
                'RestartDelaySeconds': 'restart_delay_seconds',
                'RestartInterval': 'restart_interval',
                'AdminURL': 'admin_url',
                'AutoRestart': 'auto_restart',
                'AutoKillIfFailed': 'auto_kill_if_failed',
                'ServerIP': 'server_ip',
                'OracleHome': 'oracle_home',
                'SecurityPolicyFile': 'security_policy_file',
            },
        ),
    },
]
