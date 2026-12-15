# %%
from functools import partial

from zae_data_models import snow

from raw_data_loading.snow import processors

SECTIONS = [
    {
        'name': 'DeploymentCheck - Discovered systems which are not inventoried',
        'sheet_name': 'Report0',
        'header_rows': [0],
        'header': [
            'computer_name',
        ],
        'mapping': {
            'AD Discovery': 'ad_discovery',
            'AD DistinguishedName': 'ad_distinguished_name',
            'AD IPAddress': 'ad_ip_address',
            'AD LastActive': 'ad_last_active',
            'AD OperatingSystem': 'ad_operating_system',
            'AD SiteName': 'ad_site_name',
            'Agent Heartbeat': 'agent_heartbeat',
            'Cloud Discovery': 'cloud_discovery',
            'Cloud IPAddress': 'cloud_ip_address',
            'Cloud LastActive': 'cloud_last_active',
            'Cloud SiteName': 'cloud_site_name',
            'Computer name': 'computer_name',
            'Created': 'created',
            'Distinguished name': 'distinguished_name',
            'Excluded': 'excluded',
            'Exclusion Reason': 'exclusion_reason',
            'Host computer name': 'host_computer_name',
            'Hypervisor Connection': 'hypervisor_connection',
            'Hypervisor Host': 'hypervisor_host',
            'Hypervisor IP Address': 'hypervisor_ip_address',
            'Hypervisor LastActive': 'hypervisor_last_active',
            'Hypervisor OperatingSystem': 'hypervisor_operating_system',
            'Hypervisor OperatingSytem': 'hypervisor_operating_system',
            'Hypervisor Type': 'hypervisor_type',
            'Last logon': 'last_logon',
            'Last updated': 'last_updated',
            'LastActive': 'last_active',
            'OS-Type': 'os_type',
            'Operating system': 'operating_system',
            'Platform': 'platform',
            'Power state': 'power_state',
            'Remote Device LastActive': 'remote_device_last_active',
            'Remote DeviceType': 'remote_device_type',
            'Source': 'source',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=snow.DeploymentCheck,
        ),
    },
]
