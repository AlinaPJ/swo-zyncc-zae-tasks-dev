# %%
# Central registry for PRE-consolidation graph-traversal paths.
#
# This module is one of exactly two places in the repository that may define reusable
# path_creator(...) paths. Use raw_paths.py for paths that are traversed BEFORE
# consolidation, i.e. in: discovery, raw_data_loading, transformations, validators,
# loaders, and other source-specific processing.
#
# Paths used AFTER consolidation (consolidation, identification, augmentation, licensing,
# reporting) belong in shared/consolidated_paths.py instead.
#
# See .github/instructions/shared.instructions.md for conventions on adding new paths and the enforcement rule
# implemented in tests/test_shared/test_path_centralization.py.
from enum import StrEnum, unique

from zae_data_models import (
    ALL,
    EACH,
    FROM,
    TO,
    azure_exports,
    files,
    fnms,
    generic,
    infrastructure,
    microsoft,
    oracle_db,
    relations,
    tag,
    tangible,
    unix,
    vmw_pcli,
    windows,
)
from zae_data_models.utils import path_creator

# Path from any raw data model to its transformed record (Proves TO ALL).
# Used by transformations for filtering by transformed/untransformed and by
# add_business_unit_tags to propagate tags from raw model to transformed records.
TO_TRANSFORMED = path_creator(relations.Proves, TO, ALL)


@unique
class EvidenceSet(StrEnum):
    # Evidence files contained in an evidence set.
    to_evidence_files = path_creator(relations.Contains, TO, files.EvidenceFile)
    # Whether the contained evidence files have been loaded (terminates at the _loaded field).
    to_evidence_file_loaded = path_creator(relations.Contains, TO, files.EvidenceFile, '_loaded')
    # Raw data records proven by the evidence files contained in an evidence set.
    to_raw_data = path_creator(relations.Contains, TO, files.EvidenceFile, relations.FoundIn, FROM, ALL)
    to_gv_instance = path_creator(
        relations.Contains,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        oracle_db.GvInstance,
    )


@unique
class EvidenceFile(StrEnum):
    # The evidence set that contains this evidence file.
    to_evidence_set = path_creator(relations.Contains, FROM, files.EvidenceSet)
    # Generic file records found in this evidence file.
    to_files = path_creator(relations.FoundIn, FROM, generic.File)
    # ProcessedMetadata records found in this evidence file.
    to_processed_metadata = path_creator(relations.FoundIn, FROM, generic.ProcessedMetadata)
    # MicrosoftAudit records found in this evidence file.
    to_microsoft_audit = path_creator(relations.FoundIn, FROM, microsoft.MicrosoftAudit)
    # DbaObjects records found in this evidence file (e.g. GREPEBS in oraproducts.csv).
    to_dba_objects = path_creator(relations.FoundIn, FROM, oracle_db.DbaObjects)


@unique
class RawDataModel(StrEnum):
    """Paths starting from any raw data model."""

    to_transformed = TO_TRANSFORMED
    # The evidence file that this raw data record was found in.
    to_evidence_file = path_creator(relations.FoundIn, TO, files.EvidenceFile)
    # The identified_evidence_set_type of the evidence file that contains this record.
    to_evidence_type = path_creator(relations.FoundIn, TO, files.EvidenceFile, 'identified_evidence_set_type')
    # The identified_type filter (notin) for the evidence file that contains this record.
    to_evidence_file_identified_type_notin = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        'identified_type',
        'notin',
    )
    # The identified_type field of the evidence file that contains this record.
    to_evidence_file_identified_type = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        'identified_type',
    )


@unique
class GenericProcessedMetadata(StrEnum):
    to_evidence_file = path_creator(relations.FoundIn, TO, files.EvidenceFile)


@unique
class GenericRawMachine(StrEnum):
    """Paths from any raw machine model that is joined with a RawPhysicalMachine."""

    to_raw_physical_machine = path_creator(relations.JoinedWith, FROM, generic.RawPhysicalMachine)


@unique
class WindowsRawMachine(StrEnum):
    """Paths from a windows raw model to a Win32ComputerSystem via its EvidenceFile."""

    to_win32_computer_system_via_evidence_file = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        windows.Win32ComputerSystem,
    )


@unique
class AzureExportsResourceProperties(StrEnum):
    to_resource = path_creator(relations.BelongsTo, 'TO', azure_exports.Resource)


@unique
class FnmsApplication(StrEnum):
    # Filter: joined InventoryDevice via JoinedWith FROM, inventory_device_name != None.
    to_inventory_device_joined_name_ne = path_creator(
        relations.JoinedWith,
        FROM,
        fnms.InventoryDevice,
        'inventory_device_name',
        'ne',
    )


@unique
class FnmsEvidencePropertiesRaw(StrEnum):
    # Filter: joined InventoryDevice via JoinedWith TO, inventory_device_name != None.
    to_inventory_device_joined_name_ne = path_creator(
        relations.JoinedWith,
        TO,
        fnms.InventoryDevice,
        'inventory_device_name',
        'ne',
    )


