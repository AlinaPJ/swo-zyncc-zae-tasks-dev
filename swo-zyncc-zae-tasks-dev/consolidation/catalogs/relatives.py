# %%
"""These consolidations exist to consolidate objects related to the same evidence set.

This is the initial catalog run (after ghostbusting) and consolidates objects related to
the same evidence set. Each section should consolidate objects taking their relation
to raw data from the same evidence set into account.

"""

from zae_data_models import (
    fnms,
    infrastructure,
    lansweeper,
    microsoft,
    oracle_db,
    sap,
    snow,
    tangible,
    unix,
    vmw_pcli,
)
from zae_data_models.infrastructure import SoftwareComponentType

from shared import consolidated_paths as paths

MANAGING_HOST_FIELDS = {
    paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config: ['name', 'domain_name', 'ip_address'],
}
PHYSICAL_MACHINE_FIELDS = {
    paths.ConsolidatedAbstractMachine.to_physical_machine: ['family', 'manufacturer', 'model'],
    paths.ConsolidatedAbstractMachine.to_cpu: ['family', 'manufacturer', 'model'],
}

path_to_evidence_set_type = paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE
path_to_evidence_set_type_ne = paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NE
path_to_identified_type_notin = paths.TO_EVIDENCE_FILE_IDENTIFIED_TYPE_NOTIN

path_to_lansweeper_all_sql_servers = paths.raw_proves_from(lansweeper.AllSqlServers)
path_to_lansweeper_all_virtual_machines = paths.raw_proves_from(lansweeper.AllVirtualMachines)
path_to_snow_all_virtual_servers = paths.raw_proves_from(snow.AllVirtualServers)

