# %%
from functools import partial

from zae_data_models import provided

from raw_data_loading.provided.hardware_infrastructure import processors

SECTIONS = [
    {
        'name': 'Hardware Infrastructure',
        'sheet_name': 'Hardware Infrastructure',
        'header_rows': [2],
        'skiprows': [3],
        'ignored_columns': [
            'License Metric',
            '',
        ],
        'mapping': {
            'Machine Name': 'machine_name',
            'Domain Name': 'domain_name',
            'Core Factor': 'core_factor',
            'BU / Location': 'bu_location',
            'vCenter Name': 'vcenter_server_name',
            'vCenter Version': 'vcenter_version',
            'Datacenter': 'data_center',
            'Cluster / Pool': 'cluster_pool',
            'Classification': 'classification',
            'OS': 'os',
            'Manufacturer': 'manufacturer',
            'Environment': 'environment',
            'Infrastructure Technology': 'infrastructure_technology',
            'Server Model': 'server_model',
            'Host Server Name': 'host_server_name',
            'Total CPU cores / Cloud vCPUs / Allocated cores': 'total_cores',
            'No. of Sockets (capacity)': 'number_of_sockets',
            'No. of Sockets Occupied': 'number_of_sockets_occupied',
            'CPU Info': 'cpu_info',
            'NUMA Nodes': 'numa_nodes',
            'Received Data Source': 'received_data_source',
            'Type of virtualization - Oracle Licensing perspective': 'type_of_virtualization',
            'Comments': 'comments',
        },
        'processor': partial(
            processors.process_xlsx_data,
            model_class=provided.HardwareInfrastructure,
        ),
        'required_sheet': False,
    },
]
