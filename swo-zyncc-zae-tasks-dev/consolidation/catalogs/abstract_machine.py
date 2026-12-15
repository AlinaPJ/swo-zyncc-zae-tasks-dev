# %%
from zae_data_models import infrastructure
from zae_data_models.infrastructure import SoftwareComponentType

from shared import consolidated_paths as paths

MANAGING_HOST_FIELDS = {
    paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: ['name', 'domain_name', 'ip_address'],
}

PHYSICAL_MACHINE_FIELDS = {
    paths.ConsolidatedAbstractMachine.to_physical_machine: ['family', 'manufacturer', 'model', 'serial_number'],
    paths.ConsolidatedAbstractMachine.to_cpu: ['family', 'manufacturer', 'model'],
}

CONSOLIDATIONS = [
    {
        'name': 'AbstractMachines with the same uuid',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'uuid__ne': None,
        },
        'group_by_fields': [
            'uuid',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['name', 'vm_name'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: ['cluster_name', 'datacenter_name'],
        },
    },
    {
        'name': 'AbstractMachines with same ip address',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'ip_address__ne': None,
        },
        'group_by_fields': [
            'ip_address',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['vm_name', 'name', 'domain_name', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: ['cluster_name', 'datacenter_name'],
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host: ['name', 'ip_address'],
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'ESXi AbstractMachines with the same name proven by fnms_reports all_inventory and oracle_server_worksheet without conflicting fields',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.ConsolidatedAbstractMachine.to_software_component_name: 'esxi',
            paths.ConsolidatedAbstractMachine.to_evidence_file_identified_type_in: (
                'oracle_server_worksheet',
                'all_inventory',
            ),
            'name__notin': (None, 'alternate'),
        },
        'group_by_fields': [
            'name',
        ],
        'nonconflicting_fields': ['vm_name', 'domain_name', 'ip_address', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            **PHYSICAL_MACHINE_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines managed by the same AbstractMachine with non-conflicting name and ip_address',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_fields': [
            'name',
            'ip_address',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host: {'_fields': ['_id']},
        },
        'nonconflicting_fields': ['name', 'ip_address', 'domain_name'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'datacenter_name',
                'cluster_name',
                'standalone_host',
            ],
        },
    },
    {
        'name': 'AbstractMachines in the same ldom seen from different evidence files',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_ldom_config: {
                '_fields': ['name'],
                paths.ConsolidatedLdomConfiguration.to_managed_abstract_machine_via_software_component: {
                    '_fields': ['name'],
                    'name__notin': (None, 'alternate'),
                },
            },
        },
    },
    {
        'name': 'AbstractMachines in the same solaris zone seen from different evidence files',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_zone_config: {
                '_fields': ['zone_id', 'zone_name'],
            },
        },
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name', 'uuid'],
        },
    },
    {
        'name': 'AbstractMachines with same name and domain name (in general) without VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_ldom_config: False,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: False,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['uuid', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name'],
            **PHYSICAL_MACHINE_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines with same name and domain name (in general) not on PhysicalMachine',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_ldom_config: False,
            paths.ConsolidatedAbstractMachine.to_physical_machine: False,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['uuid', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
                'standalone_host',
            ],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name'],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: ['name', 'domain_name'],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
                'standalone_host',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
                'standalone_host',
            ],
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines with same name and non-conflicting domain name if only single other with same name without VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
            paths.ConsolidatedAbstractMachine.to_each_virtual_config_from_software_component: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'only_pairs': True,
        'nonconflicting_fields': ['domain_name', 'uuid', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name'],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_ldom_config: ['name', 'domain_name'],
            **PHYSICAL_MACHINE_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines with same name and non-conflicting domain name if only single other with same name not on PhysicalMachine',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_physical_machine: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['domain_name', 'uuid', 'ip_address'],
        'nonconflicting_related_fields': {
            **MANAGING_HOST_FIELDS,
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name', 'uuid'],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_ldom_config: ['name', 'domain_name', 'uuid'],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: ['name', 'domain_name'],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: ['cluster_name', 'datacenter_name'],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
        },
    },
    {
        'name': 'AbstractMachines with the same vm_name with related ZoneConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'vm_name__ne': None,
            paths.ConsolidatedAbstractMachine.to_zone_config: True,
        },
        'group_by_fields': [
            'vm_name',
        ],
        'nonconflicting_fields': ['uuid', 'name', 'domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_zone_config: ['zone_name'],
        },
    },
    {
        'name': 'AbstractMachines with same vm_name in same cluster/datacenter',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name__ne': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        },
        'group_by_fields': [
            'vm_name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                '_fields': ['cluster_name', 'datacenter_name'],
            },
        },
        'nonconflicting_fields': ['uuid', 'name', 'domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_vmw_cluster_via_virtual_machine_and_vm_host: ['name'],
            **MANAGING_HOST_FIELDS,
        },
        'group_by_collection_id': True,
    },
    {
        'name': 'AbstractMachines with same vm_name and no related VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name__ne': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
        },
        'group_by_fields': [
            'vm_name',
        ],
        'nonconflicting_fields': ['uuid', 'name', 'domain_name', 'ip_address'],
        'group_by_collection_id': True,
    },
    {
        'name': 'AbstractMachines only pairs without vm_name in same cluster/datacenter',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                '_fields': ['cluster_name', 'datacenter_name'],
            },
        },
        'group_by_collection_id': True,
        'nonconflicting_fields': ['domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: ['name', 'domain_name'],
        },
        'only_pairs': True,
    },
    {
        'name': 'AbstractMachines only pairs without vm_name with no related VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['domain_name', 'ip_address', 'uuid'],
        'nonconflicting_related_fields': {
            **PHYSICAL_MACHINE_FIELDS,
        },
        'only_pairs': True,
    },
    {
        'name': 'AbstractMachines only pairs with vm_name in same cluster/datacenter',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name__ne': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                '_fields': ['cluster_name', 'datacenter_name'],
            },
        },
        'group_by_collection_id': True,
        'only_pairs': True,
        'nonconflicting_fields': ['vm_name', 'domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_vmw_cluster_via_virtual_machine_and_vm_host: ['name'],
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines only pairs with vm_name with no related VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            'vm_name__ne': None,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'only_pairs': True,
        'nonconflicting_fields': ['vm_name', 'domain_name', 'ip_address'],
    },
    {
        'name': 'AbstractMachines only pairs regardless of vm_name in same cluster/datacenter',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                '_fields': ['cluster_name', 'datacenter_name'],
            },
        },
        'group_by_collection_id': True,
        'only_pairs': True,
        'nonconflicting_fields': ['vm_name', 'domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_vmw_cluster_via_virtual_machine_and_vm_host: ['name'],
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines only pairs regardless of vm_name with no related VirtualConfiguration',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: False,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            **MANAGING_HOST_FIELDS,
            **PHYSICAL_MACHINE_FIELDS,
        },
        'only_pairs': True,
    },
    {
        'name': 'AbstractMachines with same name and OS',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_software_component: {
                '_fields': ['name', 'publisher', 'version'],
                'type': SoftwareComponentType.OPERATING_SYSTEM,
            },
        },
        'nonconflicting_fields': ['vm_name', 'domain_name', 'ip_address', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            **MANAGING_HOST_FIELDS,
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host: [
                'name',
                'domain_name',
                'ip_address',
            ],
            **PHYSICAL_MACHINE_FIELDS,
        },
        'only_pairs': True,
    },
    {
        'name': 'AbstractMachines with same name without conflicting other fields',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            paths.ConsolidatedAbstractMachine.to_physical_machine: False,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'only_pairs': True,
        'nonconflicting_fields': ['domain_name', 'vm_name', 'uuid', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_vmw_cluster_via_virtual_machine_and_vm_host: ['name'],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            **PHYSICAL_MACHINE_FIELDS,
            paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config: ['name', 'domain_name'],
            paths.ConsolidatedAbstractMachine.to_managing_host_via_ldom_config: [
                'name',
                'domain_name',
                'uuid',
                'ip_address',
            ],
            paths.ConsolidatedAbstractMachine.to_cloud_config: ['family', 'instance_type', 'provider'],
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines referred to by a VirtualConfiguration',
        'subsections': [
            {
                'name': 'AbstractMachines with same name and domain name with VirtualConfiguration not managed by SoftwareComponent',
                'model_class': infrastructure.ConsolidatedAbstractMachine,
                'filters': {
                    'name__notin': (None, 'alternate'),
                    'vm_name': None,
                },
                'group_by_fields': [
                    'name',
                    'domain_name',
                ],
                'group_by_related': {
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                        '_fields': ['cluster_name', 'datacenter_name'],
                        paths.ConsolidatedVirtualConfiguration.to_managing_software_component: False,
                    },
                },
            },
            {
                'name': 'AbstractMachines with same ip address with VirtualConfiguration not managed by SoftwareComponent',
                'model_class': infrastructure.ConsolidatedAbstractMachine,
                'filters': {
                    'ip_address__ne': None,
                },
                'group_by_fields': [
                    'ip_address',
                ],
                'group_by_related': {
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                        '_fields': ['cluster_name', 'datacenter_name'],
                        paths.ConsolidatedVirtualConfiguration.to_managing_software_component: False,
                    },
                },
                'nonconflicting_fields': ['vm_name', 'name', 'domain_name'],
            },
            {
                'name': 'AbstractMachines with same name and domain name with VirtualConfiguration managed by SoftwareComponent',
                'model_class': infrastructure.ConsolidatedAbstractMachine,
                'filters': {
                    'name__notin': (None, 'alternate'),
                    'vm_name': None,
                },
                'group_by_fields': [
                    'name',
                    'domain_name',
                ],
                'group_by_related': {
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                        '_fields': ['cluster_name', 'datacenter_name'],
                        paths.ConsolidatedVirtualConfiguration.to_managing_software_component: {'_fields': ['_id']},
                    },
                },
                'nonconflicting_related_fields': {
                    **MANAGING_HOST_FIELDS,
                },
            },
            {
                'name': 'AbstractMachines with same ip address with VirtualConfiguration managed by the same SoftwareComponent',
                'model_class': infrastructure.ConsolidatedAbstractMachine,
                'filters': {
                    'ip_address__ne': None,
                },
                'group_by_fields': [
                    'ip_address',
                ],
                'group_by_related': {
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: {
                        '_fields': ['cluster_name', 'datacenter_name'],
                        paths.ConsolidatedVirtualConfiguration.to_managing_software_component: {'_fields': ['_id']},
                    },
                },
                'nonconflicting_fields': ['vm_name', 'name', 'domain_name'],
                'nonconflicting_related_fields': {
                    **MANAGING_HOST_FIELDS,
                },
            },
        ],
    },
    {
        'name': 'AbstractMachine ESXi hosts with the same name with non-conflicting VirtualConfigurations',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: True,
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_collection_id': True,
        'nonconflicting_fields': ['vm_name', 'ip_address', 'uuid', 'domain_name'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
                'standalone_host',
            ],
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host: [
                'name',
                'domain_name',
                'ip_address',
            ],
        },
    },
    {
        'name': 'AbstractMachine ESXi hosts with the same ip_address with non-conflicting VirtualConfigurations',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: True,
            'ip_address__ne': None,
        },
        'group_by_fields': [
            'ip_address',
        ],
        'nonconflicting_fields': ['vm_name', 'name', 'domain_name', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
                'standalone_host',
            ],
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host: [
                'name',
                'domain_name',
                'ip_address',
            ],
        },
    },
    {
        'name': 'VMware virtual AbstractMachines with the same name on the same ESXi host',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_host_machine_via_virtual_configuration_has_relation: {
                '_fields': ['_id'],
            },
        },
        'nonconflicting_fields': ['vm_name', 'ip_address', 'uuid'],
        'nonconflicting_related_fields': {
            **MANAGING_HOST_FIELDS,
        },
    },
    {
        'name': 'AbstractMachines with the same name on PhysicalMachine if only one other',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__notin': (None, 'alternate'),
            paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_fields': ['ip_address', 'uuid', 'vm_name'],
        'nonconflicting_related_fields': {
            **PHYSICAL_MACHINE_FIELDS,
        },
        'only_pairs': True,
    },
    {
        'name': 'AbstractMachines with the same name that are on the same PhysicalMachine',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_physical_machine: {'_fields': ['_id']},
        },
    },
    {
        'name': 'VMware virtual AbstractMachines with the same name and domain name',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual: True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_fields': ['vm_name', 'ip_address', 'uuid'],
        'nonconflicting_related_fields': {
            **MANAGING_HOST_FIELDS,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_host_machine_via_virtual_configuration_has_relation: [
                'name',
                'domain_name',
                'uuid',
                'ip_address',
            ],
        },
    },
    {
        'name': 'Vmware virtual machines proven by FNMS inventory device and machine completeness',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__ne': None,
            paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual: True,
            paths.ConsolidatedAbstractMachine.to_evidence_file_identified_evidence_set_type_in: [
                'fnms_reports',
                'provided',
            ],
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_fields': ['vm_name', 'ip_address'],
        'nonconflicting_related_fields': {
            **MANAGING_HOST_FIELDS,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_host_machine_via_virtual_configuration_has_relation: [
                'name',
                'domain_name',
                'uuid',
                'ip_address',
            ],
        },
    },
    {
        'name': 'AbstractMachines with the same name managed by the same AbstractMachine',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: True,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: {'_fields': ['_id']},
        },
        'nonconflicting_fields': ['domain_name', 'ip_address', 'vm_name', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: ['cluster_name', 'datacenter_name'],
        },
    },
]
