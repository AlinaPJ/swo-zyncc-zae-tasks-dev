# %%
from enum import StrEnum, unique

from zae_data_models import (
    ALL,
    EACH,
    FROM,
    TO,
    azure_exports,
    ebs,
    files,
    fnms,
    generic,
    hardware_models,
    infrastructure,
    lansweeper,
    licensing,
    microsoft,
    oracle_db,
    products,
    provided,
    relations,
    sap,
    sccm,
    snow,
    softwareone_script,
    tag,
    tangible,
    unix,
    vmw_pcli,
    windows,
    xml_files,
)
from zae_data_models.utils import path_creator

# ---------------------------------------------------------------------------
# Helpers for genuinely dynamic paths (arguments are only known at runtime).
# Callers must never invoke ``path_creator`` directly; use one of these helpers
# instead so that all real path construction stays inside this registry.
# ---------------------------------------------------------------------------


def compose_field(path, *extras):
    """Return ``path_creator(path, *extras)`` — append field (and optional operator) to an existing path.

    Callers can pass one extra (``compose_field(path, 'id')``) or two extras to include a
    django-like lookup operator (``compose_field(path, 'name', 'like')``). This centralizes
    all dynamic path composition so ``path_creator`` never has to be called elsewhere.
    """
    return path_creator(path, *extras)


def related(relation, direction, model):
    """Return ``path_creator(relation, direction, model)`` — three-argument dynamic path."""
    return path_creator(relation, direction, model)


def consolidates_chain(consolidated_model, raw_model):
    """Path from a consolidated model to its raw source via the Consolidates relation."""
    return path_creator(
        relations.Consolidates,
        FROM,
        consolidated_model,
        relations.Consolidates,
        TO,
        raw_model,
    )


