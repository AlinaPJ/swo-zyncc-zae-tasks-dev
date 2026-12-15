# %%
from raw_data_loading.softwareone_scripts.java_installations import processors, regexes

SECTIONS = [
    {
        'name': 'Java Installations Script up to v1.7',
        'valid_if': all,
        'matchers': [
            {
                'name': 'Mandatory Script Info',
                'valid_if': all,
                'regex': regexes.PASSTHROUGH,
                'matchers': [
                    {
                        'name': 'Java Script Version',
                        'regex': regexes.SCRIPT_VERSION,
                        'processor': processors.process_script_version,
                    },
                    {
                        'name': 'Date and Time',
                        'regex': regexes.COLLECTION_DATE_AND_TIME,
                        'processor': processors.process_collection_date_and_time,
                    },
                ],
            },
            {
                'name': 'OS Information (Linux System)',
                'regex': regexes.PASSTHROUGH,
                'matchers': [
                    {
                        'name': 'Detected OS Type',
                        'regex': regexes.MACHINE_OS_TYPE,
                        'processor': processors.process_machine_os_type,
                    },
                    {
                        'name': 'Detected OS Specs',
                        'regex': regexes.MACHINE_OS_SPECS,
                        'processor': processors.process_machine_os_specs,
                    },
                ],
            },
            {
                'name': 'Table Section',
                'regex': regexes.TABLE_SECTION,
                'valid_if': all,
                'processor': processors.process_java_installation_table,
            },
        ],
    },
]
