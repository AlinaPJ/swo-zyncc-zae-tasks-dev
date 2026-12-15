# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow.all_java_installations import processors

SECTIONS = [
    {
        'name': 'All Java Installations',
        'header': [
            'computer_name',
            'full_version',
            'home_path',
            'product_name',
            'vendor',
        ],
        'mapping': {
            'Computer name': 'computer_name',
            'Computer type': 'computer_type',
            'Architecture': 'architecture',
            'Installation status': 'installation_status',
            'Home path': 'home_path',
            'Vendor': 'vendor',
            'Version': 'version',
            'Users (total)': 'users_total',
            'Security level': 'security_level',
            'Processors': 'processors',
            'Processor type': 'processor_type',
            'Processor cores': 'processor_cores',
            'Organisation': 'organisation',
            'Organization': 'organisation',
            'Oracle Processors': 'oracle_processors',
            'Operating system': 'operating_system',
            'Most frequent user': 'most_frequent_user',
            'Model': 'model',
            'Is licensable': 'is_licensable',
            'Host computer name': 'host_computer_name',
            'Datacenter name': 'datacenter_name',
            'Agent scan date': 'agent_scan_date',
            'Full version': 'full_version',
            'Product name': 'product_name',
            'Commercial features': 'commercial_features',
            'Java Scanner scan date': 'java_scanner_scan_date',
            'Reason message': 'reason_message',
            'Additional Information': 'additional_information',
        },
        'processor': partial(
            processors.process_all_java_installations,
            model_class=snow.AllJavaInstallations,
        ),
    },
]
