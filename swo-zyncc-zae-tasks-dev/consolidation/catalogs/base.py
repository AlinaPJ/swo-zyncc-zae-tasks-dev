# %%
from zae_data_models import infrastructure, tag, tangible
from zae_data_models.infrastructure import SoftwareComponentType

from shared import consolidated_paths as paths

CONSOLIDATIONS = [
    {
        'name': 'Non-Operating system SoftwareComponents on the same AbstractMachine',
        'subsections': [
            {
                'name': 'Database SoftwareComponents on the same Abstract machine with DB instances with the same name',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type': SoftwareComponentType.DATABASE,
                    paths.ConsolidatedSoftwareComponentBase.to_db_instance_name_ne: None,
                },
                'group_by_fields': [
                    'publisher',
                    'name',
                ],
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                    paths.ConsolidatedSoftwareComponent.to_db_instance: {'_fields': ['name']},
                },
            },
            {
                'name': 'Non-operating-system non-database SoftwareComponents from non-middleware non-provided evidence sets',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type__notin': (SoftwareComponentType.OPERATING_SYSTEM, SoftwareComponentType.DATABASE),
                    paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NE: 'middleware',
                },
                'group_by_fields': [
                    'publisher',
                    'name',
                    'version',
                    'edition',
                ],
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
            },
            {
                'name': 'LDOM manager SoftwareComponents on the same AbstractMachine',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'name': 'ldom manager',
                    'type': SoftwareComponentType.OTHER,
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
            },
            {
                'name': 'vcenter server SoftwareComponents on the same AbstractMachine that manage VirtualConfigurations',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'name': 'vcenter server',
                    'publisher': 'vmware',
                    paths.ConsolidatedSoftwareComponent.to_managed_virtual_configuration: True,
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
            },
            {
                'name': 'SoftwareComponents on the same machine that have the has relation to a VirtualConfiguration with the same cluster name',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    paths.ConsolidatedSoftwareComponentBase.to_virtual_configuration: True,
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
                'nonconflicting_related_fields': {
                    paths.ConsolidatedSoftwareComponentBase.to_virtual_configuration: [
                        'cluster_name',
                        'datacenter_name',
                        'standalone_host',
                    ],
                },
            },
        ],
    },
    {
        'name': 'Objects related to the same AbstractMachine',
        'subsections': [
            {
                'name': 'ZoneConfigurations referring to the same AbstractMachine',
                'model_class': infrastructure.ConsolidatedZoneConfiguration,
                'group_by_related': {
                    paths.ConsolidatedVirtualConfiguration.to_abstract_machine: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'LdomConfigurations with the same name connected to the same AbstractMachine',
                'model_class': infrastructure.ConsolidatedLdomConfiguration,
                'group_by_fields': [
                    'name',
                ],
                'group_by_related': {
                    paths.ConsolidatedVirtualConfiguration.to_abstract_machine: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'Empty VirtualConfiguration that refer to the same AbstractMachines',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'filters': {
                    'cluster_name': None,
                    'datacenter_name': None,
                    'standalone_host': None,
                },
                'group_by_related': {
                    paths.ConsolidatedVirtualConfiguration.to_abstract_machine: {
                        '_fields': ['_id'],
                    },
                },
            },
        ],
    },
    {
        'name': 'LDOM manager SoftwareComponent managing the same LdomConfiguration',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'name': 'ldom manager',
            'type': SoftwareComponentType.OTHER,
        },
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_managed_ldom_configuration: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Operating system SoftwareComponents on the same AbstractMachine',
        'subsections': [
            {
                'name': 'SunOS SoftwareComponents managing ZoneConfigurations on the same AbstractMachine',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                    'name': 'sunos',
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponentBase.to_managed_zone_configuration_and_abstract_machine: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'SunOS SoftwareComponents managing the same ZoneConfigurations',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                    'name': 'sunos',
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponentBase.to_managed_zone_configuration: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'Only one operating-system SoftwareComponent on each AbstractMachine',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type': SoftwareComponentType.OPERATING_SYSTEM,
                },
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
            },
        ],
    },
    {
        'name': 'VirtualConfigurations',
        'subsections': [
            {
                'name': 'VirtualConfigurations from rv_tools via source relation',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'filters': {
                    paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'rv_tools',
                    'standalone_host__ne': True,
                },
                'group_by_fields': [
                    'cluster_name',
                    'datacenter_name',
                ],
                'nonconflicting_related_fields': {
                    paths.ConsolidatedLdomConfiguration.to_managed_abstract_machine_via_software_component: [
                        'name',
                        'ip_address',
                    ],
                },
            },
            {
                'name': 'VirtualConfigurations with has relation to the ESXi operating system SoftwareComponents',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'group_by_fields': [
                    'cluster_name',
                    'datacenter_name',
                ],
                'group_by_related': {
                    paths.ConsolidatedVirtualConfiguration.to_software_component: {
                        'name': 'esxi',
                        paths.ConsolidatedSoftwareComponent.to_abstract_machine: {
                            '_fields': ['_id'],
                        },
                    },
                },
            },
            {
                'name': 'VirtualConfigurations for the same vcenter',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'filters': {
                    'standalone_host__ne': True,
                    'datacenter_name__ne': None,
                },
                'group_by_fields': [
                    'cluster_name',
                    'datacenter_name',
                ],
                'nonconflicting_fields': ['standalone_host'],
                'group_by_related': {
                    paths.ConsolidatedVirtualConfiguration.to_managing_software_component: {
                        '_fields': ['_id'],
                        'name': 'vcenter server',
                    },
                },
            },
            {
                'name': 'VirtualConfigurations related to Generic Hypervisors in the same Cluster',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'filters': {
                    'standalone_host__ne': True,
                    'cluster_name__ne': None,
                    paths.ConsolidatedVirtualConfiguration.to_software_component: {
                        'name': 'generic hypervisor',
                    },
                },
                'group_by_fields': [
                    'cluster_name',
                    'datacenter_name',
                ],
            },
        ],
    },
    {
        'name': 'LdomConfigurations with the same name managed by the same SoftwareComponent',
        'model_class': infrastructure.ConsolidatedLdomConfiguration,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedVirtualConfiguration.to_managing_software_component: {'_fields': ['_id']},
        },
    },
    {
        'name': 'DbInstances with the same name on AbstractMachines with the same name',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'filters': {
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedDbInstance.to_abstract_machine: {'_fields': ['name']},
        },
    },
    {
        'name': 'Database SoftwareComponents linked to the same DbInstance',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'type': SoftwareComponentType.DATABASE,
        },
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_db_instance: {'_fields': ['_id']},
        },
    },
    {
        'name': 'DbInstances with the same name and from the same SoftwareComponent',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedVirtualConfiguration.to_software_component: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Databases',
        'subsections': [
            {
                'name': 'Databases with non-conflicting name connected to the same DbInstance',
                'model_class': infrastructure.ConsolidatedDatabase,
                'nonconflicting_fields': [
                    'name',
                ],
                'group_by_related': {
                    paths.ConsolidatedDatabase.to_db_instance_via_is_connected: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'Databases with same db unique name and the Active Data Guard feature',
                'model_class': infrastructure.ConsolidatedDatabase,
                'filters': {
                    'db_unique_name__ne': None,
                    paths.ConsolidatedDatabase.to_db_feature: {
                        'name': 'OPTION_active_data_guard',
                        'used': True,
                    },
                },
                'group_by_fields': [
                    'db_unique_name',
                ],
            },
            {
                'name': 'Databases with the same db unique name connected to the same DbInstance',
                'model_class': infrastructure.ConsolidatedDatabase,
                'filters': {
                    'db_unique_name__ne': None,
                },
                'group_by_fields': [
                    'db_unique_name',
                ],
                'group_by_related': {
                    paths.ConsolidatedDatabase.to_db_instance_via_is_connected: {
                        '_fields': ['_id'],
                    },
                },
            },
            {
                'name': 'Databases with same name contained by the same database',
                'model_class': infrastructure.ConsolidatedDatabase,
                'group_by_fields': [
                    'name',
                ],
                'group_by_related': {
                    paths.ConsolidatedDatabaseBase.to_container_database: {'_fields': ['_id']},
                },
            },
        ],
    },
    {
        'name': 'DbInstances with the same name connected to the same Database',
        'model_class': infrastructure.ConsolidatedDbInstance,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedDbInstance.to_database: {'_fields': ['_id']},
        },
        'nonconflicting_related_fields': {
            paths.ConsolidatedDbInstance.to_abstract_machine: [
                'name',
                'domain_name',
                'ip_address',
                'uuid',
            ],
        },
    },
    {
        'name': 'DbFeatures with same name belonging to same database',
        'model_class': infrastructure.ConsolidatedDbFeature,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedDbFeatureBase.to_database_via_belongs_to: {'_fields': ['_id']},
        },
    },
    *[
        {
            'name': f'{software_name.title()} Software without a version on the same machine as those with a version',
            'model_class': infrastructure.ConsolidatedSoftwareComponent,
            'path_to_destination': paths.ConsolidatedSoftwareComponentBase.to_abstract_machine_via_is_on_to_from_sc,
            'origin_filters': {
                'name': software_name,
                'version': None,
            },
            'destination_filters': {
                'name': software_name,
                'version__ne': None,
            },
            'only_pairs': True,
        }
        for software_name in ['coherence', 'weblogic server']
    ],
    {
        'name': 'PhysicalMachine with the same serial number',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'filters': {
            'serial_number__ne': None,
        },
        'group_by_fields': [
            'serial_number',
        ],
    },
    {
        'name': 'PhysicalMachines linked to LDOMs managed by the same LDOM manager',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'group_by_related': {
            paths.ConsolidatedPhysicalMachineBase.to_abstract_machine_via_ldom: {
                '_fields': ['_id'],
                'name': 'ldom manager',
            },
        },
    },
    {
        'name': 'PhysicalMachines with the same model and family linked to AbstractMachine objects with the same name and nonconflicting datacenter, and cluster',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'filters': {
            'model__ne': None,
            'family__ne': None,
        },
        'group_by_fields': [
            'model',
            'family',
        ],
        'group_by_related': {
            paths.ConsolidatedPhysicalMachineBase.to_abstract_machine: {
                '_fields': ['name'],
                'name__ne': None,
            },
        },
        'nonconflicting_fields': ['serial_number'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedPhysicalMachineBase.to_abstract_machine: [
                'uuid',
            ],
            paths.ConsolidatedPhysicalMachineBase.to_virtual_config_via_abstract_machine: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedPhysicalMachineBase.to_virtual_config_via_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedPhysicalMachineBase.to_managed_abstract_machine_via_software_component_and_virtual_config: [
                '_id',
            ],
            paths.ConsolidatedPhysicalMachineBase.to_managed_abstract_machine_via_software_component_and_virtual_config: [
                '_id',
            ],
        },
    },
    {
        'name': 'Enforcing Cardinality rule: MANY to ONE: SoftwareComponent - AbstractMachines',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_software_component: {'_fields': ['_id']},
        },
    },
    {
        'name': 'AbstractMachines with the same name on the same PhysicalMachine',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_physical_machine: {'_fields': ['_id']},
        },
    },
    {
        # Do this again, because more abstract machines are consolidated now
        'name': 'Only one operating-system SoftwareComponent on each AbstractMachine',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'type': SoftwareComponentType.OPERATING_SYSTEM,
        },
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
        },
    },
    {
        'name': 'ZonePoolConfigurations with the same pool_name, excluding pool_default',
        'model_class': infrastructure.ConsolidatedZonePoolConfiguration,
        'filters': {
            'pool_name__notin': (None, 'pool_default'),
        },
        'group_by_fields': [
            'pool_name',
        ],
        'group_by_related': {
            paths.ConsolidatedZonePoolConfigurationBase.to_abstract_machine_via_zone_config: {'_fields': ['_id']},
        },
    },
    {
        'name': 'PsetConfigurations with the same name linked to the same ZonePoolConfiguration',
        'model_class': infrastructure.ConsolidatedPsetConfiguration,
        'filters': {
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedPsetConfigurationBase.to_zone_pool_configuration: {
                '_fields': ['_id'],
                paths.ConsolidatedZonePoolConfigurationBase.to_zone_configuration: {
                    '_fields': ['_id'],
                },
            },
        },
    },
    {
        'name': 'PsetConfigurations with the same name and non conflicting fields linked to the same host AbstractMachine',
        'model_class': infrastructure.ConsolidatedPsetConfiguration,
        'filters': {
            paths.ConsolidatedPsetConfigurationBase.to_abstract_machine_via_zone_hierarchy: True,
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedPsetConfigurationBase.to_abstract_machine_via_zone_hierarchy: {
                '_fields': ['_id'],
            },
        },
        'nonconflicting_fields': ['size', 'min', 'max'],
    },
    {
        'name': 'CpuPoolConfiguration with same id referring the same PhysicalMachine',
        'model_class': infrastructure.ConsolidatedCpuPoolConfiguration,
        'group_by_fields': [
            'id',
        ],
        'group_by_related': {
            paths.ConsolidatedCpuPoolConfigurationBase.to_physical_machine: {'_fields': ['_id']},
        },
    },
    {
        'name': 'ConsolidatedHyperionUser with the same user_id and user_directory',
        'model_class': infrastructure.ConsolidatedHyperionUser,
        'group_by_fields': [
            'user_id',
            'user_directory',
        ],
    },
    {
        'name': 'ConsolidatedHyperionApplications with the same client_application_name and standard_application_name',
        'model_class': infrastructure.ConsolidatedHyperionApplications,
        'group_by_fields': [
            'environment',
            'client_application_name',
            'standard_application_name',
        ],
    },
    {
        'name': 'ConsolidatedHyperionApplicationGroup with the same application_group',
        'model_class': infrastructure.ConsolidatedHyperionApplicationGroup,
        'group_by_fields': [
            'application_group',
        ],
    },
    {
        'name': 'Systems with the same id and number and non-conflicting related Installation',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'group_by_fields': [
            'id',
            'number',
        ],
        'nonconflicting_related_fields': {
            paths.ConsolidatedSapSystem.to_installation: ['number'],
        },
    },
    {
        'name': 'Instances with the same name',
        'model_class': infrastructure.ConsolidatedSapInstance,
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.ConsolidatedSapInstance.to_system: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Engines with the same unit and stat_system_generic_id',
        'model_class': infrastructure.ConsolidatedSapEngine,
        'group_by_fields': [
            'unit',
            'stat_system_generic_id',
        ],
    },
    {
        'name': 'VirtualConfigurations linked to the same ESXi SoftwareComponent with Has relation',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'group_by_related': {
            paths.ConsolidatedVirtualConfiguration.to_software_component: {'_fields': ['_id']},
        },
    },
    {
        'name': 'ConsolidatedNparConfigurations with the same name and number on physical machines with the same serial number',
        'model_class': infrastructure.ConsolidatedNparConfiguration,
        'group_by_fields': [
            'partition_name',
            'partition_number',
        ],
        'group_by_related': {
            paths.ConsolidatedNparConfigurationBase.to_physical_machine_via_abstract_machine: {
                '_fields': ['serial_number'],
            },
        },
    },
    {
        'name': 'VirtualConfigurations with the same cluster_name proven by HP-UD',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            'cluster_name__ne': None,
            'datacenter_name': None,
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'hp_ud',
        },
        'group_by_fields': [
            'cluster_name',
        ],
    },
    {
        'name': 'One oracle vm manager SoftwareComponent per machine',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'name': 'oracle vm manager',
        },
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Tags with same values for all fields',
        'model_class': tag.ConsolidatedTag,
        'group_by_fields': [
            'key',
            'provided',
            'value',
        ],
    },
]