def ghost_joined_to_abstract_machine(source, direction, joined_model):
    """Ghostbuster path: ``source`` -> Proves-> joined_model -> Proves TO ConsolidatedAbstractMachine.

    Used by ``consolidation/ghostbusters/generic.py`` where ``source`` and ``direction``
    are iterated at runtime.
    """
    return path_creator(
        relations.Proves,
        FROM,
        source,
        relations.JoinedWith,
        direction,
        joined_model,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


def ghost_proves_from_source(source, target):
    """Ghostbuster path: ``Proves FROM source Proves TO target`` — dynamic source/target."""
    return path_creator(relations.Proves, FROM, source, relations.Proves, TO, target)


def raw_proves_from(model_class):
    """Path from a consolidated model back to raw records of ``model_class`` via Proves."""
    return path_creator(relations.Proves, FROM, model_class)


def is_allocated_to(target):
    """Path from a consolidated model to ``target`` via ``IsAllocatedTo``."""
    return path_creator(relations.IsAllocatedTo, TO, target)


TO_RAW_DATA = path_creator(relations.Proves, FROM, ALL)
TO_TAG = path_creator(relations.AppliesTo, FROM, tag.ConsolidatedTag)
TO_UNCONSOLIDATED = path_creator(relations.Consolidates, TO, ALL)
TO_USED_FROM = path_creator(relations.Uses, FROM, ALL)
TO_GV_INSTANCES = path_creator(relations.Proves, FROM, oracle_db.GvInstance)
TO_MICROSOFT_SQL_SERVER_HARDWARE_COMPARISON = path_creator(
    relations.Proves,
    FROM,
    snow.MicrosoftSqlServerHardwareComparison,
)
TO_AZURE_SQL_RESOURCE_PROPERTIES = path_creator(
    relations.Proves,
    FROM,
    azure_exports.ResourceProperties,
)
TO_PHYSICAL_MACHINE_VIA_MANAGING_SOFTWARE_COMPONENT = path_creator(
    relations.Manages,
    FROM,
    infrastructure.ConsolidatedSoftwareComponent,
    relations.IsOn,
    TO,
    infrastructure.ConsolidatedAbstractMachine,
    relations.IsOn,
    TO,
    tangible.ConsolidatedPhysicalMachine,
)


@unique
class ConsolidatedAbstractMachine(StrEnum):
    # Raw data
    to_raw_data = TO_RAW_DATA

    # Common
    to_software_component = path_creator(relations.IsOn, FROM, infrastructure.ConsolidatedSoftwareComponent)
    # Physical
    to_physical_machine = path_creator(relations.IsOn, TO, tangible.ConsolidatedPhysicalMachine)
    to_physical_machine_id = path_creator(relations.IsOn, TO, tangible.ConsolidatedPhysicalMachine, '_id')
    to_cpu = path_creator(
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        relations.Contains,
        TO,
        tangible.ConsolidatedCpu,
    )
    # Virtual
    to_virtual_config_from_virtual = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_virtual_config_from_software_component = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_virtual_config_from_software_component_id = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        '_id',
    )
    # VMWare
    to_vmware_config_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_vmware_virtual_configuration_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_vmware_config_from_virtual = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_vmware_virtual_configuration = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_managing_software_component_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_managed_abstract_machines_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_hosted_abstract_machines_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_hosted_abstract_machines_from_vmware_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_managing_host_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # Consolidation — managing host paths
    to_managing_host_via_virtual_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_managing_software_component_from_virtual = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # IVM
    to_ivm_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedIvmConfiguration)
    # KVM
    to_kvm_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedKvmConfiguration,
    )
    to_hvm_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedHvmVirtualConfiguration,
    )
    to_managed_kvm_config = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedKvmConfiguration,
    )
    to_managed_kvm_config_id = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedKvmConfiguration,
        '_id',
    )
    # OVM
    to_ovm_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedOvmConfiguration,
    )
    to_managed_ovm_config = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedOvmConfiguration,
    )
    to_managed_ovm_config_id = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedOvmConfiguration,
        '_id',
    )
    # HyperV
    to_hyperv_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedHypervConfiguration,
    )
    # Generic Virtual
    to_generic_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
    )
    to_generic_config_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
    )
    to_generic_config_from_virtual = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
    )
    # LDOM
    to_ldom_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedLdomConfiguration)
    to_ldom_config_id = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedLdomConfiguration, '_id')
    # Zones
    to_zone_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedZoneConfiguration)
    to_zone_config_id = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedZoneConfiguration, '_id')
    to_pset_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedZonePoolConfiguration,
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedPsetConfiguration,
    )
    to_managed_pset_config_id = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedZonePoolConfiguration,
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedPsetConfiguration,
        '_id',
    )
    # Cloud
    to_cloud_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCloudConfiguration,
    )
    # Partitioning Technologies (pars)
    to_lpar_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedLparConfiguration)
    to_lpar_config_id = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedLparConfiguration, '_id')
    to_wpar_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedWparConfiguration)
    to_npar_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedNparConfiguration)
    to_vpar_config = path_creator(relations.RefersTo, FROM, infrastructure.ConsolidatedVparConfiguration)
    # Completeness / provenance
    to_db_completeness = path_creator(relations.Proves, FROM, provided.DatabaseCompleteness)
    to_fmw_completeness = path_creator(relations.Proves, FROM, provided.FmwCompleteness)
    to_hardware_infrastructure = path_creator(relations.Proves, FROM, provided.HardwareInfrastructure)
    to_machine_completeness = path_creator(relations.Proves, FROM, provided.MachineCompleteness)
    to_raw_abstract_machine = path_creator(relations.Proves, FROM, generic.RawAbstractMachine)
    # Products / licensing
    to_db_instance = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_licensable_product = path_creator(
        relations.BelongsTo,
        FROM,
        products.SoftwareProduct,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_licensable_unit = path_creator(
        relations.BelongsTo,
        FROM,
        licensing.LicensableUnit,
    )
    to_software_product_via_db_feature = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_software_component = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    # Tags
    to_tag = TO_TAG
    to_managing_host_via_zone_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_managing_host_via_ldom_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLdomConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # KVM — CPU via virtual config managed software component
    to_cpu_for_virtual_config_via_managing_software_component = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        relations.Contains,
        TO,
        tangible.ConsolidatedCpu,
    )
    # Solaris Zones — CPU via zone config managed software component
    to_cpu_for_zone_via_managing_software_component = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        relations.Contains,
        TO,
        tangible.ConsolidatedCpu,
    )
    # Solaris Zones — CPU via zone config managed software component and ldom
    to_cpu_for_zone_via_managing_software_component_and_ldom = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLdomConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        relations.Contains,
        TO,
        tangible.ConsolidatedCpu,
    )
    # Generic Virtual — machine reachable via host's software component
    to_generic_virtualization_machine = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # LDOM abstract machine reachable from primary ldom machine
    to_ldom_abstract_machine = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLdomConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedLdomConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # LPAR — cpu pool configuration
    to_lpar_cpu_pool_configuration = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLparConfiguration,
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedCpuPoolConfiguration,
    )
    # LPAR — physical machine via lpar configuration
    to_lpar_physical_machine = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLparConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )
    # Provenance — specific evidence types
    to_oakcli_validate = path_creator(relations.Proves, FROM, unix.OakcliValidate)
    to_ovs_agent_log = path_creator(relations.Proves, FROM, unix.OvsAgentLog)
    to_unix_ps = path_creator(relations.Proves, FROM, unix.Ps)
    to_win32_process = path_creator(relations.Proves, FROM, windows.Win32Process)
    # Consolidation abstract_machine catalog — filter/grouping variants
    to_software_component_name = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        'name',
    )
    to_evidence_file_identified_type_in = path_creator(
        relations.Proves,
        FROM,
        ALL,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        'identified_type',
        'in',
    )
    to_evidence_file_identified_evidence_set_type_in = path_creator(
        relations.Proves,
        FROM,
        ALL,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        'identified_evidence_set_type',
        'in',
    )
    to_each_virtual_config_from_software_component = path_creator(
        EACH,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_vmw_cluster_via_virtual_machine_and_vm_host = path_creator(
        relations.Proves,
        FROM,
        vmw_pcli.Virtualmachine,
        relations.Contains,
        FROM,
        vmw_pcli.Vmhost,
        relations.Contains,
        FROM,
        vmw_pcli.Cluster,
    )
    to_fnms_inventory_device = path_creator(relations.Proves, FROM, fnms.InventoryDevice)
    to_snow_all_computers = path_creator(relations.Proves, FROM, snow.AllComputers)
    to_snow_files_per_computer = path_creator(relations.Proves, FROM, snow.FilesPerComputer)
    to_snow_all_java_installations = path_creator(relations.Proves, FROM, snow.AllJavaInstallations)
    to_swo_java_installations = path_creator(relations.Proves, FROM, softwareone_script.JavaInstallations)
    to_fnms_cloud_service_provider = path_creator(relations.Proves, FROM, fnms.CloudServiceProvider)
    to_fnms_virtual_devices_and_clusters = path_creator(relations.Proves, FROM, fnms.VirtualDevicesAndClusters)
    to_sccm_vgs_computer_system = path_creator(relations.Proves, FROM, sccm.VGsComputerSystem)
    to_sccm_vr_system = path_creator(relations.Proves, FROM, sccm.VRSystem)
    to_snow_all_virtual_servers = path_creator(relations.Proves, FROM, snow.AllVirtualServers)
    to_snow_physical_and_virtual_servers_per_datacenter = path_creator(
        relations.Proves,
        FROM,
        snow.PhysicalAndVirtualServersPerDatacenter,
    )
    to_snow_deployment_check = path_creator(relations.Proves, FROM, snow.DeploymentCheck)
    to_snow_microsoft_sql_server_hardware_comparison = path_creator(
        relations.Proves,
        FROM,
        snow.MicrosoftSqlServerHardwareComparison,
    )
    to_azure_sql_resource_properties = path_creator(relations.Proves, FROM, azure_exports.ResourceProperties)
    to_oracle_mgmt_fu_statistics = path_creator(relations.Proves, FROM, oracle_db.MgmtFuStatistics)
    to_oracle_dba_feature_usage_statistics = path_creator(
        relations.Proves,
        FROM,
        oracle_db.DbaFeatureUsageStatistics,
    )
    to_oracle_dual = path_creator(relations.Proves, FROM, oracle_db.Dual)
    to_unix_date = path_creator(relations.Proves, FROM, unix.Date)
    to_processed_metadata = path_creator(
        relations.Proves,
        FROM,
        ALL,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        generic.ProcessedMetadata,
    )
    # Software product (BelongsTo only — no Covers hop, distinct from to_licensable_product)
    to_software_product = path_creator(relations.BelongsTo, FROM, products.SoftwareProduct)
    to_host_machine_via_virtual_configuration_has_relation = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # Zone configuration via software component
    to_zone_config_via_software_component = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedZoneConfiguration,
    )
    # Hyper-V configuration via host's software component
    to_hyperv_config_from_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedHypervConfiguration,
    )
    # Hyper-V — abstract machines hosted on a Hyper-V host
    to_hosted_abstract_machines_from_hyperv_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedHypervConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    # Lansweeper
    to_lansweeper_all_devices = path_creator(relations.Proves, FROM, lansweeper.AllDevices)
    to_lansweeper_all_sql_servers = path_creator(relations.Proves, FROM, lansweeper.AllSqlServers)
    # ESXi host — software components on VMs hosted via VMware virtual configuration
    to_hosted_software_components_from_vmware_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # Hyper-V host — software components on VMs hosted via Hyper-V configuration
    to_hosted_software_components_from_hyperv_host = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedHypervConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # Consolidation
    to_unconsolidated_machines = path_creator(relations.Consolidates, TO, infrastructure.AbstractMachine)
    # Identification utils — EACH-prefixed filter variants
    to_each_vmware_config_from_virtual = path_creator(
        EACH,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_each_ovm_config = path_creator(
        EACH,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedOvmConfiguration,
    )
    to_each_kvm_config = path_creator(
        EACH,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedKvmConfiguration,
    )
    to_each_hyperv_config = path_creator(
        EACH,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedHypervConfiguration,
    )
    to_each_software_component_name_ne = path_creator(
        EACH,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        'name__ne',
    )
    to_cloud_config_provider = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCloudConfiguration,
        'provider',
    )
    to_cloud_config_provider_notin = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCloudConfiguration,
        'provider__notin',
    )
    to_cloud_config_family_like = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCloudConfiguration,
        'family__like',
    )
    # Identification utils — host lookup from a guest machine
    to_generic_host_via_generic_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_hyperv_host_via_hyperv_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedHypervConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_esxi_host_via_vmware_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_ivm_host_via_ivm_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedIvmConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_vpar_host_via_vpar_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVparConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