CONSOLIDATIONS = [
    {
        'name': 'Non-conflicting AbstractMachines proven by SCCM objects with non-conflicting resource_id',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'sccm',
            '_reliability__ne': 0,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            paths.TO_RAW_DATA: {'_fields': ['resource_id']},
        },
        'group_by_evidence_set': True,
        'nonconflicting_fields': ['domain_name', 'uuid', 'vm_name'],
    },
    {
        'name': 'AbstractMachines from unix.Zonename to AbstractMachine proven by unix.Uname',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': unix.Zonename,
        'origin_filters': {
            'vm_name__ne': None,
        },
        'destination_source': unix.Uname,
        'destination_filters': {
            'name__ne': None,
        },
    },
    {
        'name': 'AbstractMachines with the same vm_name from the same evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'vm_name__ne': None,
        },
        'group_by_fields': [
            'vm_name',
        ],
        'nonconflicting_fields': ['name', 'domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
        },
        'group_by_evidence_set': True,
    },
    *[
        {
            'name': f'VirtualConfiguration from {origin_source.__name__} to VirtualConfiguration proven by vmw_pcli_vmhost',
            'model_class': infrastructure.ConsolidatedVirtualConfiguration,
            'path_to_destination': paths.virtualconfig_via_vmhost_from(origin_source),
        }
        for origin_source in [
            vmw_pcli.Datacenter,
            vmw_pcli.Cluster,
        ]
    ],
    {
        'name': 'VirtualConfiguration from vmw_pcli_virtualmachine to VirtualConfiguration proven by vmw_pcli_vmhost',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'path_to_destination': paths.ConsolidatedAbstractMachineRelatives.to_virtual_config_via_virtual_machine_and_vm_host,
    },
    {
        'name': 'ESXi AbstractMachine from vmw_pcli_virtualmachine to ESXi AbstractMachine proven by vmw_pcli_vmhost',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'path_to_destination': paths.ConsolidatedAbstractMachineRelatives.to_abstract_machine_via_virtual_machine_and_vm_host,
        'origin_filters': {
            paths.ConsolidatedAbstractMachine.to_software_component_name: 'esxi',
        },
        'destination_filters': {
            paths.ConsolidatedAbstractMachine.to_software_component_name: 'esxi',
        },
    },
    {
        'name': 'AbstractMachines with the same name via the same RVTools EvidenceSet',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'rv_tools',
        },
        'group_by_fields': [
            'name',
            'domain_name',
            'ip_address',
            'uuid',
            'vm_name',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
        },
    },
    {
        'name': 'vCenter SoftwareComponent linked to the same vCenter machine in the same RVTools EvidenceSet',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            path_to_evidence_set_type: 'rv_tools',
        },
        'nonconflicting_fields': [
            'edition',
            'name',
            'publisher',
            'type',
            'version',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {
                '_fields': ['_id'],
            },
        },
    },
    {
        'name': 'Cluster and Datacenter VirtualConfiguration linked to the same vCenter Server in the same RVTools EvidenceSet (from vInfo & vHost)',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            path_to_evidence_set_type: 'rv_tools',
            'standalone_host__ne': True,
        },
        'nonconflicting_fields': [
            'cluster_name',
            'datacenter_name',
            'high_availability_enabled',
            'distributed_resource_scheduler_enabled',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedVirtualConfiguration.to_managing_software_component: {
                '_fields': ['_id'],
            },
        },
    },
    {
        'name': 'VirtualConfiguration in the same RVTools EvidenceSet from vInfo & vHost to vCluster',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            path_to_evidence_set_type: 'rv_tools',
            'standalone_host__ne': True,
        },
        'group_by_fields': [
            'cluster_name',
        ],
        'nonconflicting_fields': [
            'datacenter_name',
            'distributed_resource_scheduler_enabled',
            'high_availability_enabled',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'ESXi SoftwareComponent (OS) linked to the same ESXi host in the same RVTools EvidenceSet',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            path_to_evidence_set_type: 'rv_tools',
        },
        'nonconflicting_fields': [
            'edition',
            'name',
            'publisher',
            'type',
            'version',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {
                '_fields': ['_id'],
            },
        },
    },
    {
        'name': 'AbstractMachines from orcldb v parameter via evidence set to those from orcldb v instance',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': oracle_db.VParameter,
        'destination_source': oracle_db.VInstance,
    },
    {
        'name': 'AbstractMachines with the same name via the same oracle_lms EvidenceSet - OEM instances to the ones queried directly',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'oracle_lms',
        },
        'group_by_fields': [
            'name',
        ],
        'nonconflicting_fields': ['domain_name', 'ip_address'],
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same hostname proven by the TDV Completeness reports',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'provided',
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
            'domain_name',
            'ip_address',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
        },
    },
    {
        'name': 'AbstractMachines with the same ip_address proven by the TDV Completeness reports',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'provided',
            'ip_address__ne': None,
        },
        'group_by_fields': [
            'ip_address',
            'name',
            'domain_name',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
        },
    },
    # TODO: Investigate whether this consolidation rule causes issues for Solaris infrastructures
    {
        'name': 'AbstractMachines with the same name proven by the same cpu queries evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'cpu_queries',
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_fields': ['domain_name', 'uuid', 'vm_name', 'ip_address'],
    },
    {
        'name': 'AbstractMachines with the same vm_name proven by the same cpu queries evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'cpu_queries',
        },
        'group_by_fields': [
            'vm_name',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_fields': ['name', 'ip_address', 'domain_name', 'uuid'],
    },
    {
        'name': 'AbstractMachines with the same uuid proven by the same cpu queries evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'cpu_queries',
        },
        'group_by_fields': [
            'uuid',
        ],
        'group_by_evidence_set': True,
        'nonconflicting_fields': ['name', 'ip_address', 'domain_name', 'vm_name'],
    },
    {
        'name': 'AbstractMachines in the same solaris zone',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NOTIN: ('provided', 'fnms_reports', 'snow'),
        },
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_zone_config: {
                '_fields': ['zone_name'],
            },
        },
        'group_by_evidence_set': True,
        'nonconflicting_fields': ['name'],
    },
    {
        'name': 'AbstractMachines in the same ldom',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'group_by_related': {
            paths.ConsolidatedAbstractMachine.to_ldom_config: {
                '_fields': ['name'],
                'name__notin': [None, 'primary'],
            },
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with same vm_name via evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'vm_name__ne': None,
        },
        'group_by_fields': [
            'vm_name',
        ],
        'nonconflicting_fields': ['name', 'domain_name', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_vmw_cluster_via_virtual_machine_and_vm_host: ['name'],
            **MANAGING_HOST_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with Name FNMS Virtual Machines',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            'number_of_logical_processors__ne': None,
            'name__ne': None,
        },
        'destination_filters': {
            'name__ne': None,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_inventory_device,
    },
    {
        'name': 'AbstractMachines with ip address FNMS Virtual Machines',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_filters': {
            'number_of_logical_processors__ne': None,
            'ip_address__ne': None,
        },
        'destination_filters': {
            'ip_address__ne': None,
        },
        'path_to_destination': paths.GhostToAbstractMachine.from_fnms_inventory_device,
    },
    {
        'name': 'Non-Operating system SoftwareComponents in the same evidence set',
        'subsections': [
            *[
                {
                    'name': f'Database SoftwareComponents from {origin_source.__name__}',
                    'model_class': infrastructure.ConsolidatedSoftwareComponent,
                    'origin_source': origin_source,
                    'destination_source': oracle_db.VVersion,
                    'origin_filters': {
                        'publisher': 'oracle',
                        'name': 'database',
                        'type': SoftwareComponentType.DATABASE,
                    },
                    'destination_filters': {
                        'publisher': 'oracle',
                        'name': 'database',
                        'type': SoftwareComponentType.DATABASE,
                    },
                    'nonconflicting_related_fields': {
                        paths.ConsolidatedSoftwareComponent.to_abstract_machine: [
                            'name',
                            'ip_address',
                        ],
                    },
                }
                for origin_source in [
                    oracle_db.DbaAws,
                    oracle_db.DbaCubes,
                    oracle_db.DbaIndexes,
                    oracle_db.DbaLobPartitions,
                    oracle_db.DbaLobs,
                    oracle_db.DbaLobSubpartitions,
                    oracle_db.DbaObjects,
                    oracle_db.DbaOlapCubes,
                    oracle_db.DbaRecyclebin,
                    oracle_db.DbaTables,
                    oracle_db.DbaTabPartitions,
                    oracle_db.DbaTabSubpartitions,
                    oracle_db.GvInstance,
                    oracle_db.SdoGeomMetadataTable,
                ]
            ],
        ],
    },
    {
        'name': 'VirtualConfigurations',
        'subsections': [
            {
                'name': 'VirtualConfigurations from vmw pcli cluster via source relation',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'path_to_destination': paths.virtualconfig_via_vmhost_from(vmw_pcli.Cluster),
            },
            {
                'name': 'VirtualConfigurations from vmw pcli datacenter via source relation',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'path_to_destination': paths.virtualconfig_via_vmhost_from(vmw_pcli.Datacenter),
            },
            {
                'name': 'VirtualConfigurations proven by MachineCompleteness for ESXis acting as vCenter',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'path_to_destination': paths.ConsolidatedSoftwareComponentRelatives.to_virtual_config_via_managed_and_managing,
                'origin_filters': {
                    paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'provided',
                    'standalone_host': None,
                    'datacenter_name': None,
                    'cluster_name': None,
                },
                'destination_filters': {
                    paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'provided',
                    'standalone_host': True,
                },
            },
            {
                'name': 'VirtualConfigurations proven by MachineCompleteness with the same cluster name without other conflicts',
                'model_class': infrastructure.ConsolidatedVirtualConfiguration,
                'filters': {
                    path_to_evidence_set_type: 'provided',
                    'cluster_name__ne': None,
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
                'group_by_evidence_set': True,
            },
        ],
    },
    {
        'name': 'PsetConfigurations with the same name from the same evidence set',
        'model_class': infrastructure.ConsolidatedPsetConfiguration,
        'filters': {
            path_to_evidence_set_type_ne: 'provided',
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'ZonePoolConfigurations with the same pool_name from the same evidence set',
        'model_class': infrastructure.ConsolidatedZonePoolConfiguration,
        'filters': {
            path_to_evidence_set_type_ne: 'provided',
            'pool_name__ne': None,
        },
        'group_by_fields': [
            'pool_name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'ZoneConfigurations with the same zone_name, from the same EvidenceSet',
        'model_class': infrastructure.ConsolidatedZoneConfiguration,
        'filters': {
            'zone_name__ne': None,
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NOTIN: ['fnms_reports', 'provided'],
        },
        'group_by_fields': [
            'zone_name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'PsetConfigurations with the same name from the same evidence set',
        'model_class': infrastructure.ConsolidatedPsetConfiguration,
        'filters': {
            path_to_evidence_set_type_ne: 'provided',
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'SunOS SoftwareComponents managing ZoneConfigurations from the same evidence sets',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'type': SoftwareComponentType.OPERATING_SYSTEM,
            'name': 'sunos',
            paths.ConsolidatedSoftwareComponentBase.to_managed_zone_configuration: True,
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NOTIN: ('provided', 'fnms_reports', 'snow'),
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'LDOM manager SoftwareComponents within the same evidence set',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            'name': 'ldom manager',
            'type': SoftwareComponentType.OTHER,
            path_to_evidence_set_type_ne: 'provided',
        },
        'group_by_evidence_set': True,
        'nonconflicting_related_fields': {
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: [
                'name',
            ],
        },
    },
    {
        'name': 'Software component from vmw pcli defaultviserver via evidence set',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'path_to_destination': paths.ConsolidatedSoftwareComponentRelatives.to_vmware_config_via_vm_host,
        'destination_filters': {
            'publisher': 'vmware',
            'name': 'vcenter server',
        },
    },
    {
        'name': 'IasInstance with the same id and from same evidence set',
        'model_class': infrastructure.ConsolidatedIasInstance,
        'group_by_fields': [
            'id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'WebLogic',
        'subsections': [
            *[
                {
                    'name': f'{model.__name__} with the same name and from same evidence set',
                    'model_class': model,
                    'group_by_fields': [
                        'name',
                    ],
                    'group_by_evidence_set': True,
                }
                for model in [
                    infrastructure.ConsolidatedWblCluster,
                    infrastructure.ConsolidatedWblDomain,
                    infrastructure.ConsolidatedWblInstance,
                ]
            ],
            *[
                {
                    'name': f'Non-operating-system SoftwareComponents from middleware evidence sets allocated to {allocated_to_object.__name__}',
                    'model_class': infrastructure.ConsolidatedSoftwareComponent,
                    'filters': {
                        'type__ne': SoftwareComponentType.OPERATING_SYSTEM,
                        path_to_evidence_set_type: 'middleware',
                    },
                    'group_by_fields': [
                        'publisher',
                        'name',
                        'version',
                    ],
                    'group_by_evidence_set': True,
                    'group_by_related': {
                        paths.is_allocated_to(allocated_to_object): {'_fields': ['_id']},
                        paths.ConsolidatedSoftwareComponent.to_abstract_machine: {
                            '_fields': ['_id'],
                        },
                    },
                }
                for allocated_to_object in [
                    infrastructure.ConsolidatedWblDomain,
                    infrastructure.ConsolidatedIasInstance,
                ]
            ],
            {
                'name': 'Non-operating-system SoftwareComponents from middleware evidence sets that are not allocated to a domain or instance',
                'model_class': infrastructure.ConsolidatedSoftwareComponent,
                'filters': {
                    'type__ne': SoftwareComponentType.OPERATING_SYSTEM,
                    path_to_evidence_set_type: 'middleware',
                    path_to_identified_type_notin: ['db_list_csv', 'db_list_txt'],
                    paths.ConsolidatedSoftwareComponent.to_wbl_domain_via_is_allocated_to: False,
                    paths.ConsolidatedSoftwareComponent.to_ias_instance_via_is_allocated_to: False,
                },
                'group_by_fields': [
                    'publisher',
                    'name',
                    'version',
                ],
                'group_by_evidence_set': True,
                'group_by_related': {
                    paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
                },
            },
        ],
    },
    {
        'name': 'PhysicalMachines from PrtdiagCpu with Prtdiag from the same EvidenceSet',
        'model_class': tangible.ConsolidatedPhysicalMachine,
        'origin_source': unix.PrtdiagCpu,
        'destination_source': unix.Prtdiag,
    },
    {
        'name': 'AbstractMachines from LparstatIw with Uname from the same EvidenceSet',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'origin_source': unix.LparstatIw,
        'destination_source': unix.Uname,
    },
    {
        'name': 'LparConfiguration with the same partition name and number and from same evidence set',
        'model_class': infrastructure.ConsolidatedLparConfiguration,
        'filters': {
            path_to_evidence_set_type_ne: 'provided',
        },
        'group_by_fields': [
            'partition_name',
            'partition_number',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same name proven by the same PowerCLI evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'power_cli',
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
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
            paths.ConsolidatedSoftwareComponentRelatives.to_virtual_config_via_managing_and_managed: [
                'name',
                'ip_address',
            ],
            **MANAGING_HOST_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same ip address proven by the same PowerCLI evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            paths.TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE: 'power_cli',
        },
        'group_by_fields': [
            'ip_address',
        ],
        'nonconflicting_fields': ['vm_name', 'domain_name', 'name', 'uuid'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedSoftwareComponentRelatives.to_virtual_config_via_managing_and_managed: [
                'name',
                'ip_address',
            ],
            **MANAGING_HOST_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'SoftwareProducts with the same name',
        'model_class': infrastructure.ConsolidatedSapSoftwareProduct,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Installations with the same number',
        'model_class': infrastructure.ConsolidatedSapInstallation,
        'group_by_fields': [
            'number',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'SoftwareComponent with the same name within SAP EvidenceSets',
        'model_class': infrastructure.ConsolidatedSapSoftwareProduct,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Systems from MeasurementStatistics with the same id and number within SAP EvidenceSets',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'filters': {
            paths.raw_proves_from(sap.MeasurementStatistics): True,
        },
        'group_by_fields': [
            'id',
            'number',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Systems with the same id and number within SAP EvidenceSets',
        'model_class': infrastructure.ConsolidatedSapSystem,
        'group_by_fields': [
            'id',
            'number',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Components with the same name via the same SAP EvidenceSet under the same System',
        'model_class': infrastructure.ConsolidatedSapComponent,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapInstance.to_system: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Instances with the same name via the same SAP EvidenceSet under the same System',
        'model_class': infrastructure.ConsolidatedSapInstance,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapInstance.to_system: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Engines from MeasurementStatistics with the same unit and stat_system_generic_id via the same SAP EvidenceSet',
        'model_class': infrastructure.ConsolidatedSapEngine,
        'filters': {
            paths.raw_proves_from(sap.MeasurementStatistics): True,
        },
        'group_by_fields': [
            'unit',
            'stat_system_generic_id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Engines with the same unit and stat_system_generic_id via the same SAP EvidenceSet',
        'model_class': infrastructure.ConsolidatedSapEngine,
        'group_by_fields': [
            'unit',
            'stat_system_generic_id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Users with the same name via the same SAP EvidenceSet under the same Instance',
        'model_class': infrastructure.ConsolidatedSapUser,
        'group_by_fields': [
            'name',
            'creation_date',
            'type',
            'last_logon_date',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapRole.to_authorized_sap_instance: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Groups with the same name via the same SAP EvidenceSet under the same Instance',
        'model_class': infrastructure.ConsolidatedSapGroup,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapUserRelatives.to_authorized_sap_instance_via_ispartof: {'_fields': ['_id']},
        },
    },
    {
        'name': 'License Types with the same Id via the same SAP EvidenceSet',
        'model_class': infrastructure.ConsolidatedSapLicenseType,
        'group_by_fields': [
            'id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Ebs Users with the same Id via the same Ebs EvidenceSet',
        'model_class': infrastructure.ConsolidatedEbsUser,
        'filters': {
            'id__ne': None,
        },
        'group_by_fields': [
            'id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Ebs Login with the same Id via the same Ebs EvidenceSet',
        'model_class': infrastructure.ConsolidatedEbsLogin,
        'filters': {
            'id__ne': None,
        },
        'group_by_fields': [
            'id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Ebs Responsibility with the same Id via the same Ebs EvidenceSet',
        'model_class': infrastructure.ConsolidatedEbsResponsibility,
        'filters': {
            'id__ne': None,
        },
        'group_by_fields': [
            'id',
        ],
        'nonconflicting_fields': ['valid_from', 'valid_to'],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Ebs Application with the same Id via the same Ebs EvidenceSet',
        'model_class': infrastructure.ConsolidatedEbsApplication,
        'filters': {
            'id__ne': None,
        },
        'group_by_fields': [
            'id',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Roles with the same name via the same SAP EvidenceSet under the same Instance',
        'model_class': infrastructure.ConsolidatedSapRole,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapRole.to_defined_in_sap_instance: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Transaction with the same name via the same SAP EvidenceSet',
        'model_class': infrastructure.ConsolidatedSapTransaction,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapRole.to_authorized_via_role: {'_fields': ['_id']},
        },
    },
    {
        'name': 'Authorization with the same valid dates via the same SAP EvidenceSet',
        'model_class': infrastructure.ConsolidatedSapAuthorization,
        'group_by_fields': [
            'valid_to',
            'valid_from',
        ],
        'group_by_evidence_set': True,
        'group_by_related': {
            paths.ConsolidatedSapUserRelatives.to_sap_role_via_authorized_use: {'_fields': ['_id']},
            paths.ConsolidatedSapRole.to_sap_user: {'_fields': ['_id']},
        },
    },
    {
        'name': 'AbstractMachines with the same name and no conflicts from the same snow all_virtual_servers object',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__ne': None,
            path_to_snow_all_virtual_servers: True,
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_related': {
            path_to_snow_all_virtual_servers: {'_fields': ['_id']},
        },
        'nonconflicting_fields': ['domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedSoftwareComponentRelatives.to_virtual_config_via_managing_and_managed: [
                'name',
                'ip_address',
            ],
            **MANAGING_HOST_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same name and no conflicts between different snow files of the same evidence set',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'snow',
            'name__ne': None,
        },
        'group_by_fields': [
            'name',
        ],
        'nonconflicting_fields': ['domain_name', 'ip_address'],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
            paths.ConsolidatedSoftwareComponentRelatives.to_virtual_config_via_managing_and_managed: [
                'name',
                'ip_address',
            ],
            **MANAGING_HOST_FIELDS,
            **PHYSICAL_MACHINE_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same name proven by the same InventoryDevice object',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__ne': None,
            paths.raw_proves_from(fnms.InventoryDevice): True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'group_by_related': {
            paths.raw_proves_from(fnms.InventoryDevice): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'EntraIdAccount proven by the same O365ActiveUser object',
        'model_class': infrastructure.ConsolidatedEntraIdAccount,
        'filters': {
            paths.raw_proves_from(microsoft.O365ActiveUser): True,
        },
        'group_by_related': {
            paths.raw_proves_from(microsoft.O365ActiveUser): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': '365Usage proven by the same O365ActiveUser object',
        'model_class': infrastructure.ConsolidatedUsage,
        'filters': {
            paths.raw_proves_from(microsoft.O365ActiveUser): True,
        },
        'group_by_related': {
            paths.raw_proves_from(microsoft.O365ActiveUser): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'OnlineComponent proven by the same O365ActiveUser object',
        'model_class': infrastructure.ConsolidatedOnlineComponent,
        'filters': {
            paths.raw_proves_from(microsoft.O365ActiveUser): True,
        },
        'group_by_related': {
            paths.raw_proves_from(microsoft.O365ActiveUser): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'EntraIdAccount proven by the same User object',
        'model_class': infrastructure.ConsolidatedEntraIdAccount,
        'filters': {
            paths.raw_proves_from(microsoft.User): True,
        },
        'group_by_related': {
            paths.raw_proves_from(microsoft.User): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'Individual proven by the same User object',
        'model_class': tangible.ConsolidatedIndividual,
        'filters': {
            paths.raw_proves_from(microsoft.User): True,
        },
        'group_by_related': {
            paths.raw_proves_from(microsoft.User): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'EntraIdAccount with the same principal_name via the same M365 EvidenceSet',
        'model_class': infrastructure.ConsolidatedEntraIdAccount,
        'filters': {
            'principal_name__ne': None,
        },
        'group_by_fields': [
            'principal_name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'MicrosoftAssignedProduct via the same M365 EvidenceSet',
        'model_class': infrastructure.ConsolidatedMicrosoftAssignedProduct,
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'AbstractMachines with the same name proven by the same VirtualDevicesAndClusters object',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            'name__ne': None,
            paths.raw_proves_from(fnms.VirtualDevicesAndClusters): True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'group_by_related': {
            paths.raw_proves_from(fnms.VirtualDevicesAndClusters): {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    # Lansweeper - MAS Export
    # Consolidate within each sheet
    {
        'name': 'Hosts within the AllSqlServers source with same name and the same hardware details',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_sql_servers: True,
            # is a host (has physical machine)
            paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_related_fields': {
            # physical machine model, manufacturer, number of sockets etc.
            # CPU cores etc.
            # ideally also cluster, datacenter & vCenter (but these are not available in this sheet/source)
            paths.ConsolidatedAbstractMachine.to_physical_machine: 'number_of_cpus',
            paths.ConsolidatedAbstractMachine.to_cpu: 'number_of_cores',
            **PHYSICAL_MACHINE_FIELDS,
            **MANAGING_HOST_FIELDS,
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'ESXi components on hosts within the AllSqlServers source with same name and the same hardware details',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_sql_servers: True,
            # is a ESXi software component
            'name': 'esxi',
        },
        'group_by_related': {
            # the host (which should have already been consolidated with the previous rule)
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'Virtual Configurations (clusters) of the same ESXi components on hosts within the AllSqlServers source with same name and the same hardware details',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_sql_servers: True,
            # is linked to a ESXi software component
            paths.ConsolidatedVirtualConfiguration.to_software_component: 'esxi',
        },
        'group_by_related': {
            # the ESXi component (which should have already been consolidated with the previous rule)
            paths.ConsolidatedVirtualConfiguration.to_software_component: {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'VMs within the AllSqlServers source with same name and on the same hosts',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_sql_servers: True,
            # is a VM (has virtual configuration(s))
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_related_fields': {
            # the id of the host (which should have already been consolidated with the previous rule)
            paths.ConsolidatedAbstractMachineRelatives.to_physical_machine_via_vmware: [
                '_id',
            ],
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'Databases within the AllSqlServers source with same name and the SQL Server Clustering DbFeature',
        'model_class': infrastructure.ConsolidatedDatabase,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_sql_servers: True,
            'name__ne': None,
            paths.ConsolidatedDatabase.to_db_feature: {
                'name': 'sql server clustering',
            },
        },
        'group_by_fields': [
            'name',
        ],
        'group_by_evidence_set': True,
    },
    {
        'name': 'Hosts within the AllVirtualMachines source with same name and in the same cluster',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_virtual_machines: True,
            paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        },
        'group_by_fields': [
            'name',
            'domain_name',
        ],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'ESXi components on hosts within the AllVirtualMachines source with same name and in the same cluster',
        'model_class': infrastructure.ConsolidatedSoftwareComponent,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_virtual_machines: True,
            # is a ESXi software component
            'name': 'esxi',
        },
        'group_by_related': {
            # the host (which should have already been consolidated with the previous rule)
            paths.ConsolidatedSoftwareComponent.to_abstract_machine: {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'Virtual Configurations (clusters) of the same ESXi components on hosts within the AllVirtualMachines source with same name and in the same cluster',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_virtual_machines: True,
            # is linked to a ESXi software component
            paths.ConsolidatedVirtualConfiguration.to_software_component: 'esxi',
        },
        'group_by_related': {
            # the ESXi component (which should have already been consolidated with the previous rule)
            paths.ConsolidatedVirtualConfiguration.to_software_component: {'_fields': ['_id']},
        },
        'group_by_evidence_set': True,
    },
    {
        'name': 'Virtual Configurations (clusters) with the same name linked to different ESXi components and different hosts within the AllVirtualMachines source',
        'model_class': infrastructure.ConsolidatedVirtualConfiguration,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            path_to_lansweeper_all_virtual_machines: True,
            # is linked to a ESXi software component
            paths.ConsolidatedVirtualConfiguration.to_software_component: {'name': 'esxi'},
        },
        'group_by_fields': [
            'cluster_name',
            'datacenter_name',
            'standalone_host',
        ],
        'group_by_evidence_set': True,
    },
    # Lansweeper - MAS Export
    # Consolidate across sheets (within the same evidence set)
    {
        'name': 'ESXi hosts with same name and in the same cluster',
        'model_class': infrastructure.ConsolidatedAbstractMachine,
        'filters': {
            path_to_evidence_set_type: 'lansweeper',
            paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        },
        'group_by_fields': [
            'name',
        ],
        'nonconflicting_fields': [
            'domain_name',
        ],
        'nonconflicting_related_fields': {
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component: [
                'cluster_name',
                'datacenter_name',
            ],
        },
        'group_by_evidence_set': True,
    },
]
