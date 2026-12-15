# %%
from raw_data_loading.power_cli.network_information import processors, regexes

SECTIONS = [
    {
        'name': 'PowerCLI Network info',
        'valid_if': all,
        'matchers': [
            {
                'name': 'Network section',
                'regex': regexes.NETWORK_SECTION,
                'report_upto_here': True,
                'processor': processors.process_lines,
            },
            {
                'name': 'TimeStamp',
                'regex': regexes.TIMESTAMP,
                'report_upto_here': True,
                'processor': processors.process_date,
            },
            {
                'name': 'PowerCLI last line (version line)',
                'regex': regexes.VMWARE_POWER_CLI_VERSION,
                'report_upto_here': True,
                'processor': processors.process_version,
            },
        ],
    },
]