CONSOLIDATION_EXCLUSIVE_ABSTRACT_MACHINE_PATHS = {
    'to_licensable_product',
    'to_licensable_unit',
    # Consolidated-only product relations.
    'to_software_product',
    'to_software_product_via_db_feature',
    'to_software_product_via_software_component',
    # Consolidation-only traversal.
    'to_unconsolidated_machines',
}


AbstractMachine = StrEnum(
    'AbstractMachine',
    {
        path.name: path.replace('consolidated_', '')
        for path in ConsolidatedAbstractMachine
        if path.name not in CONSOLIDATION_EXCLUSIVE_ABSTRACT_MACHINE_PATHS and not path.name.endswith('_id')
    },
)


@unique
class ConsolidatedPhysicalMachine(StrEnum):
    to_cpu = path_creator(relations.Contains, TO, tangible.ConsolidatedCpu)
    to_physical_configuration = path_creator(relations.Has, TO, infrastructure.ConsolidatedPhysicalConfiguration)
    to_physical_machine_model = path_creator(relations.Identifies, FROM, hardware_models.PhysicalMachineModel)
    to_cpu_pool_configuration_id = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCpuPoolConfiguration,
        '_id',
    )
    to_errpt = path_creator(relations.Proves, FROM, unix.Errpt)


CONSOLIDATION_EXCLUSIVE_PHYSICAL_MACHINE_PATHS = {
    'to_cpu_pool_configuration_id',
    'to_physical_machine_model',
}


PhysicalMachine = StrEnum(
    'PhysicalMachine',
    {
        path.name: path.replace('consolidated_', '')
        for path in ConsolidatedPhysicalMachine
        if path.name not in CONSOLIDATION_EXCLUSIVE_PHYSICAL_MACHINE_PATHS and not path.name.endswith('_id')
    },
)


