# %%
from functools import partial

from zae_data_models import fnms

from raw_data_loading.fnms_reports.oracle_server_worksheet import processors

SECTIONS = [
    {
        'name': 'Oracle Server Worksheet Inventory',
        'header': [
            'cores_per_processor',
            'db_instance_name',
            'environment_usage',
            'license_metric_nup_proc',
            'notes',
            'number_of_licenses_in_use',
            'operating_system',
            'options_and_mgmt_packs_in_use',
            'physical_cores',
            'physical_server_name',
            'pluggable_database_name',
            'processor_speed_mhz',
            'processor_model',
            'product_edition',
            'product_version',
            'server_model',
            'software_installation_date',
            'total_number_of_processors_or_sockets',
            'virtual_server_name',
            'virtualization_or_partitioning_technology',
        ],
        'mapping': {
            'Cores per processor': 'cores_per_processor',
            'DB instance name': 'db_instance_name',
            'Environment usage': 'environment_usage',
            'License metric (NUP/Processor)': 'license_metric_nup_proc',
            'Notes': 'notes',
            'Number of licenses in use': 'number_of_licenses_in_use',
            'Operating system': 'operating_system',
            'Options & Mgmt. packs in use': 'options_and_mgmt_packs_in_use',
            'Physical cores': 'physical_cores',
            'Physical server name': 'physical_server_name',
            'Pluggable DB name (PDB)': 'pluggable_database_name',
            'Proc. speed (MHz)': 'processor_speed_mhz',
            'Processor model': 'processor_model',
            'Product edition': 'product_edition',
            'Product version': 'product_version',
            'Server model': 'server_model',
            'Software installation date': 'software_installation_date',
            'Total no. of processors/sockets': 'total_number_of_processors_or_sockets',
            'Virtual server name': 'virtual_server_name',
            'Virtualization/Partitioning technology': 'virtualization_or_partitioning_technology',
        },
        'processor': partial(
            processors.process_csv_rows,
            model_class=fnms.OracleServerWorksheet,
        ),
    },
]
