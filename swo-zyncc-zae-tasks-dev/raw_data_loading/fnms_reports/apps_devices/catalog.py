# %%
from functools import partial

from zae_data_models import fnms

from raw_data_loading import validators
from raw_data_loading.fnms_reports.apps_devices import processors, regexes

MAPPINGS = [
    (
        fnms.InventoryDevice,
        {
            'Inventory device - Category': 'category',
            'Inventory device - Category - 1st level': 'category_1st_level',
            'Inventory device - Category - 2nd level': 'category_2nd_level',
            'Inventory device - Category - 3rd level': 'category_3rd_level',
            'Inventory device - Category - last level': 'category_last_level',
            'Inventory device - Chassis type': 'chassis_type',
            'Inventory device - Cores (number)': 'cores_number',
            'Inventory device - Corporate structure': 'corporate_structure',
            'Inventory device - Corporate structure - 1st level': 'corporate_structure_1st_level',
            'Inventory device - Corporate structure - 2nd level': 'corporate_structure_2nd_level',
            'Inventory device - Corporate structure - 3rd level': 'corporate_structure_3rd_level',
            'Inventory device - Corporate structure - last level': 'corporate_structure_last_level',
            'Inventory device - Domain name': 'domain_name',
            'Inventory device - Environment Source': 'environment_source',
            'Inventory device - Installations (number)': 'installations_number',
            'Inventory device - Inventory date': 'last_inventory_date',
            'Inventory device - Inventory device name': 'inventory_device_name',
            'Inventory device - Inventory device type': 'inventory_device_type',
            'Inventory device - Location': 'location',
            'Inventory device - Location - 1st level': 'location_1st_level',
            'Inventory device - Location - 2nd level': 'location_2nd_level',
            'Inventory device - Location - 3rd level': 'location_3rd_level',
            'Inventory device - Location - last level': 'location_last_level',
            'Inventory device - Manufacturer': 'manufacturer',
            'Inventory device - Max clock speed (MHz)': 'clock_speed_mhz',
            'Inventory device - Model': 'model',
            'Inventory device - Number of sockets': 'number_of_sockets',
            'Inventory device - Operating system': 'operating_system',
            'Inventory device - Oracle instances (number)': 'oracle_instances_number',
            'Inventory device - Oracle options (number)': 'oracle_options_number',
            'Inventory device - Partial no. of processors': 'partial_no_of_processors',
            'Inventory device - Processor type': 'processor_type',
            'Inventory device - Processors': 'processors',
            'Inventory device - Role': 'role',
            'Inventory device - Status': 'status',
            'Inventory device - Threads (number)': 'threads_number',
            'Inventory device - Virtual machines (number)': 'virtual_machines_number',
        },
    ),
    (
        fnms.Application,
        {
            'Application - Classification': 'classification',
            'Application - Edition': 'edition',
            'Application - Name': 'name',
            'Application - Product': 'product',
            'Application - Publisher': 'publisher',
            'Application - Version': 'version',
        },
    ),
    (
        fnms.Installation,
        {
            'Installation - Application name': 'application_name',
            'Installation - Inventory device name': 'inventory_device_name',
            'Installation - Publisher': 'publisher',
            'Installation - Version': 'version',
        },
    ),
]


SECTIONS = [
    {
        'name': 'Applications and Devices',
        'valid_if': validators.only_one,
        'matchers': [
            {
                'name': 'FNMS Applications and Devices report',
                'regex': regexes.PASSTHROUGH,
                'report_upto_here': True,
                'processor': partial(
                    processors.process_apps_and_devices,
                    mappings=MAPPINGS,
                ),
            },
        ],
    },
]
