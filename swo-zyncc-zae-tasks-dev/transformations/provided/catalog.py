# %%
from functools import partial

from zae_data_models import provided

from transformations import base_transformers, base_validators, lookup_tables
from transformations.provided import loaders, validators

OS_VALIDATOR = {
    'os': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.operating_system.OPERATING_SYSTEMS,
        table_name='manual.operating_system.OPERATING_SYSTEMS',
    ),
}
PHYSICAL_VALIDATORS = {
    'manufacturer': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.PHYSICAL_VENDORS,
        table_name='manual.machine.PHYSICAL_VENDORS',
    ),
    'server_model': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.PHYSICAL_MODELS,
        table_name='manual.machine.PHYSICAL_MODELS',
    ),
    'cpu_type': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.cpu.MODELS,
        table_name='manual.cpu.MODELS',
    ),
}
CLOUD_VALIDATORS = {
    'cloud_cloud_provider': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.CLOUD_VENDORS,
        table_name='manual.machine.CLOUD_VENDORS',
    ),
    'cloud_instance_type_model': partial(
        base_validators.is_in_lookup_table_soft,
        table=lookup_tables.manual.machine.CLOUD_MODELS,
        table_name='manual.machine.CLOUD_MODELS',
    ),
}

TAG_TRANSFORMERS = {
    'bu_location': partial(base_transformers.make_tag, key='business_unit', provided=True, allow_none=True),
    'env': partial(base_transformers.make_tag, key='environment_designation', provided=True, allow_none=True),
}

TRANSFORMATIONS = [
    {
        'name': 'Provided data from DatabaseCompleteness',
        'model_class': provided.DatabaseCompleteness,
        'validators': {
            'edition': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.manual.oracle_database.EDITIONS,
                table_name='manual.oracle_database.EDITIONS',
            ),
            'version': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.manual.oracle_database.VERSIONS,
                table_name='manual.oracle_database.VERSIONS',
            ),
            'options': partial(
                validators.are_in_lookup_table_soft,
                table=lookup_tables.manual.oracle_database.FEATURE_OPTIONS,
                table_name='manual.oracle_database.FEATURE_OPTIONS',
            ),
            'packs': partial(
                validators.are_in_lookup_table_soft,
                table=lookup_tables.manual.oracle_database.PACK_LABELS,
                table_name='manual.oracle_database.PACK_LABELS',
            ),
            'disaster_recovery_solution': partial(
                base_validators.is_in_lookup_table_soft,
                table=lookup_tables.manual.oracle_database.DISASTER_RECOVERY,
                table_name='manual.oracle_database.DISASTER_RECOVERY',
            ),
            'machine_name': base_validators.host_name,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.database_completeness,
    },
    {
        'name': 'Provided data from FmwCompleteness',
        'model_class': provided.FmwCompleteness,
        'validators': {
            'product': validators.product_version_are_in_lookup_table,
            'application': partial(
                validators.are_in_lookup_table_soft,
                table=lookup_tables.manual.middleware.FMW_COMPLETENESS_SOFTWARE,
                table_name='manual.middleware.FMW_COMPLETENESS_SOFTWARE',
            ),
            'machine_name': base_validators.host_name,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.fmw_completeness,
    },
    # MachineCompleteness
    {
        'name': 'Machines without further details',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': None,
            'vm_partition_technology': None,
        },
        'validators': {
            'machine_name': base_validators.host_name,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_unknown_details,
    },
    {
        'name': 'Physical Machines from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': None,
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_machine,
    },
    {
        'name': 'Virtual with unknown technology from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'unknown',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_unknown_technology,
    },
    {
        'name': 'Virtual VMware from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'vmware',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_vmware,
    },
    {
        'name': 'Standalone Physical VMware from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'vmware',
            'hosted_in_datacenter__ne': None,
            'cluster': None,
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
            'hosted_in_datacenter': partial(base_transformers.make_lowercase, field_name='datacenter_name'),
        },
        'loader': loaders.machine_completeness_physical_vmware_standalone,
    },
    {
        'name': 'Physical VMware acting as standalone vCenter from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'vmware',
            'hosted_in_datacenter': None,
        },
        'validators': {
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_vmware_standalone_vcenter,
    },
    {
        'name': 'Physical VMware part of cluster from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'vmware',
            'hosted_in_datacenter__ne': None,
            'cluster__ne': None,
        },
        'validators': {
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_vmware_cluster,
    },
    {
        'name': 'Cloud ESXi from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'cloud',
            'vm_partition_technology': 'vmware',
        },
        'validators': {
            **OS_VALIDATOR,
            **CLOUD_VALIDATORS,
            'vcenter_version': partial(
                base_validators.is_one_of,
                values=lookup_tables.vmware.versions.VERSIONS,
                allow_none=True,
            ),
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_cloud_esxi_host,
    },
    {
        'name': 'Amazon EC2 or Azure from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'cloud',
            'vm_partition_technology__in': ('amazon ec2', 'azure', 'oracle cloud', 'oracle oci'),
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **CLOUD_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_cloud,
    },
    {
        'name': 'Virtual Hyper-V from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'hyper-v',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_hyperv,
    },
    {
        'name': 'Physical Hyper-V from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'hyper-v',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_hyperv,
    },
    {
        'name': 'Lpar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'lpar',
            'vm_partition_technology': 'lpar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_lpar,
    },
    {
        'name': 'Physical Lpar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'lpar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_lpar,
    },
    {
        'name': 'Virtual OVM x86 from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'ovm x86',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_ovm,
    },
    {
        'name': 'Physical OVM x86 from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'ovm x86',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_ovm,
    },
    {
        'name': 'Virtual OLKVM from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'olkvm',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            'cluster': partial(base_transformers.make_tag, key='cluster_name', provided=True, allow_none=True),
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_olkvm,
    },
    {
        'name': 'Physical OLKVM from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'olkvm',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            'cluster': partial(base_transformers.make_tag, key='cluster_name', provided=True, allow_none=True),
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_olkvm,
    },
    {
        'name': 'Non-global Solaris zone from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'non-global solaris zone',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_non_global_solaris_zone,
    },
    {
        'name': 'Global Solaris zone from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'global solaris zone',
            'host': None,
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_global_solaris_zone,
    },
    {
        'name': 'Non-Primary Domain LDOMs from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'non-primary domain',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_non_primary_domain,
    },
    {
        'name': 'Primary Domain LDOMs from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'primary domain',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_primary_domain,
    },
    {
        'name': 'Virtual Integrity VM from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'integrity vm',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_integrity_vm,
    },
    {
        'name': 'Physical Integrity VM from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'integrity vm',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_machine,
    },
    {
        'name': 'Virtual nPar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'npar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_npar,
    },
    {
        'name': 'Physical nPar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'npar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_machine,
    },
    {
        'name': 'Virtual vPar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'virtual',
            'vm_partition_technology': 'vpar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_virtual_vpar,
    },
    {
        'name': 'Physical vPar from MachineCompleteness',
        'model_class': provided.MachineCompleteness,
        'filters': {
            'type': 'physical',
            'vm_partition_technology': 'vpar',
        },
        'validators': {
            'machine_name': base_validators.host_name,
            **OS_VALIDATOR,
            **PHYSICAL_VALIDATORS,
        },
        'transformers': {
            **TAG_TRANSFORMERS,
        },
        'loader': loaders.machine_completeness_physical_machine,
    },
]
