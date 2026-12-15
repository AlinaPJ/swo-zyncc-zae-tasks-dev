# %%
import contextlib

from enum import Enum, unique
from functools import partial

from inventory.utils import StrOrderedEnum
from licensing import metric_functions


class MetricCategory(Enum):
    PROC = 'Processor'
    NUP = 'Named User Plus'
    INDIVIDUAL = 'Individual'


class MetricCategoryExtended(Enum):
    # Entitlement Metric Categories Extended
    # APPLICATION_USER = 'Application User'
    # CONCURRENT_DEVICE = 'Concurrent Device'
    # POWER_UNIT = 'Power Unit'
    # UNIVERSAL_POWER_UNIT = 'Universal Power Unit'
    DUMMY_UNIT = 'Dummy Unit'


class MetricTechnology(Enum):
    STANDALONE_PHYSICAL_MACHINES = 'Standalone Physical Machines'
    ORACLE_VM_FOR_X86 = 'Oracle VM for x86'
    ORACLE_LINUX_KVM = 'Oracle Linux KVM'
    ORACLE_CLOUD = 'Oracle Cloud'
    AMAZON_CLOUD = 'Amazon Cloud'
    GOOGLE_CLOUD = 'Google Cloud'
    AZURE_CLOUD = 'Azure Cloud'
    CLOUD_OTHER = 'Cloud (other)'
    VMWARE_VSPHERE_VCLOUD = 'VMware vSphere / vCloud'
    ORACLE_VM_FOR_SPARC = 'Oracle VM for SPARC'
    ORACLE_SOLARIS_ZONES = 'Oracle Solaris Zones'
    ORACLE_VM_SPARC_SOLARIS = 'Oracle VM for SPARC & Solaris'
    IBM_LPARS = 'IBM LPARs'
    HP_NPARS = 'HP nPars'
    HP_VPARS = 'HP vPars'
    HP_INTEGRITY_VMS = 'HP Integrity VMs'
    MICROSOFT_HYPER_V_HOSTS = 'Microsoft Hyper-V Hosts'
    GENERIC_VMS = 'Generic VMs'
    UNCLASSIFIED_MACHINES = 'Unclassified Machines'


def get_metric_category_for_entitlement(value, raise_error=False):
    for metric_categories in [MetricCategory, MetricCategoryExtended]:
        with contextlib.suppress(KeyError):
            return metric_categories[value.strip().replace(' ', '_').upper()]

        # Check if the value matches any of the enum values incase it does not match the name directly
        for metric_category in metric_categories:
            if value.upper() == metric_category.value.upper():
                return metric_category

    if raise_error:
        raise ValueError(f'Cannot find metric category matching the name {value.upper()}')
    return None


# The default metric category to show in reports when there is no decision made between PROC or NUP
DEFAULT_METRIC_CATEGORY = MetricCategory.PROC


@unique
class MetricEnum(StrOrderedEnum):
    def __init__(self, full_name, function, category, technology=MetricTechnology.UNCLASSIFIED_MACHINES):
        """Assign the tuple elements to named attributes.

        Args:
            full_name: Display name for the metric.
            function: Function to calculate the metric for a machine.
            category: MetricCategory this metric belongs to.
            technology: MetricTechnology this metric belongs to. Defaults to 'Unclassified Machines'

        """
        self.full_name = full_name
        self.function = function
        self.category = category
        self.technology = technology