@unique
class FnmsInstallation(StrEnum):
    # For each InventoryDevice joined FROM, JoinedWith TO Application.
    to_each_via_inventory_device_and_application = path_creator(
        EACH,
        relations.JoinedWith,
        FROM,
        fnms.InventoryDevice,
        relations.JoinedWith,
        TO,
        fnms.Application,
    )


@unique
class FnmsVirtualDevicesAndClusters(StrEnum):
    to_contains_from = path_creator(relations.Contains, FROM, fnms.VirtualDevicesAndClusters)
    # Two-level Contains-TO chain: VirtualDevicesAndClusters contains VDC contains VDC.
    to_contained_two_levels = path_creator(
        relations.Contains,
        TO,
        fnms.VirtualDevicesAndClusters,
        relations.Contains,
        TO,
        fnms.VirtualDevicesAndClusters,
    )
    # One-level Contains-TO chain.
    to_contained_one_level = path_creator(
        relations.Contains,
        TO,
        fnms.VirtualDevicesAndClusters,
    )


@unique
class VmwPcliVmhostContainedBy(StrEnum):
    # Whether a record is contained by a Vmhost (True/False as filter value).
    to_vm_host_from = path_creator(relations.Contains, FROM, vmw_pcli.Vmhost)


@unique
class VmwPcliRawVcenter(StrEnum):
    """Paths from a raw vmw_pcli model to a Vmhost via its EvidenceFile."""

    to_vm_host_via_evidence_file = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        vmw_pcli.Vmhost,
    )


@unique
class VmwPcliVirtualmachine(StrEnum):
    """Paths from a VMware raw model that is contained by a Vmhost."""

    to_vm_host = path_creator(relations.Contains, FROM, vmw_pcli.Vmhost)
    # From a raw model to the sibling hw_inventory_information EvidenceFile in the same EvidenceSet.
    to_hw_inventory_information_evidence_file = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.Contains,
        FROM,
        files.EvidenceSet,
        relations.Contains,
        TO,
        files.EvidenceFile,
    )


@unique
class VmwPcliHwInventoryInformation(StrEnum):
    """Paths from a HW inventory information evidence file back to a raw Virtualmachine record."""

    to_virtual_machine = path_creator(relations.FoundIn, FROM, vmw_pcli.Virtualmachine)


@unique
class OracleDbDbaFeatureUsageStatistics(StrEnum):
    to_found_from = path_creator(relations.FoundIn, FROM, oracle_db.DbaFeatureUsageStatistics)


@unique
class OracleDbMgmtLicenseDefinitions(StrEnum):
    to_mgmt_targets = path_creator(relations.JoinedWith, TO, oracle_db.MgmtTargets)


@unique
class OracleDbSiblingLookup(StrEnum):
    """Traversals that look up sibling raw records in the same EvidenceFile.

    Path strings are agnostic to the starting raw model - any oracle_db raw model that
    is found in the same EvidenceFile can use these to reach a sibling model.
    """

    to_sibling_dba_users_username = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        oracle_db.DbaUsers,
        'username',
    )
    to_sibling_dba_dv_realm = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        oracle_db.DbaDvRealm,
    )
    to_mgmt_targets_to_mgmt_license_confirmation_confirmed_time_notin = path_creator(
        relations.JoinedWith,
        TO,
        oracle_db.MgmtTargets,
        relations.JoinedWith,
        FROM,
        oracle_db.MgmtLicenseConfirmation,
        'confirmed_time',
        'notin',
    )


@unique
class UnixSiblingLookup(StrEnum):
    """Traversals that look up sibling raw records in the same EvidenceFile.

    Same pattern as OracleDbSiblingLookup but for unix raw models.
    """

    # Filter: identified_type of the sibling evidence file is in (...).
    to_evidence_file_identified_type_in = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        'identified_type',
        'in',
    )
    to_sibling_uname_r = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Uname,
        'r',
    )
    to_uname = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Uname,
    )
    to_xm_vcpu_list = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.XmVcpuList,
    )
    to_lparstat_iw = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.LparstatIw,
    )
    to_ldm_list = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.LdmList,
    )
    to_ldm_list_devices_vcpu = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.LdmListDevicesPCpu,
        relations.Contains,
        TO,
        unix.LdmListDevicesPCpuVcpu,
    )
    to_psrinfo = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Psrinfo,
    )
    to_errpt = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Errpt,
    )
    to_ovs_agent_log = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.OvsAgentLog,
    )
    to_ovs_agent_db_server_pool = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.OvsAgentDbServerPool,
    )
    to_parstatus_partition = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.ParstatusPartition,
    )
    to_parstatus_cell = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.ParstatusCell,
    )
    to_parstatus_blade = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.ParstatusBlade,
    )
    to_machinfo_cpu = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Machinfo,
        relations.Contains,
        TO,
        unix.MachinfoCpu,
    )
    to_prtdiag_cpu = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.PrtdiagCpu,
    )
    to_prtdiag = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Prtdiag,
    )
    to_vparstatus_virtual_partition_resource_summary = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.VparstatusVirtualPartitionResourceSummary,
    )
    to_cpuinfo = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Cpuinfo,
    )
    to_dmi_type_4 = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.DmiType4DecodedValues,
    )
    to_dmi_type_1 = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.DmiType1DecodedValues,
    )
    to_icapstatus_vpartition_resource_summary = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.IcapstatusVpartitionResourceSummary,
    )
    to_icapstatus_local_virtual_partition_status = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.IcapstatusLocalVirtualPartitionStatus,
    )
    to_virtinfo = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Virtinfo,
    )
    to_getconf = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Getconf,
    )
    to_zonename = path_creator(
        relations.FoundIn,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        unix.Zonename,
    )


