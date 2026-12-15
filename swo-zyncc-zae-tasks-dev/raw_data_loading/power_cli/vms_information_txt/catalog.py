# %%
from raw_data_loading.power_cli.vms_information_txt import processors, regexes

SECTIONS = [
    {
        'name': 'PowerCLI script - v3.0',
        'regex': regexes.POWERCLI_PASSTHROUGH,
        'valid_if': all,
        'matchers': [
            {
                'name': 'VM Information section',
                'regex': regexes.VM_SECTION,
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
