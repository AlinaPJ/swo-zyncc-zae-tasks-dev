# %%
from functools import partial

from raw_data_loading import base_processors, validators
from raw_data_loading.power_cli.hw_inventory_information import processors, regexes

SECTIONS = [
    {
        'name': 'PowerCLI VMware info',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'PowerCLI script - Oracle GLAS & up to v2.1',
                'regex': regexes.POWERCLI_GLAS_PASSTHROUGH,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'HW Inventory Information section',
                        'regex': regexes.HW_GLAS_SECTION,
                        'report_upto_here': True,
                        'processor': processors.process_lines,
                    },
                    {
                        'name': 'TimeStamp',
                        'regex': regexes.TIMESTAMP_GLAS,
                        'report_upto_here': True,
                        'processor': processors.process_date,
                    },
                    {
                        'name': 'PowerCLI last line (version line)',
                        'valid_if': validators.valid,
                        'matchers': [
                            {
                                'name': 'VMware PowerCLI version and component line',
                                'regex': regexes.VMWARE_POWER_CLI_VERSION_GLAS,
                                'processor': base_processors.dummy_processor,
                            },
                            {
                                'name': 'PowerCLI version and component line',
                                'regex': regexes.POWER_CLI_VERSION,
                                'processor': base_processors.dummy_processor,
                            },
                            {
                                'name': 'Dash separated characters line',
                                'regex': regexes.DASH_SEPARATED_CHARACTERS,
                                'processor': base_processors.dummy_processor,
                            },
                            {
                                'name': 'Alphanumeric characters line',
                                'regex': regexes.ALPHANUMERIC_CHARACTERS,
                                'processor': base_processors.dummy_processor,
                            },
                            {
                                'name': 'Blank version line',
                                'regex': regexes.BLANK_VERSION_LINE,
                                'processor': base_processors.dummy_processor,
                            },
                        ],
                    },
                ],
            },
            {
                'name': 'PowerCLI script - v3.0',
                'regex': regexes.POWERCLI_PASSTHROUGH,
                'valid_if': all,
                'matchers': [
                    {
                        'name': 'HW Inventory Information section',
                        'regex': regexes.HW_SECTION,
                        'report_upto_here': True,
                        'processor': partial(
                            processors.process_lines,
                            variant='SWO_V3',
                        ),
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
            {
                'name': 'Flexera LMS script',
                'regex': regexes.FLEXERA_SECTION,
                'report_upto_here': True,
                'processor': processors.process_lines,
            },
        ],
    },
]