class ConsolidatedZoneConfiguration(StrEnum):
    to_zone_pool_configuration = path_creator(
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedZonePoolConfiguration,
    )
    to_abstract_machine = path_creator(
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedVirtualConfiguration(StrEnum):
    to_vmware_configuration = path_creator(
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
    )
    to_generic_virtual_configuration = path_creator(
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedGenericVirtualConfiguration,
    )
    to_hvm_configuration = path_creator(
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedHvmVirtualConfiguration,
    )
    to_ovm_configuration = path_creator(
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedOvmConfiguration,
    )
    to_kvm_configuration = path_creator(
        relations.IsA,
        FROM,
        infrastructure.ConsolidatedKvmConfiguration,
    )
    to_abstract_machine = path_creator(
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_software_components_on_referred_machines = path_creator(
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_abstract_machine_via_software_component = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_software_component = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_managing_software_component = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_abstract_machine_via_managing_software_component = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedSoftwareComponent(StrEnum):
    to_unconsolidated = path_creator(relations.Consolidates, TO, infrastructure.SoftwareComponent)
    to_abstract_machine = path_creator(
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_physical_machine_via_abstract_machine = path_creator(
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )
    to_db_instance = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_virtual_configuration = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_managed_abstract_machine = path_creator(
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_product = path_creator(
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_managed_ldom_configuration = path_creator(
        relations.Manages,
        TO,
        infrastructure.ConsolidatedLdomConfiguration,
    )
    to_managed_virtual_configuration = path_creator(
        relations.Manages,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_abstract_machine_id = path_creator(relations.IsOn, TO, infrastructure.ConsolidatedAbstractMachine, '_id')
    to_application_via_wbl_domain = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.IsAllocatedTo,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_application_via_ias_instance = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedIasInstance,
        relations.IsAllocatedTo,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_application_via_uses = path_creator(relations.Uses, FROM, infrastructure.ConsolidatedSoftwareComponent)
    to_wbl_cluster = path_creator(relations.IsAllocatedTo, TO, infrastructure.ConsolidatedWblCluster)
    to_wbl_instance = path_creator(relations.IsAllocatedTo, TO, infrastructure.ConsolidatedWblInstance)
    to_wbl_domain = path_creator(relations.Has, TO, infrastructure.ConsolidatedWblDomain)
    to_ias_instance = path_creator(relations.Has, TO, infrastructure.ConsolidatedIasInstance)
    to_wbl_domain_via_is_allocated_to = path_creator(
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
    )
    to_ias_instance_via_is_allocated_to = path_creator(
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedIasInstance,
    )
    to_fnms_application = path_creator(relations.Proves, FROM, fnms.Application)
    to_fnms_oracle_java_worksheet = path_creator(relations.Proves, FROM, fnms.OracleJavaWorksheet)
    to_fnms_evidence_properties = path_creator(relations.Proves, FROM, fnms.EvidenceProperties)
    to_sccm_v_gs_software_file = path_creator(relations.Proves, FROM, sccm.VGsSoftwareFile)
    to_generic_file = path_creator(relations.Proves, FROM, generic.File)
    to_generic_raw_software_component = path_creator(relations.Proves, FROM, generic.RawSoftwareComponent)
    to_sccm_v_gs_software_product = path_creator(relations.Proves, FROM, sccm.VGsSoftwareProduct)
    to_sccm_v_add_remove_programs = path_creator(relations.Proves, FROM, sccm.VAddRemovePrograms)


SoftwareComponent = StrEnum(
    'SoftwareComponent',
    {path.name: path.replace('consolidated_', '') for path in ConsolidatedSoftwareComponent},
)


@unique
class OracleDbGvInstance(StrEnum):
    to_v_instance = path_creator(
        relations.Proves,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Proves,
        FROM,
        oracle_db.VInstance,
    )


@unique
class ConsolidatedDatabase(StrEnum):
    to_container_database = path_creator(
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
    )
    to_db_feature = path_creator(
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
    )
    to_pluggable_database = path_creator(
        relations.Contains,
        TO,
        infrastructure.ConsolidatedDatabase,
    )
    to_software_product_via_db_feature = path_creator(
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_recovery_instance_and_db_feature = path_creator(
        relations.BacksUp,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_recovery_instance_and_oem_feature = path_creator(
        relations.BacksUp,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_oem_feature = path_creator(
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_pluggable_db_and_oem_feature = path_creator(
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_ebs = path_creator(
        relations.Uses,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_component = path_creator(
        relations.Uses,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # copy_features paths
    to_backed_up_database = path_creator(relations.BacksUp, TO, infrastructure.ConsolidatedDatabase)
    to_db_instance_via_is_connected = path_creator(
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_backup_db_features = path_creator(
        relations.BacksUp,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
    )
    to_backup_oem_features = path_creator(
        relations.BacksUp,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
    )
    to_database_software_component = path_creator(
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_primary_database_software_component = path_creator(
        relations.BacksUp,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class ConsolidatedDbFeatureCopy(StrEnum):
    """Paths used when copying db-feature relations onto disaster-recovery databases."""

    to_db_features_related = path_creator(relations.Uses, FROM, infrastructure.ConsolidatedDbFeature)
    to_software_components_related = path_creator(
        relations.Uses,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class ConsolidatedRequiredLicense(StrEnum):
    to_consumption = path_creator(
        relations.Covers,
        FROM,
        licensing.Consumption,
    )
    to_counterpart_consumption = path_creator(
        relations.Excludes,
        TO,
        licensing.RequiredLicense,
        relations.Covers,
        FROM,
        licensing.Consumption,
    )
    to_software_product = path_creator(relations.Quantifies, TO, products.SoftwareProduct)
    to_tag = path_creator(
        relations.Quantifies,
        TO,
        products.SoftwareProduct,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.AppliesTo,
        FROM,
        tag.ConsolidatedTag,
    )


@unique
class ConsolidatedDbInstance(StrEnum):
    to_database = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
    )
    to_multitenant_databases = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        TO,
        infrastructure.ConsolidatedDatabase,
    )
    to_software_component = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_abstract_machine = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_software_product_via_oem_feature = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_rac_instances = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_gv_instances = TO_GV_INSTANCES
    to_dba_objects = path_creator(
        relations.Proves,
        FROM,
        oracle_db.DbaObjects,
    )
    to_ebs = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Uses,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_component_via_database = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Uses,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_in_mem_feature_non_mt = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
    )
    to_in_mem_feature_mt = path_creator(
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
    )
    to_oem_features = path_creator(relations.Manages, FROM, infrastructure.ConsolidatedOemFeature)
    to_database_completeness = path_creator(relations.Proves, FROM, provided.DatabaseCompleteness)


@unique
class ConsolidatedCpu(StrEnum):
    to_physical_machine = path_creator(
        relations.Contains,
        FROM,
        tangible.ConsolidatedPhysicalMachine,
    )
    to_cpu_model = path_creator(relations.Identifies, FROM, hardware_models.CpuModel)
    to_numa_nodes = path_creator(
        relations.Has,
        TO,
        tangible.ConsolidatedNumaNode,
    )
    to_cpu_configuration = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedCpuConfiguration,
    )


@unique
class ConsolidatedModel(StrEnum):
    to_evidence_files_from_raw_data = path_creator(
        relations.Proves,
        FROM,
        ALL,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
    )


@unique
class SoftwareProduct(StrEnum):
    to_abstract_machine = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_abstract_machine_via_software_component = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_software_component = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_product = path_creator(
        relations.Covers,
        TO,
        products.SoftwareProduct,
    )
    to_db_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
    )
    to_db_instance_via_software_component = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_db_instance_via_db_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_contained_database = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
    )
    to_db_instance_via_oem_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedOemFeature,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_physical_machine_number_of_sockets_gt = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        'number_of_sockets',
        'gt',
    )
    to_vmware_host_physical_machine_number_of_sockets_gt = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
        'number_of_sockets',
        'gt',
    )
    to_abstract_machine_number_of_logical_processors_gt = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        'number_of_logical_processors',
        'gt',
    )
    to_database_edition_via_db_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        'edition',
        'in',
    )
    to_database_edition_via_oem_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedOemFeature,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        'edition',
        'in',
    )


@unique
class RawDataRecord(StrEnum):
    to_evidence_files = path_creator(relations.FoundIn, TO, files.EvidenceFile)


@unique
class FnmsEvidenceProperties(StrEnum):
    to_inventory_device = path_creator(relations.JoinedWith, TO, fnms.InventoryDevice)


@unique
class RawSoftwareComponent(StrEnum):
    to_raw_abstract_machine = path_creator(relations.JoinedWith, TO, generic.RawAbstractMachine)


class DatabaseCompleteness(StrEnum):
    to_abstract_machine_id = path_creator(relations.Proves, TO, infrastructure.ConsolidatedAbstractMachine, '_id')
    to_db_instance_id = path_creator(relations.Proves, TO, infrastructure.ConsolidatedDbInstance, '_id')
    to_database_id = path_creator(relations.Proves, TO, infrastructure.ConsolidatedDatabase, '_id')


class MachineCompleteness(StrEnum):
    to_abstract_machine = path_creator(relations.Proves, TO, infrastructure.ConsolidatedAbstractMachine)
    to_abstract_machine_id = path_creator(relations.Proves, TO, infrastructure.ConsolidatedAbstractMachine, '_id')


class FmwCompleteness(StrEnum):
    to_abstract_machine_id = path_creator(relations.Proves, TO, infrastructure.ConsolidatedAbstractMachine, '_id')


@unique
class ConsolidatedZonePoolConfiguration(StrEnum):
    to_pset_configuration = path_creator(
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedPsetConfiguration,
    )
    to_abstract_machine = path_creator(
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class Resource(StrEnum):
    to_resource_group = path_creator(relations.Contains, FROM, azure_exports.ResourceGroup)
    to_resource_properties = path_creator(relations.BelongsTo, FROM, azure_exports.ResourceProperties)


@unique
class ResourceGroup(StrEnum):
    to_subscription = path_creator(relations.Contains, FROM, azure_exports.Subscription)


@unique
class Subscription(StrEnum):
    to_subscription_properties = path_creator(relations.BelongsTo, FROM, azure_exports.SubscriptionProperties)


@unique
class ConsolidatedDbFeature(StrEnum):
    to_software_component = path_creator(relations.Uses, FROM, infrastructure.ConsolidatedSoftwareComponent)
    to_database = path_creator(relations.BelongsTo, TO, infrastructure.ConsolidatedDatabase)
    to_dba_objects = path_creator(relations.Proves, FROM, oracle_db.DbaObjects)
    to_database_completeness = path_creator(relations.Proves, FROM, provided.DatabaseCompleteness)
    to_primary_database_via_backs_up = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.BacksUp,
        FROM,
        infrastructure.ConsolidatedDatabase,
    )
    to_dba_objects_via_primary_database = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.BacksUp,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Proves,
        FROM,
        oracle_db.DbaObjects,
    )


@unique
class LicensableUnit(StrEnum):
    to_machine_or_individual = path_creator(relations.BelongsTo, TO, ALL)
    to_product_via_machine_or_individual = path_creator(
        relations.BelongsTo,
        TO,
        ALL,
        relations.BelongsTo,
        FROM,
        products.SoftwareProduct,
    )
    to_product_via_abstract_machine = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.BelongsTo,
        FROM,
        products.SoftwareProduct,
    )
    to_metric_calculation_message = path_creator(relations.BelongsTo, FROM, licensing.MetricCalculationMessage)


@unique
class ConsolidatedEbsUser(StrEnum):
    to_login = path_creator(relations.Creates, TO, infrastructure.ConsolidatedEbsLogin)
    to_available_responsibilities = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedEbsAuthorization,
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedEbsResponsibility,
    )
    to_fnd_user = path_creator(relations.Proves, FROM, ebs.FndUser)


@unique
class ConsolidatedEbsResponsibility(StrEnum):
    to_logins = path_creator(relations.Accesses, FROM, infrastructure.ConsolidatedEbsLogin)
    to_application = path_creator(relations.IsPartOf, TO, infrastructure.ConsolidatedEbsApplication)
    to_authorization = path_creator(relations.IsAuthorizedToUse, FROM, infrastructure.ConsolidatedEbsAuthorization)
    to_fnd_responsibility = path_creator(relations.Proves, FROM, ebs.FndResponsibility)
    to_fnd_responsibility_tl = path_creator(relations.Proves, FROM, ebs.FndResponsibilityTl)


@unique
class ConsolidatedEbsAuthorization(StrEnum):
    to_user_id = path_creator(relations.Has, FROM, infrastructure.ConsolidatedEbsUser, '_id')
    to_individual = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedEbsUser,
        relations.Uses,
        FROM,
        tangible.ConsolidatedIndividual,
    )


@unique
class ConsolidatedEbsApplication(StrEnum):
    to_product_via_responsibility = path_creator(
        relations.IsPartOf,
        FROM,
        infrastructure.ConsolidatedEbsResponsibility,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )


@unique
class ConsolidatedLparConfiguration(StrEnum):
    to_cpu_pool_configuration = path_creator(
        relations.PointsTo,
        TO,
        infrastructure.ConsolidatedCpuPoolConfiguration,
    )


@unique
class ConsolidatedGenericVirtualConfiguration(StrEnum):
    to_software_component = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class ConsolidatedConsumption(StrEnum):
    to_required_license = path_creator(relations.Covers, TO, licensing.RequiredLicense)
    to_entitlement = path_creator(relations.Covers, FROM, licensing.EntitlementSummary)
    to_required_license_level = path_creator(relations.Covers, TO, licensing.RequiredLicense, 'level')
    to_entitlement_metric_extended_in = path_creator(
        relations.Covers,
        FROM,
        licensing.EntitlementSummary,
        'metric_extended',
        'in',
    )
    to_tag_via_required_license = path_creator(
        relations.Covers,
        TO,
        licensing.RequiredLicense,
        relations.Quantifies,
        TO,
        products.SoftwareProduct,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.AppliesTo,
        FROM,
        tag.ConsolidatedTag,
    )


# ---------------------------------------------------------------------------
# Ghostbuster paths: from raw-source models to consolidated targets. Used by
# consolidation/ghostbusters/*.py to declare `path_to_destination` and
# origin/destination filters when the raw source cannot be a plain
# ``origin_source`` (e.g. it needs a JoinedWith hop).
# ---------------------------------------------------------------------------


@unique
class GhostToAbstractMachine(StrEnum):
    from_lansweeper_all_software = path_creator(
        relations.Proves,
        FROM,
        lansweeper.AllSoftware,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_snow_applications_per_computer = path_creator(
        relations.Proves,
        FROM,
        snow.ApplicationsPerComputer,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_sccm_v_add_remove_programs = path_creator(
        relations.Proves,
        FROM,
        sccm.VAddRemovePrograms,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_sccm_v_gs_software_product = path_creator(
        relations.Proves,
        FROM,
        sccm.VGsSoftwareProduct,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_sccm_v_gs_software_file = path_creator(
        relations.Proves,
        FROM,
        sccm.VGsSoftwareFile,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_fnms_inventory_device = path_creator(
        relations.Proves,
        FROM,
        fnms.InventoryDevice,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_fnms_application_via_inventory_device = path_creator(
        relations.Proves,
        FROM,
        fnms.Application,
        relations.JoinedWith,
        FROM,
        fnms.InventoryDevice,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_fnms_evidence_properties_via_inventory_device = path_creator(
        relations.Proves,
        FROM,
        fnms.EvidenceProperties,
        relations.JoinedWith,
        TO,
        fnms.InventoryDevice,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    from_fnms_installation_via_inventory_device = path_creator(
        relations.Proves,
        FROM,
        fnms.Installation,
        relations.JoinedWith,
        FROM,
        fnms.InventoryDevice,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class GhostToPhysicalMachine(StrEnum):
    from_fnms_inventory_device = path_creator(
        relations.Proves,
        FROM,
        fnms.InventoryDevice,
        relations.Proves,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )
    from_generic_raw_cpu_via_raw_physical_machine = path_creator(
        relations.Proves,
        FROM,
        generic.RawCpu,
        relations.JoinedWith,
        FROM,
        generic.RawPhysicalMachine,
        relations.Proves,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )


@unique
class GhostToVirtualConfiguration(StrEnum):
    from_vmw_pcli_virtualmachine_via_vmhost = path_creator(
        relations.Proves,
        FROM,
        vmw_pcli.Virtualmachine,
        relations.Contains,
        FROM,
        vmw_pcli.Vmhost,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )


@unique
class GhostToSapSystem(StrEnum):
    from_sap_measurement_statistics_via_evidence_file = path_creator(
        relations.Proves,
        FROM,
        sap.MeasurementStatistics,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        sap.SystemConfiguration,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedSapSystem,
    )


@unique
class GhostToSoftwareComponent(StrEnum):
    from_oracle_db_mgmt_licensed_targets_via_mgmt_targets = path_creator(
        relations.Proves,
        FROM,
        oracle_db.MgmtLicensedTargets,
        relations.JoinedWith,
        TO,
        oracle_db.MgmtTargets,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    from_oracle_db_mgmt_license_definitions_via_mgmt_targets = path_creator(
        relations.Proves,
        FROM,
        oracle_db.MgmtLicenseDefinitions,
        relations.JoinedWith,
        TO,
        oracle_db.MgmtTargets,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class GhostToDbInstance(StrEnum):
    from_oracle_db_mgmt_licensed_targets_via_mgmt_targets = path_creator(
        relations.Proves,
        FROM,
        oracle_db.MgmtLicensedTargets,
        relations.JoinedWith,
        TO,
        oracle_db.MgmtTargets,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    from_oracle_db_mgmt_license_definitions_via_mgmt_targets = path_creator(
        relations.Proves,
        FROM,
        oracle_db.MgmtLicenseDefinitions,
        relations.JoinedWith,
        TO,
        oracle_db.MgmtTargets,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )


@unique
class GhostToWblDomain(StrEnum):
    from_xml_files_xpath_matched_via_evidence_file = path_creator(
        relations.Proves,
        FROM,
        xml_files.XpathMatched,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        xml_files.XpathMatched,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedWblDomain,
    )


@unique
class GhostToIasInstance(StrEnum):
    from_xml_files_xpath_matched_via_evidence_file = path_creator(
        relations.Proves,
        FROM,
        xml_files.XpathMatched,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        xml_files.XpathMatched,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedIasInstance,
    )


@unique
class XmlFilesXpathMatched(StrEnum):
    # Filter: identify raw XpathMatched records by their `code` field.
    to_code = path_creator(relations.Proves, FROM, xml_files.XpathMatched, 'code')


# Contains-to-Database filter used in ghostbusters/oracle_db.py to exclude
# origin records that already belong to a ConsolidatedDatabase.
CONTAINED_IN_CONSOLIDATED_DATABASE = path_creator(
    relations.Contains,
    TO,
    infrastructure.ConsolidatedDatabase,
)


# ---------------------------------------------------------------------------
# Individuals & SAP paths used by consolidation catalogs and SAP reports.
# ---------------------------------------------------------------------------


@unique
class ConsolidatedIndividual(StrEnum):
    to_sap_user = path_creator(relations.Uses, TO, infrastructure.ConsolidatedSapUser)
    to_ebs_user = path_creator(relations.Uses, TO, infrastructure.ConsolidatedEbsUser)
    to_entra_id_account = path_creator(relations.Uses, TO, infrastructure.ConsolidatedEntraIdAccount)
    to_software_product = path_creator(relations.BelongsTo, FROM, products.SoftwareProduct)


@unique
class ConsolidatedSapSystem(StrEnum):
    to_installation = path_creator(relations.Contains, FROM, infrastructure.ConsolidatedSapInstallation)


@unique
class ConsolidatedSapEngine(StrEnum):
    to_usages = path_creator(relations.Accesses, FROM, infrastructure.ConsolidatedSapUsage)


@unique
class ConsolidatedSapUsage(StrEnum):
    to_instance = path_creator(relations.Creates, FROM, infrastructure.ConsolidatedSapInstance)


@unique
class ConsolidatedSapInstance(StrEnum):
    to_system = path_creator(relations.Has, FROM, infrastructure.ConsolidatedSapSystem)


@unique
class ConsolidatedSapUser(StrEnum):
    to_license_type = path_creator(relations.IsAllocatedTo, FROM, infrastructure.ConsolidatedSapLicenseType)
    to_sap_system = path_creator(
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedSapInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSapSystem,
    )
    to_authorization = path_creator(relations.Has, TO, infrastructure.ConsolidatedSapAuthorization)
    to_product_via_authorization = path_creator(
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedSapRole,
        relations.IsAuthorizedFor,
        TO,
        infrastructure.ConsolidatedSapTransaction,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )


@unique
class ConsolidatedSapAuthorization(StrEnum):
    to_individual = path_creator(
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSapUser,
        relations.Uses,
        FROM,
        tangible.ConsolidatedIndividual,
    )


# ---------------------------------------------------------------------------
# Post-consolidation paths starting from any raw record proven by a
# consolidated abstract machine. Used by consolidation/reports/running_processes.
# ---------------------------------------------------------------------------

TO_EVIDENCE_FILE_VIA_RAW_DATA = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
)
TO_EVIDENCE_SET_VIA_RAW_DATA = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
    relations.Contains,
    FROM,
    files.EvidenceSet,
)


@unique
class ConsolidatedTag(StrEnum):
    to_tagged_records = path_creator(relations.AppliesTo, TO, ALL)
    to_abstract_machine = path_creator(relations.AppliesTo, TO, infrastructure.ConsolidatedAbstractMachine)


@unique
class ConsolidatedDbFeatureSanity(StrEnum):
    """Paths from a ConsolidatedDbFeature used by consolidation sanity checks."""

    to_db_instance_non_mt = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )
    to_db_instance_mt = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
    )


@unique
class ConsolidatedEntraIdAccount(StrEnum):
    to_individual = path_creator(relations.Uses, FROM, tangible.ConsolidatedIndividual)
    to_assigned_products = path_creator(
        relations.IsAllocatedTo,
        FROM,
        infrastructure.ConsolidatedMicrosoftAssignedProduct,
    )
    to_usage = path_creator(relations.Creates, TO, infrastructure.ConsolidatedUsage)
    to_feature_name = path_creator(
        relations.Accesses,
        TO,
        infrastructure.ConsolidatedFeature,
        'name',
    )
    to_online_component = path_creator(
        relations.Creates,
        TO,
        infrastructure.ConsolidatedUsage,
        relations.Accesses,
        TO,
        infrastructure.ConsolidatedOnlineComponent,
    )
    to_web_component = path_creator(
        relations.Creates,
        TO,
        infrastructure.ConsolidatedUsage,
        relations.Accesses,
        TO,
        infrastructure.ConsolidatedWebComponent,
    )
    to_software_component_name = path_creator(
        relations.Accesses,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
        'name',
    )
    to_o365_activation_user_detail = path_creator(relations.Proves, FROM, microsoft.O365ActivationUserDetail)
    to_o365_active_user = path_creator(relations.Proves, FROM, microsoft.O365ActiveUser)
    to_proplus_usage_user = path_creator(relations.Proves, FROM, microsoft.ProplusUsageUser)
    to_mailbox_usage = path_creator(relations.Proves, FROM, microsoft.MailboxUsage)
    to_onedrive_usage = path_creator(relations.Proves, FROM, microsoft.OnedriveUsageAccount)
    to_microsoft_user = path_creator(relations.Proves, FROM, microsoft.User)
    to_project_activity_user = path_creator(relations.Proves, FROM, microsoft.ProjectActivityUser)
    to_visio_usage = path_creator(relations.Proves, FROM, microsoft.VisioUsage)
    to_copilot_activity = path_creator(relations.Proves, FROM, microsoft.CoPilotActivityUserDetail)


@unique
class ConsolidatedLdomConfiguration(StrEnum):
    to_managed_abstract_machine_via_software_component = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_managing_software_component = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_abstract_machine = path_creator(
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


# ---------------------------------------------------------------------------
# Evidence-file filter variants used by consolidation catalogs. Because they
# start with ``Proves FROM ALL`` they are model-agnostic and can be applied on
# any consolidated model that has proven raw records.
# ---------------------------------------------------------------------------

TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
    'identified_evidence_set_type',
)
TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NE = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
    'identified_evidence_set_type',
    'ne',
)
TO_EVIDENCE_FILE_IDENTIFIED_EVIDENCE_SET_TYPE_NOTIN = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
    'identified_evidence_set_type',
    'notin',
)
TO_EVIDENCE_FILE_IDENTIFIED_TYPE_NOTIN = path_creator(
    relations.Proves,
    FROM,
    ALL,
    relations.FoundIn,
    TO,
    files.EvidenceFile,
    'identified_type',
    'notin',
)


# ---------------------------------------------------------------------------
# Additional class-specific paths used by consolidation catalog/base.py.
# ---------------------------------------------------------------------------


@unique
class ConsolidatedSoftwareComponentBase(StrEnum):
    """Extra paths from a ConsolidatedSoftwareComponent used by consolidation.catalogs.base."""

    to_db_instance_name_ne = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
        'name__ne',
    )
    to_virtual_configuration = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_managed_zone_configuration_and_abstract_machine = path_creator(
        relations.Manages,
        TO,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_managed_zone_configuration = path_creator(
        relations.Manages,
        TO,
        infrastructure.ConsolidatedZoneConfiguration,
    )
    to_abstract_machine_via_is_on_to_from_sc = path_creator(
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class ConsolidatedDatabaseBase(StrEnum):
    to_container_database = path_creator(relations.Contains, FROM, infrastructure.ConsolidatedDatabase)


@unique
class ConsolidatedDbFeatureBase(StrEnum):
    to_database_via_belongs_to = path_creator(relations.BelongsTo, TO, infrastructure.ConsolidatedDatabase)


@unique
class ConsolidatedPhysicalMachineBase(StrEnum):
    to_abstract_machine = path_creator(relations.IsOn, FROM, infrastructure.ConsolidatedAbstractMachine)
    to_abstract_machine_via_ldom = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedAbstractMachine,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedLdomConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_virtual_config_via_abstract_machine = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedAbstractMachine,
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_virtual_config_via_software_component = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_managed_abstract_machine_via_software_component_and_virtual_config = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedZonePoolConfigurationBase(StrEnum):
    to_zone_configuration = path_creator(
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
    )
    to_abstract_machine_via_zone_config = path_creator(
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedPsetConfigurationBase(StrEnum):
    to_zone_pool_configuration = path_creator(
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZonePoolConfiguration,
    )
    to_abstract_machine_via_zone_hierarchy = path_creator(
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZonePoolConfiguration,
        relations.PointsTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedCpuPoolConfigurationBase(StrEnum):
    to_physical_machine = path_creator(relations.RefersTo, TO, tangible.ConsolidatedPhysicalMachine)


@unique
class ConsolidatedNparConfigurationBase(StrEnum):
    to_physical_machine_via_abstract_machine = path_creator(
        relations.RefersTo,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )


# ---------------------------------------------------------------------------
# Paths used by consolidation.catalogs.relatives (grouped by target model).
# ---------------------------------------------------------------------------


@unique
class ConsolidatedSoftwareComponentRelatives(StrEnum):
    """Extra paths from a ConsolidatedSoftwareComponent used by relatives catalog."""

    to_virtual_config_via_managing_and_managed = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_virtual_config_via_managed_and_managing = path_creator(
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_vmware_config_via_vm_host = path_creator(
        relations.Proves,
        FROM,
        vmw_pcli.Defaultviserver,
        relations.Contains,
        TO,
        vmw_pcli.Vmhost,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
    )


@unique
class ConsolidatedAbstractMachineRelatives(StrEnum):
    to_physical_machine_via_vmware = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVmwareVirtualConfiguration,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        relations.IsOn,
        TO,
        tangible.ConsolidatedPhysicalMachine,
    )
    to_virtual_config_via_virtual_machine_and_vm_host = path_creator(
        relations.Proves,
        FROM,
        vmw_pcli.Virtualmachine,
        relations.Contains,
        FROM,
        vmw_pcli.Vmhost,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )
    to_abstract_machine_via_virtual_machine_and_vm_host = path_creator(
        relations.Proves,
        FROM,
        vmw_pcli.Virtualmachine,
        relations.Contains,
        FROM,
        vmw_pcli.Vmhost,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


@unique
class ConsolidatedSapRole(StrEnum):
    to_authorized_sap_instance = path_creator(
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedSapInstance,
    )
    to_defined_in_sap_instance = path_creator(
        relations.IsDefinedIn,
        TO,
        infrastructure.ConsolidatedSapInstance,
    )
    to_authorized_via_role = path_creator(
        relations.IsAuthorizedFor,
        FROM,
        infrastructure.ConsolidatedSapRole,
        relations.IsDefinedIn,
        TO,
        infrastructure.ConsolidatedSapInstance,
    )
    to_sap_user = path_creator(relations.Has, FROM, infrastructure.ConsolidatedSapUser)


@unique
class ConsolidatedSapUserRelatives(StrEnum):
    to_sap_role_via_authorized_use = path_creator(relations.IsAuthorizedToUse, TO, infrastructure.ConsolidatedSapRole)
    to_authorized_sap_instance_via_ispartof = path_creator(
        relations.IsPartOf,
        FROM,
        infrastructure.ConsolidatedSapUser,
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedSapInstance,
    )


# Dynamic helper for the ``VirtualConfiguration from origin_source to VC via vmw_pcli.Vmhost``
# ghost/relative path where ``origin_source`` is iterated at runtime.
def virtualconfig_via_vmhost_from(origin_source):
    return path_creator(
        relations.Proves,
        FROM,
        origin_source,
        relations.Contains,
        TO,
        vmw_pcli.Vmhost,
        relations.Proves,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
    )


@unique
class ConsolidatedHyperionUser(StrEnum):
    to_authorized_applications = path_creator(
        relations.IsAuthorizedToUse,
        TO,
        infrastructure.ConsolidatedHyperionApplications,
    )
    to_roles = path_creator(relations.IsA, TO, infrastructure.ConsolidatedHyperionRoles)
    to_user_groups = path_creator(relations.IsPartOf, TO, infrastructure.ConsolidatedHyperionUserGroup)


@unique
class ConsolidatedHyperionRolesEntry(StrEnum):
    to_applications = path_creator(relations.Uses, TO, infrastructure.ConsolidatedHyperionApplications)


@unique
class ConsolidatedHyperionApplications(StrEnum):
    to_application_groups = path_creator(
        relations.IsPartOf,
        TO,
        infrastructure.ConsolidatedHyperionApplicationGroup,
    )


@unique
class ConsolidatedHyperionUserGroup(StrEnum):
    to_users = path_creator(relations.IsPartOf, FROM, infrastructure.ConsolidatedHyperionUser)


@unique
class ConsolidatedAbstractMachineReports(StrEnum):
    """Extra paths from a ConsolidatedAbstractMachine used by consolidation reports."""

    to_vcenter_software_component_via_managed_config = path_creator(
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Has,
        TO,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_vcenter_software_component_via_managing_config = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedVirtualConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_software_products_via_belongs_to = path_creator(relations.BelongsTo, FROM, products.SoftwareProduct)
    to_licensable_units_via_belongs_to = path_creator(relations.BelongsTo, FROM, licensing.LicensableUnit)
    to_metric_calculation_message_via_belongs_to = path_creator(
        relations.BelongsTo,
        FROM,
        licensing.MetricCalculationMessage,
    )


# ``FoundIn TO EvidenceFile`` starting from a raw record (or any rawdata result).
# Used by consolidation reports that first traverse to raw sources and then to
# their evidence files.
TO_EVIDENCE_FILES_FROM_RAW_DATA = path_creator(relations.FoundIn, TO, files.EvidenceFile)


@unique
class ConsolidatedZoneConfigurationRunOverview(StrEnum):
    to_managing_host_via_managing_software_component = path_creator(
        relations.RefersTo,
        FROM,
        infrastructure.ConsolidatedZoneConfiguration,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )


# ---------------------------------------------------------------------------
# Paths for the identification catalog (identification/catalog.py).
# ---------------------------------------------------------------------------


@unique
class ConsolidatedWblDomain(StrEnum):
    to_wbl_cluster = path_creator(relations.Includes, TO, infrastructure.ConsolidatedWblCluster)
    to_wbl_instance = path_creator(relations.Includes, TO, infrastructure.ConsolidatedWblInstance)
    to_each_wbl_cluster = path_creator(EACH, relations.Includes, TO, infrastructure.ConsolidatedWblCluster)


@unique
class ConsolidatedWblCluster(StrEnum):
    to_wbl_instance = path_creator(relations.IsPartOf, FROM, infrastructure.ConsolidatedWblInstance)
    to_each_wbl_instance = path_creator(
        EACH,
        relations.IsPartOf,
        FROM,
        infrastructure.ConsolidatedWblInstance,
    )


@unique
class ConsolidatedSoftwareComponentCatalog(StrEnum):
    """Extra paths from a ConsolidatedSoftwareComponent used by identification.catalog."""

    # Wbl paths — chained through Has TO WblDomain
    to_wbl_cluster_via_wbl_domain = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_wbl_instance_via_wbl_domain = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblInstance,
    )
    to_each_wbl_cluster_via_each_wbl_domain = path_creator(
        EACH,
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        EACH,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_each_wbl_cluster_via_wbl_domain = path_creator(
        EACH,
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_wbl_cluster_via_each_wbl_domain_and_wbl_instance = path_creator(
        EACH,
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblInstance,
    )
    # Wbl paths — chained through IsAllocatedTo TO WblDomain
    to_wbl_cluster_via_is_allocated_wbl_domain = path_creator(
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_each_wbl_cluster_via_each_is_allocated_wbl_domain = path_creator(
        EACH,
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
        EACH,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_wbl_instance_via_is_allocated_wbl_domain_each = path_creator(
        EACH,
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblInstance,
    )
    to_wbl_instance_via_is_allocated_wbl_domain = path_creator(
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
        relations.Includes,
        TO,
        infrastructure.ConsolidatedWblInstance,
    )
    # Direct EACH variants
    to_each_wbl_cluster = path_creator(
        EACH,
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblCluster,
    )
    to_each_wbl_domain_via_has = path_creator(
        EACH,
        relations.Has,
        TO,
        infrastructure.ConsolidatedWblDomain,
    )
    to_each_wbl_domain_via_is_allocated_to = path_creator(
        EACH,
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedWblDomain,
    )
    # Ias paths chained
    to_software_component_via_is_allocated_ias_instance = path_creator(
        relations.IsAllocatedTo,
        TO,
        infrastructure.ConsolidatedIasInstance,
        relations.IsAllocatedTo,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_software_component_via_has_ias_instance = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedIasInstance,
        relations.IsAllocatedTo,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # AbstractMachine → SoftwareComponent traversal (EACH variant)
    to_each_software_component_via_abstract_machine = path_creator(
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
        EACH,
        relations.IsOn,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    # DbFeature via instance and database (with SoftwareProduct hop)
    to_software_product_via_db_instance_and_database = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_db_instance_and_container_database = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.IsConnected,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.BelongsTo,
        FROM,
        infrastructure.ConsolidatedDbFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_db_instance_oem = path_creator(
        relations.Has,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Manages,
        FROM,
        infrastructure.ConsolidatedOemFeature,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )


@unique
class ConsolidatedDbFeatureCatalog(StrEnum):
    """Extra paths from a ConsolidatedDbFeature used by identification.catalog."""

    to_used_software_component = path_creator(relations.Uses, FROM, infrastructure.ConsolidatedSoftwareComponent)
    to_used_db_feature = path_creator(relations.Uses, FROM, infrastructure.ConsolidatedDbFeature)
    to_software_component_via_db_instance = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_software_component_via_container_db_instance = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
    )
    to_software_product_via_db_instance = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )
    to_software_product_via_container_db_instance = path_creator(
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.Covers,
        FROM,
        products.SoftwareProduct,
    )


# ---------------------------------------------------------------------------
# Product coverage filters used by identification.coverage_checks and others.
# Because they start with ``Covers FROM/TO`` from either a raw or consolidated
# origin they are model-agnostic.
# ---------------------------------------------------------------------------

TO_COVERING_SOFTWARE_PRODUCT = path_creator(relations.Covers, FROM, products.SoftwareProduct)
TO_COVERED_SOFTWARE_PRODUCT = path_creator(relations.Covers, TO, products.SoftwareProduct)
TO_SOURCE_SOFTWARE_PRODUCT = path_creator(relations.BelongsTo, FROM, products.SoftwareProduct)


# ---------------------------------------------------------------------------
# Coverage paths used by identification link_products_to_* and processors.
# Start from a ``products.SoftwareProduct`` (raw) or ``ConsolidatedIndividual``.
# ---------------------------------------------------------------------------


@unique
class SoftwareProductCoverage(StrEnum):
    """Paths from a ``products.SoftwareProduct`` used to link products to targets."""

    to_software_component = path_creator(relations.Covers, TO, infrastructure.ConsolidatedSoftwareComponent)
    to_evidence_set_via_covered = path_creator(
        relations.Covers,
        TO,
        ALL,
        relations.Proves,
        FROM,
        ALL,
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.Contains,
        FROM,
        files.EvidenceSet,
    )
    to_db_feature = path_creator(relations.Covers, TO, infrastructure.ConsolidatedDbFeature)
    to_oem_feature = path_creator(relations.Covers, TO, infrastructure.ConsolidatedOemFeature)
    to_sap_transaction = path_creator(relations.Covers, TO, infrastructure.ConsolidatedSapTransaction)
    to_ebs_responsibility = path_creator(relations.Covers, TO, infrastructure.ConsolidatedEbsResponsibility)
    to_ebs_responsibility_via_authorization = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedEbsResponsibility,
        relations.IsAuthorizedToUse,
        FROM,
        infrastructure.ConsolidatedEbsAuthorization,
    )
    to_sap_authorization_via_transaction_and_role = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedSapTransaction,
        relations.IsAuthorizedFor,
        FROM,
        infrastructure.ConsolidatedSapRole,
        relations.IsAuthorizedToUse,
        FROM,
        infrastructure.ConsolidatedSapAuthorization,
    )
    to_abstract_machine_via_software_component = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_abstract_machine_via_db_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_abstract_machine_via_db_feature_and_container_database = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedDbFeature,
        relations.BelongsTo,
        TO,
        infrastructure.ConsolidatedDatabase,
        relations.Contains,
        FROM,
        infrastructure.ConsolidatedDatabase,
        relations.IsConnected,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
    to_abstract_machine_via_oem_feature = path_creator(
        relations.Covers,
        TO,
        infrastructure.ConsolidatedOemFeature,
        relations.Manages,
        TO,
        infrastructure.ConsolidatedDbInstance,
        relations.Has,
        FROM,
        infrastructure.ConsolidatedSoftwareComponent,
        relations.IsOn,
        TO,
        infrastructure.ConsolidatedAbstractMachine,
    )