@unique
class UnixLdmListOResgmt(StrEnum):
    to_core = path_creator(relations.Contains, TO, unix.LdmListOResgmtCore)
    to_constraint = path_creator(relations.Contains, TO, unix.LdmListOResgmtConstraint)


@unique
class UnixZonecfg(StrEnum):
    to_capped_cpu = path_creator(relations.Contains, TO, unix.ZonecfgCappedCpu)
    to_dedicated_cpu = path_creator(relations.Contains, TO, unix.ZonecfgDedicatedCpu)


@unique
class UnixMachinfo(StrEnum):
    to_cpu = path_creator(relations.Contains, TO, unix.MachinfoCpu)
    to_cache_info_l3_unified = path_creator(relations.Contains, TO, unix.MachinfoCacheInfoL3Unified)


@unique
class UnixIcapstatus(StrEnum):
    to_local_npartition_status = path_creator(relations.Contains, TO, unix.IcapstatusLocalNpartitionStatus)
    to_local_virtual_partition_status = path_creator(
        relations.Contains,
        TO,
        unix.IcapstatusLocalVirtualPartitionStatus,
    )
    to_allocation_of_icap_resources_among_npartitions = path_creator(
        relations.Contains,
        TO,
        unix.IcapstatusAllocationOfIcapResourcesAmongNpartitions,
    )
    to_npartition_resource_summary = path_creator(relations.Contains, TO, unix.IcapstatusNpartitionResourceSummary)
    to_vpartition_resource_summary = path_creator(relations.Contains, TO, unix.IcapstatusVpartitionResourceSummary)
    to_complex_information = path_creator(relations.Contains, TO, unix.IcapstatusComplexInformation)


@unique
class UnixVirsh(StrEnum):
    to_cpu = path_creator(relations.Contains, TO, unix.VirshCpu)


@unique
class UnixLscpu(StrEnum):
    to_numa_nodes = path_creator(relations.Contains, TO, unix.LscpuNumaNodes)


def compose_field(path, *extras):
    """Return ``path_creator(path, *extras)`` — append field (and optional operator) to an existing path."""
    return path_creator(path, *extras)


def found_in_from(model):
    """Path from an EvidenceFile to raw records of ``model`` via FoundIn.

    Used when the target model is only known at runtime.
    """
    return path_creator(relations.FoundIn, FROM, model)


def proves_from(model_class):
    """Path from a transformed model back to raw records of ``model_class`` via Proves."""
    return path_creator(relations.Proves, FROM, model_class)


def evidence_set_to_model(model_class):
    """Path from an EvidenceSet to raw records of ``model_class`` via contained EvidenceFiles.

    Used when the target model is only known at runtime.
    """
    return path_creator(
        relations.Contains,
        TO,
        files.EvidenceFile,
        relations.FoundIn,
        FROM,
        model_class,
    )


@unique
class EvidenceFileFoundModels(StrEnum):
    """Paths starting from an evidence file."""

    to_found_models = path_creator(relations.FoundIn, FROM, ALL)


# Pre-consolidation infrastructure / tangible / tag paths used by transformations.
TO_TAG = path_creator(relations.AppliesTo, FROM, tag.Tag)


@unique
class AbstractMachine(StrEnum):
    to_software_component = path_creator(relations.IsOn, FROM, infrastructure.SoftwareComponent)
    to_virtual_configuration = path_creator(relations.RefersTo, FROM, infrastructure.VirtualConfiguration)
    to_physical_machine = path_creator(relations.IsOn, TO, tangible.PhysicalMachine)


@unique
class PhysicalMachine(StrEnum):
    to_abstract_machine = path_creator(relations.IsOn, FROM, infrastructure.AbstractMachine)
    to_cpu = path_creator(relations.Contains, TO, tangible.Cpu)


@unique
class VirtualConfiguration(StrEnum):
    to_abstract_machine = path_creator(relations.RefersTo, TO, infrastructure.AbstractMachine)


@unique
class SoftwareComponent(StrEnum):
    to_used_software_component = path_creator(relations.Uses, TO, infrastructure.SoftwareComponent)
    to_abstract_machine = path_creator(relations.IsOn, TO, infrastructure.AbstractMachine)


@unique
class Database(StrEnum):
    to_backed_up_database = path_creator(relations.BacksUp, TO, infrastructure.Database)


@unique
class Tag(StrEnum):
    to_abstract_machine = path_creator(relations.AppliesTo, TO, infrastructure.AbstractMachine)
