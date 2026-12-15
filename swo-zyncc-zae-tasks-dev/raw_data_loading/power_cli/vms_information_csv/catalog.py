# %%
from functools import partial

from zae_data_models import vmw_pcli

from raw_data_loading.power_cli.vms_information_csv import processors

MAPPING = {
    'VMName': 'name',
    'VMGuestHostName': 'extension_data_guest_hostname',
    'VMGuestOS': 'guest_os_full_name',
    'VMIPAddress': 'extension_data_guest_ipaddress',
}

SECTIONS = [
    {
        'name': 'PowerCLI VMs info',
        'header': [],
        'mapping': MAPPING,
        'processor': partial(
            processors.process_csv_rows,
            model_class=vmw_pcli.Virtualmachine,
        ),
    },
]