class Metric(MetricEnum):
    # PROC Metrics
    PHYSICAL_MACHINE_HOST = (
        'Physical Machine Standalone Host Cores',
        metric_functions.physical_machine_host,
        MetricCategory.PROC,
        MetricTechnology.STANDALONE_PHYSICAL_MACHINES,
    )
    PHYSICAL_MACHINE_HOST_SE = (
        'Physical Machine Host Occupied Sockets SE',
        partial(metric_functions.physical_machine_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.STANDALONE_PHYSICAL_MACHINES,
    )
    PHYSICAL_MACHINE_HOST_SE_12 = (
        'Physical Machine Host Occupied Sockets SE1-2',
        partial(metric_functions.physical_machine_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.STANDALONE_PHYSICAL_MACHINES,
    )
    OVM_X86_STANDALONE_HOST = (
        'OVM x86 Standalone Host Cores',
        metric_functions.ovm_x86_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_STANDALONE_HOST_SE = (
        'OVM x86 Standalone Host Occupied Sockets SE',
        partial(metric_functions.ovm_x86_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_STANDALONE_HOST_SE_12 = (
        'OVM x86 Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.ovm_x86_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_SUB_CAPACITY = (
        'OVM x86 Sub-Capacity',
        metric_functions.ovm_x86_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_SUB_CAPACITY_SE = (
        'OVM x86 Sub-Capacity SE',
        partial(metric_functions.ovm_x86_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_SUB_CAPACITY_SE_12 = (
        'OVM x86 Sub-Capacity SE1-2',
        partial(metric_functions.ovm_x86_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_POOL = (
        'OVM x86 Pool',
        metric_functions.ovm_x86_pool,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_POOL_SE = (
        'OVM x86 Pool SE',
        partial(metric_functions.ovm_x86_pool, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    OVM_X86_POOL_SE_12 = (
        'OVM x86 Pool SE1-2',
        partial(metric_functions.ovm_x86_pool, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_X86,
    )
    ORACLE_LINUX_KVM_STANDALONE_HOST = (
        'Oracle Linux KVM Standalone Host Cores',
        metric_functions.oracle_linux_kvm_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_LINUX_KVM_STANDALONE_HOST_SE = (
        'Oracle Linux KVM Standalone Host Occupied Sockets SE',
        partial(metric_functions.oracle_linux_kvm_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_LINUX_KVM_STANDALONE_HOST_SE_12 = (
        'Oracle Linux KVM Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.oracle_linux_kvm_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_LINUX_KVM_SUB_CAPACITY = (
        'Oracle Linux KVM Sub-Capacity',
        metric_functions.oracle_linux_kvm_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_LINUX_KVM_SUB_CAPACITY_SE = (
        'Oracle Linux KVM Sub-Capacity SE',
        partial(metric_functions.oracle_linux_kvm_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_LINUX_KVM_SUB_CAPACITY_SE_12 = (
        'Oracle Linux KVM Sub-Capacity SE1-2',
        partial(metric_functions.oracle_linux_kvm_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_LINUX_KVM,
    )
    ORACLE_CLOUD_OCPU = (
        'Oracle Cloud OCPU',
        partial(metric_functions.oracle_cloud_ocpu, ocpu_denominator=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_CLOUD,
    )
    ORACLE_CLOUD_OCPU_SE = (
        'Oracle Cloud OCPU SE',
        partial(metric_functions.oracle_cloud_ocpu, ocpu_denominator=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_CLOUD,
    )
    ORACLE_CLOUD_OCPU_SE_12 = (
        'Oracle Cloud OCPU SE1-2',
        partial(metric_functions.oracle_cloud_ocpu, ocpu_denominator=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_CLOUD,
    )
    AMAZON_CLOUD_VCPU = (
        'Amazon Cloud vCPU',
        partial(metric_functions.cloud_vcpu, provider='amazon'),
        MetricCategory.PROC,
        MetricTechnology.AMAZON_CLOUD,
    )
    AMAZON_CLOUD_VCPU_SE = (
        'Amazon Cloud vCPU SE',
        partial(metric_functions.cloud_vcpu, provider='amazon', max_number_of_logical_processors=16),
        MetricCategory.PROC,
        MetricTechnology.AMAZON_CLOUD,
    )
    AMAZON_CLOUD_VCPU_SE_12 = (
        'Amazon Cloud vCPU SE1-2',
        partial(metric_functions.cloud_vcpu, provider='amazon', max_number_of_logical_processors=8),
        MetricCategory.PROC,
        MetricTechnology.AMAZON_CLOUD,
    )
    GOOGLE_CLOUD_VCPU = (
        'Google Cloud vCPU',
        partial(metric_functions.cloud_vcpu, provider='google'),
        MetricCategory.PROC,
        MetricTechnology.GOOGLE_CLOUD,
    )
    GOOGLE_CLOUD_VCPU_SE = (
        'Google Cloud vCPU SE',
        partial(metric_functions.cloud_vcpu, provider='google', max_number_of_logical_processors=16),
        MetricCategory.PROC,
        MetricTechnology.GOOGLE_CLOUD,
    )
    GOOGLE_CLOUD_VCPU_SE_12 = (
        'Google Cloud vCPU SE1-2',
        partial(metric_functions.cloud_vcpu, provider='google', max_number_of_logical_processors=8),
        MetricCategory.PROC,
        MetricTechnology.GOOGLE_CLOUD,
    )
    MICROSOFT_CLOUD_VCPU = (
        'Microsoft Cloud vCPU',
        partial(metric_functions.cloud_vcpu, provider='microsoft'),
        MetricCategory.PROC,
        MetricTechnology.AZURE_CLOUD,
    )
    MICROSOFT_CLOUD_VCPU_SE = (
        'Microsoft Cloud vCPU SE',
        partial(metric_functions.cloud_vcpu, provider='microsoft', max_number_of_logical_processors=16),
        MetricCategory.PROC,
        MetricTechnology.AZURE_CLOUD,
    )
    MICROSOFT_CLOUD_VCPU_SE_12 = (
        'Microsoft Cloud vCPU SE1-2',
        partial(metric_functions.cloud_vcpu, provider='microsoft', max_number_of_logical_processors=8),
        MetricCategory.PROC,
        MetricTechnology.AZURE_CLOUD,
    )
    NONAUTHORISED_CLOUD_VCPU = (
        'Non-Authorised Cloud vCPU',
        partial(metric_functions.cloud_vcpu, provider='nonauthorised'),
        MetricCategory.PROC,
        MetricTechnology.CLOUD_OTHER,
    )
    NONAUTHORISED_CLOUD_VCPU_SE = (
        'Non-Authorised Cloud vCPU SE',
        partial(metric_functions.cloud_vcpu, provider='nonauthorised', max_number_of_logical_processors=16),
        MetricCategory.PROC,
        MetricTechnology.CLOUD_OTHER,
    )
    NONAUTHORISED_CLOUD_VCPU_SE_12 = (
        'Non-Authorised Cloud vCPU SE1-2',
        partial(metric_functions.cloud_vcpu, provider='nonauthorised', max_number_of_logical_processors=8),
        MetricCategory.PROC,
        MetricTechnology.CLOUD_OTHER,
    )
    VMWARE_STANDALONE_HOST = (
        'VMware Standalone Host Cores',
        metric_functions.vmware_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_STANDALONE_HOST_SE = (
        'VMware Standalone Host Occupied Sockets SE',
        partial(metric_functions.vmware_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_STANDALONE_HOST_SE_12 = (
        'VMware Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.vmware_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_CLUSTER = (
        'VMware Cluster Cores',
        metric_functions.vmware_cluster,
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_CLUSTER_SE = (
        'VMware Cluster Occupied Sockets SE',
        partial(metric_functions.vmware_cluster, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_CLUSTER_SE_12 = (
        'VMware Cluster Occupied Sockets SE1-2',
        partial(metric_functions.vmware_cluster, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_VCENTER = (
        'VMware vCenter Cores',
        metric_functions.vmware_vcenter,
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_VCENTER_SE = (
        'VMware vCenter Occupied Sockets SE',
        partial(metric_functions.vmware_vcenter, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_VCENTER_SE_12 = (
        'VMware vCenter Occupied Sockets SE1-2',
        partial(metric_functions.vmware_vcenter, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_ALL_VCENTERS = (
        'VMware All vCenters Cores',
        partial(metric_functions.vmware_all_vcenters),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_ALL_VCENTERS_SE = (
        'VMware All vCenters Occupied Sockets SE',
        partial(metric_functions.vmware_all_vcenters, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    VMWARE_ALL_VCENTERS_SE_12 = (
        'VMware All vCenters Occupied Sockets SE1-2',
        partial(metric_functions.vmware_all_vcenters, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.VMWARE_VSPHERE_VCLOUD,
    )
    OVM_SPARC_STANDALONE_HOST = (
        'OVM Sparc Standalone Host',
        metric_functions.ovm_sparc_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    OVM_SPARC_STANDALONE_HOST_SE = (
        'OVM Sparc Standalone Host SE',
        partial(metric_functions.ovm_sparc_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    OVM_SPARC_STANDALONE_HOST_SE_12 = (
        'OVM Sparc Standalone Host SE1-2',
        partial(metric_functions.ovm_sparc_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    OVM_SPARC_SUB_CAPACITY = (
        'OVM Sparc Sub Capacity',
        metric_functions.ovm_sparc_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    OVM_SPARC_SUB_CAPACITY_SE = (
        'OVM Sparc Sub Capacity SE',
        partial(metric_functions.ovm_sparc_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    OVM_SPARC_SUB_CAPACITY_SE_12 = (
        'OVM Sparc Sub Capacity SE1-2',
        partial(metric_functions.ovm_sparc_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_FOR_SPARC,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY = (
        'Oracle Solaris Zone in OVM Sparc Sub Capacity',
        metric_functions.solaris_zone_in_ovm_sparc_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY_SE = (
        'Oracle Solaris Zone in OVM Sparc Sub Capacity SE',
        partial(metric_functions.solaris_zone_in_ovm_sparc_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY_SE_12 = (
        'Oracle Solaris Zone in OVM Sparc Sub Capacity SE1-2',
        partial(metric_functions.solaris_zone_in_ovm_sparc_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_CAPPED_ZONE = (
        'Oracle Solaris Capped Zones',
        metric_functions.solaris_capped_zone,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_CAPPED_ZONE_SE = (
        'Oracle Solaris Capped Zones SE',
        partial(metric_functions.solaris_capped_zone, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_CAPPED_ZONE_SE_12 = (
        'Oracle Solaris Capped Zones SE1-2',
        partial(metric_functions.solaris_capped_zone, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_PSET = (
        'Oracle Solaris Zone pset',
        metric_functions.solaris_zone_pset,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_PSET_SE = (
        'Oracle Solaris Zone pset SE',
        partial(metric_functions.solaris_zone_pset, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_PSET_SE_12 = (
        'Oracle Solaris Zone pset SE1-2',
        partial(metric_functions.solaris_zone_pset, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_STANDALONE_HOST = (
        'Oracle Solaris Zones Standalone Host',
        metric_functions.solaris_zone_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_STANDALONE_HOST_SE = (
        'Oracle Solaris Zones Standalone Host SE',
        partial(metric_functions.solaris_zone_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_ZONE_STANDALONE_HOST_SE_12 = (
        'Oracle Solaris Zones Standalone Host SE1-2',
        partial(metric_functions.solaris_zone_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_SOLARIS_ZONES,
    )
    SOLARIS_CAPPED_ZONE_IN_OVM_SPARC = (
        'Oracle Solaris Capped Zones in OVM Sparc',
        metric_functions.solaris_capped_zone_in_ovm_sparc,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_CAPPED_ZONE_IN_OVM_SPARC_SE = (
        'Oracle Solaris Capped Zones in OVM Sparc SE',
        partial(metric_functions.solaris_capped_zone_in_ovm_sparc, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_CAPPED_ZONE_IN_OVM_SPARC_SE_12 = (
        'Oracle Solaris Capped Zones in OVM Sparc SE1-2',
        partial(metric_functions.solaris_capped_zone_in_ovm_sparc, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_PSET = (
        'Oracle Solaris Zone in OVM Sparc pset',
        metric_functions.solaris_zone_in_ovm_sparc_pset,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_PSET_SE = (
        'Oracle Solaris Zone in OVM Sparc pset SE',
        partial(metric_functions.solaris_zone_in_ovm_sparc_pset, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_PSET_SE_12 = (
        'Oracle Solaris Zone in OVM Sparc pset SE1-2',
        partial(metric_functions.solaris_zone_in_ovm_sparc_pset, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST = (
        'Oracle Solaris Zones in OVM Sparc Standalone Host',
        metric_functions.solaris_zone_in_ovm_sparc_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST_SE = (
        'Oracle Solaris Zones in OVM Sparc Standalone Host SE',
        partial(metric_functions.solaris_zone_in_ovm_sparc_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST_SE_12 = (
        'Oracle Solaris Zones in OVM Sparc Standalone Host SE1-2',
        partial(metric_functions.solaris_zone_in_ovm_sparc_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.ORACLE_VM_SPARC_SOLARIS,
    )
    IBM_LPAR_HOST = ('IBM lpar Host', metric_functions.ibm_lpar_host, MetricCategory.PROC, MetricTechnology.IBM_LPARS)
    IBM_LPAR_HOST_SE = (
        'IBM lpar Host SE',
        partial(metric_functions.ibm_lpar_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR_HOST_SE_12 = (
        'IBM lpar Host SE1-2',
        partial(metric_functions.ibm_lpar_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR = ('IBM lpar', metric_functions.ibm_lpar, MetricCategory.PROC, MetricTechnology.IBM_LPARS)
    IBM_LPAR_SE = (
        'IBM lpar SE',
        partial(metric_functions.ibm_lpar, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR_SE_12 = (
        'IBM lpar SE1-2',
        partial(metric_functions.ibm_lpar, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR_CPU_POOL = (
        'IBM lpar CPU Pool',
        metric_functions.ibm_lpar_cpu_pool,
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR_CPU_POOL_SE = (
        'IBM lpar CPU Pool SE',
        partial(metric_functions.ibm_lpar_cpu_pool, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    IBM_LPAR_CPU_POOL_SE_12 = (
        'IBM lpar CPU Pool SE1-2',
        partial(metric_functions.ibm_lpar_cpu_pool, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.IBM_LPARS,
    )
    NPAR_STANDALONE_HOST = (
        'nPAR Standalone Host Cores',
        metric_functions.npar_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    NPAR_STANDALONE_HOST_SE = (
        'nPAR Standalone Host Occupied Sockets SE',
        partial(metric_functions.npar_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    NPAR_STANDALONE_HOST_SE_12 = (
        'nPAR Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.npar_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    NPAR_SUB_CAPACITY = (
        'nPAR Sub-Capacity',
        metric_functions.npar_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    NPAR_SUB_CAPACITY_SE = (
        'nPAR Sub-Capacity SE',
        partial(metric_functions.npar_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    NPAR_SUB_CAPACITY_SE_12 = (
        'nPAR Sub-Capacity SE1-2',
        partial(metric_functions.npar_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_NPARS,
    )
    VPAR_STANDALONE_HOST = (
        'vPAR Standalone Host Cores',
        metric_functions.vpar_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    VPAR_STANDALONE_HOST_SE = (
        'vPAR Standalone Host Occupied Sockets SE',
        partial(metric_functions.vpar_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    VPAR_STANDALONE_HOST_SE_12 = (
        'vPAR Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.vpar_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    VPAR_SUB_CAPACITY = (
        'vPAR Sub-Capacity',
        metric_functions.vpar_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    VPAR_SUB_CAPACITY_SE = (
        'vPAR Sub-Capacity SE',
        partial(metric_functions.vpar_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    VPAR_SUB_CAPACITY_SE_12 = (
        'vPAR Sub-Capacity SE1-2',
        partial(metric_functions.vpar_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_VPARS,
    )
    IVM_STANDALONE_HOST = (
        'IVM Standalone Host Cores',
        metric_functions.ivm_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    IVM_STANDALONE_HOST_SE = (
        'IVM Standalone Host Occupied Sockets SE',
        partial(metric_functions.ivm_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    IVM_STANDALONE_HOST_SE_12 = (
        'IVM Standalone Host Occupied Sockets SE1-2',
        partial(metric_functions.ivm_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    IVM_SUB_CAPACITY = (
        'IVM Sub-Capacity',
        metric_functions.ivm_sub_capacity,
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    IVM_SUB_CAPACITY_SE = (
        'IVM Sub-Capacity SE',
        partial(metric_functions.ivm_sub_capacity, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    IVM_SUB_CAPACITY_SE_12 = (
        'IVM Sub-Capacity SE1-2',
        partial(metric_functions.ivm_sub_capacity, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.HP_INTEGRITY_VMS,
    )
    HYPER_V_STANDALONE_HOST = (
        'Hyper-V Standalone Host Cores',
        metric_functions.hyper_v_standalone_host,
        MetricCategory.PROC,
        MetricTechnology.MICROSOFT_HYPER_V_HOSTS,
    )
    HYPER_V_STANDALONE_HOST_SE = (
        'Hyper-V Standalone host Occupied Sockets SE',
        partial(metric_functions.hyper_v_standalone_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.MICROSOFT_HYPER_V_HOSTS,
    )
    HYPER_V_STANDALONE_HOST_SE_12 = (
        'Hyper-V Standalone host Occupied Sockets SE1-2',
        partial(metric_functions.hyper_v_standalone_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.MICROSOFT_HYPER_V_HOSTS,
    )

    # Hardware Infrastructure Report metrics
    HARD_PARTITIONED_VM = (
        'Hard Partitioned VMs',
        metric_functions.hard_partitioned_vm,
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )
    HARD_PARTITIONED_VM_SE = (
        'Hard Partitioned VMs SE',
        partial(metric_functions.hard_partitioned_vm, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )
    HARD_PARTITIONED_VM_SE_12 = (
        'Hard Partitioned VMs SE1-2',
        partial(metric_functions.hard_partitioned_vm, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )
    SOFT_PARTITIONED_VM = (
        'Soft Partitioned VMs',
        metric_functions.soft_partitioned_vm,
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )
    SOFT_PARTITIONED_VM_SE = (
        'Soft Partitioned VMs SE',
        partial(metric_functions.soft_partitioned_vm, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )
    SOFT_PARTITIONED_VM_SE_12 = (
        'Soft Partitioned VMs SE1-2',
        partial(metric_functions.soft_partitioned_vm, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.GENERIC_VMS,
    )

    # Floating metrics need to stay at the end
    FLOATING_MACHINE_HOST = (
        'Floating Machine Host Cores',
        metric_functions.floating_machine_host,
        MetricCategory.PROC,
        MetricTechnology.UNCLASSIFIED_MACHINES,
    )
    FLOATING_MACHINE_HOST_SE = (
        'Floating Machine Host Occupied Sockets SE',
        partial(metric_functions.floating_machine_host, max_number_of_sockets=4),
        MetricCategory.PROC,
        MetricTechnology.UNCLASSIFIED_MACHINES,
    )
    FLOATING_MACHINE_HOST_SE_12 = (
        'Floating Machine Host Occupied Sockets SE1-2',
        partial(metric_functions.floating_machine_host, max_number_of_sockets=2),
        MetricCategory.PROC,
        MetricTechnology.UNCLASSIFIED_MACHINES,
    )

    # Unused PROC Metrics
    OVM_SPARC_POOL = ('OVM Sparc Pool', None, MetricCategory.PROC, MetricTechnology.ORACLE_VM_FOR_SPARC)

    # NUP Metrics
    NUP_ASSUMED_USAGE = ('Assumed Named User Plus', metric_functions.nup_assumed_usage, MetricCategory.NUP)
    NUP_CLIENT_5 = (
        '5 Named User Plus per Client',
        partial(metric_functions.nup_per_client, minimum_nup=5),
        MetricCategory.NUP,
    )
    NUP_CLIENT_20 = (
        '20 Named User Plus per Client',
        partial(metric_functions.nup_per_client, minimum_nup=20),
        MetricCategory.NUP,
    )
    NUP_CLIENT_25 = (
        '25 Named User Plus per Client',
        partial(metric_functions.nup_per_client, minimum_nup=25),
        MetricCategory.NUP,
    )
    NUP_CLIENT_50 = (
        '50 Named User Plus per Client',
        partial(metric_functions.nup_per_client, minimum_nup=50),
        MetricCategory.NUP,
    )
    NUP_SERVER_10 = (
        '10 Named User Plus per Server',
        partial(metric_functions.nup_per_server, minimum_nup=10),
        MetricCategory.NUP,
    )

    # Individuals
    INDIVIDUAL = ('Individual', metric_functions.individual, MetricCategory.INDIVIDUAL)


class NupProcMetricSuffix(MetricEnum):
    def __init__(self, full_name, function, category, factor):
        super().__init__(full_name, function, category)
        self.factor = factor

    # NUP Processor Metrics (suffixes)
    NUP_PROC_10 = ('10 Named User Plus per Processor', None, MetricCategory.NUP, 10)
    NUP_PROC_25 = ('25 Named User Plus per Processor', None, MetricCategory.NUP, 25)


NUP_PROC_VARIATIONS = [nup_metric for nup_metric in NupProcMetricSuffix]


def generate_nup_proc_metric_members():
    nup_proc_metrics = {}
    for metric in Metric:
        if metric.category != MetricCategory.PROC:
            continue

        for nup_metric in NUP_PROC_VARIATIONS:
            nup_variant_metric_name = f'{metric.name}_{nup_metric.name}'
            nup_proc_metrics[nup_variant_metric_name] = (
                f'{metric.full_name} {nup_metric.full_name}',
                partial(
                    metric_functions.nup_per_processor,
                    metric=metric.function,
                    minimum_nup=nup_metric.factor,
                ),  # The function logic for NUP per processors is handled in utils.py
                MetricCategory.NUP,
                metric.technology,
            )
    return nup_proc_metrics


NupProcMetric = MetricEnum('NupProcMetric', generate_nup_proc_metric_members())


class EntitlementMetric(MetricEnum):
    # Entitlement Metric Variants
    PROCESSOR1 = ('Processor 1', None, MetricCategory.PROC)
    PROCESSOR2 = ('Processor 2', None, MetricCategory.PROC)
    PROCESSOR3 = ('Processor 3', None, MetricCategory.PROC)
    NAMED_USER = ('Named User', None, MetricCategory.NUP)
    NAMED_USER_SINGLE_SERVER = ('Named User Single Server', None, MetricCategory.NUP)
    NAMED_USER_MULTI_SERVER = ('Named User Multi Server', None, MetricCategory.NUP)


# Generate generic extended metrics for all categories for use in entitlements
def generate_extended_category_metric_members():
    extended_category_metrics = {}
    for metric_categories in [MetricCategory, MetricCategoryExtended]:
        for metric_category in metric_categories:
            extended_category_metrics[metric_category.name] = (
                metric_category.value,
                None,
                metric_category,
            )

    return extended_category_metrics


EntitlementExtendedMetric = MetricEnum('EntitlementExtendedMetric', generate_extended_category_metric_members())


def get_metric(value, raise_error=False):
    for metric_type in [Metric, NupProcMetric, EntitlementMetric, EntitlementExtendedMetric]:
        with contextlib.suppress(KeyError):
            return metric_type[value.upper().replace(' ', '_')]

    if raise_error:
        raise ValueError(f'Cannot find metric with the name {value.upper().replace(" ", "_")}')
    return None


def get_metric_from_entitlement(value, raise_error=False):
    for metric_type in [
        EntitlementMetric,
        EntitlementExtendedMetric,
        NupProcMetricSuffix,  # The inclusion of NupProcMetricSuffix is to cover cases such as "25 nup per processor" on its own
        NupProcMetric,
        Metric,
    ]:
        with contextlib.suppress(KeyError):
            return metric_type[value.upper().replace(' ', '_')]

        for metric in metric_type:
            # Cover some edge cases like "25 nup per client" instead of "25 named user plus per client"
            if value.upper().replace('_', ' ').replace(' NUP', ' NAMED USER PLUS') == metric.full_name.upper():
                return metric

    if raise_error:
        raise ValueError(f'Cannot find metric matching the name {value.upper()}')
    return None


PROCESSOR_METRICS = [
    {
        'name': metric.full_name,
        'key': metric.name,
        'metric': metric.function,
    }
    for metric in [
        Metric.PHYSICAL_MACHINE_HOST,
        Metric.PHYSICAL_MACHINE_HOST_SE,
        Metric.PHYSICAL_MACHINE_HOST_SE_12,
        Metric.OVM_X86_STANDALONE_HOST,
        Metric.OVM_X86_STANDALONE_HOST_SE,
        Metric.OVM_X86_STANDALONE_HOST_SE_12,
        Metric.OVM_X86_SUB_CAPACITY,
        Metric.OVM_X86_SUB_CAPACITY_SE,
        Metric.OVM_X86_SUB_CAPACITY_SE_12,
        Metric.OVM_X86_POOL,
        Metric.OVM_X86_POOL_SE,
        Metric.OVM_X86_POOL_SE_12,
        Metric.ORACLE_LINUX_KVM_STANDALONE_HOST,
        Metric.ORACLE_LINUX_KVM_STANDALONE_HOST_SE,
        Metric.ORACLE_LINUX_KVM_STANDALONE_HOST_SE_12,
        Metric.ORACLE_LINUX_KVM_SUB_CAPACITY,
        Metric.ORACLE_LINUX_KVM_SUB_CAPACITY_SE,
        Metric.ORACLE_LINUX_KVM_SUB_CAPACITY_SE_12,
        Metric.ORACLE_CLOUD_OCPU,
        Metric.ORACLE_CLOUD_OCPU_SE,
        Metric.ORACLE_CLOUD_OCPU_SE_12,
        Metric.AMAZON_CLOUD_VCPU,
        Metric.AMAZON_CLOUD_VCPU_SE,
        Metric.AMAZON_CLOUD_VCPU_SE_12,
        Metric.GOOGLE_CLOUD_VCPU,
        Metric.GOOGLE_CLOUD_VCPU_SE,
        Metric.GOOGLE_CLOUD_VCPU_SE_12,
        Metric.MICROSOFT_CLOUD_VCPU,
        Metric.MICROSOFT_CLOUD_VCPU_SE,
        Metric.MICROSOFT_CLOUD_VCPU_SE_12,
        Metric.NONAUTHORISED_CLOUD_VCPU,
        Metric.NONAUTHORISED_CLOUD_VCPU_SE,
        Metric.NONAUTHORISED_CLOUD_VCPU_SE_12,
        Metric.VMWARE_STANDALONE_HOST,
        Metric.VMWARE_STANDALONE_HOST_SE,
        Metric.VMWARE_STANDALONE_HOST_SE_12,
        Metric.VMWARE_CLUSTER,
        Metric.VMWARE_CLUSTER_SE,
        Metric.VMWARE_CLUSTER_SE_12,
        Metric.VMWARE_VCENTER,
        Metric.VMWARE_VCENTER_SE,
        Metric.VMWARE_VCENTER_SE_12,
        Metric.VMWARE_ALL_VCENTERS,
        Metric.VMWARE_ALL_VCENTERS_SE,
        Metric.VMWARE_ALL_VCENTERS_SE_12,
        Metric.OVM_SPARC_STANDALONE_HOST,
        Metric.OVM_SPARC_STANDALONE_HOST_SE,
        Metric.OVM_SPARC_STANDALONE_HOST_SE_12,
        Metric.OVM_SPARC_SUB_CAPACITY,
        Metric.OVM_SPARC_SUB_CAPACITY_SE,
        Metric.OVM_SPARC_SUB_CAPACITY_SE_12,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY_SE,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_SUB_CAPACITY_SE_12,
        Metric.SOLARIS_CAPPED_ZONE,
        Metric.SOLARIS_CAPPED_ZONE_SE,
        Metric.SOLARIS_CAPPED_ZONE_SE_12,
        Metric.SOLARIS_ZONE_PSET,
        Metric.SOLARIS_ZONE_PSET_SE,
        Metric.SOLARIS_ZONE_PSET_SE_12,
        Metric.SOLARIS_ZONE_STANDALONE_HOST,
        Metric.SOLARIS_ZONE_STANDALONE_HOST_SE,
        Metric.SOLARIS_ZONE_STANDALONE_HOST_SE_12,
        Metric.SOLARIS_CAPPED_ZONE_IN_OVM_SPARC,
        Metric.SOLARIS_CAPPED_ZONE_IN_OVM_SPARC_SE,
        Metric.SOLARIS_CAPPED_ZONE_IN_OVM_SPARC_SE_12,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_PSET,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_PSET_SE,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_PSET_SE_12,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST_SE,
        Metric.SOLARIS_ZONE_IN_OVM_SPARC_STANDALONE_HOST_SE_12,
        Metric.IBM_LPAR_HOST,
        Metric.IBM_LPAR_HOST_SE,
        Metric.IBM_LPAR_HOST_SE_12,
        Metric.IBM_LPAR,
        Metric.IBM_LPAR_SE,
        Metric.IBM_LPAR_SE_12,
        Metric.IBM_LPAR_CPU_POOL,
        Metric.IBM_LPAR_CPU_POOL_SE,
        Metric.IBM_LPAR_CPU_POOL_SE_12,
        Metric.NPAR_STANDALONE_HOST,
        Metric.NPAR_STANDALONE_HOST_SE,
        Metric.NPAR_STANDALONE_HOST_SE_12,
        Metric.NPAR_SUB_CAPACITY,
        Metric.NPAR_SUB_CAPACITY_SE,
        Metric.NPAR_SUB_CAPACITY_SE_12,
        Metric.VPAR_STANDALONE_HOST,
        Metric.VPAR_STANDALONE_HOST_SE,
        Metric.VPAR_STANDALONE_HOST_SE_12,
        Metric.VPAR_SUB_CAPACITY,
        Metric.VPAR_SUB_CAPACITY_SE,
        Metric.VPAR_SUB_CAPACITY_SE_12,
        Metric.IVM_STANDALONE_HOST,
        Metric.IVM_STANDALONE_HOST_SE,
        Metric.IVM_STANDALONE_HOST_SE_12,
        Metric.IVM_SUB_CAPACITY,
        Metric.IVM_SUB_CAPACITY_SE,
        Metric.IVM_SUB_CAPACITY_SE_12,
        Metric.HYPER_V_STANDALONE_HOST,
        Metric.HYPER_V_STANDALONE_HOST_SE,
        Metric.HYPER_V_STANDALONE_HOST_SE_12,
        Metric.NUP_ASSUMED_USAGE,
        # Hardware Infrastructure Report metrics
        Metric.HARD_PARTITIONED_VM,
        Metric.HARD_PARTITIONED_VM_SE,
        Metric.HARD_PARTITIONED_VM_SE_12,
        Metric.SOFT_PARTITIONED_VM,
        Metric.SOFT_PARTITIONED_VM_SE,
        Metric.SOFT_PARTITIONED_VM_SE_12,
        # Floating metrics need to stay at the end
        Metric.FLOATING_MACHINE_HOST,
        Metric.FLOATING_MACHINE_HOST_SE,
        Metric.FLOATING_MACHINE_HOST_SE_12,
    ]
]

METRICS_INDIVIDUALS = [
    {
        'name': metric.full_name,
        'key': metric.name,
        'metric': metric.function,
    }
    for metric in [
        Metric.INDIVIDUAL,
    ]
]

NUP_METRICS = [
    {
        'name': metric.full_name,
        'key': metric.name,
        'metric': metric.function,
    }
    for metric in [
        Metric.NUP_CLIENT_5,
        Metric.NUP_CLIENT_20,
        Metric.NUP_CLIENT_25,
        Metric.NUP_CLIENT_50,
        Metric.NUP_SERVER_10,
    ]
]

# MIN_NUP_PROCESSOR_METRICS is handled in utils when getting the quantities
# The NUP Metric per Processor is calculated for all the PROCESSOR_METRICS
METRICS = [
    *PROCESSOR_METRICS,
    *NUP_METRICS,
]

LICENSABLE_UNIT_TYPES = [
    *[metric for metric in Metric if metric is not Metric.INDIVIDUAL],
    *[metric for metric in NupProcMetric],
    Metric.INDIVIDUAL,
]


# Used when checking metrics/licensable units to see which machine type they belong to in
# (done/reports) zae_run_overview.py and ta_preparation.py
class HardwareClass(Enum):
    PHYSICAL_MACHINE = 'PHYSICAL_MACHINE'
    CLOUD = 'CLOUD'
    OVM_X86 = 'OVM_X86'
    ORACLE_LINUX_KVM = 'ORACLE_LINUX_KVM'
    SOLARIS = 'SOLARIS'
    OVM_SPARC = 'OVM_SPARC'
    IBM_LPAR = 'IBM_LPAR'
    VMWARE = 'VMWARE'
    SOFT_PARTITIONED_VM = 'SOFT_PARTITIONED_VM'
    HARD_PARTITIONED_VM = 'HARD_PARTITIONED_VM'
    FLOATING_MACHINE = 'FLOATING_MACHINE'
