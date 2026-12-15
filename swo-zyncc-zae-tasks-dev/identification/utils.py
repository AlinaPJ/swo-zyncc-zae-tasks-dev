# %%
from collections import defaultdict
from enum import StrEnum, unique
from itertools import combinations, groupby
from operator import attrgetter, eq, ne

from networkx import Graph
from zae_data_models import infrastructure

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.util import report_result

from inventory.products import ProductName
from shared import consolidated_paths as paths

path_to_tag = paths.TO_TAG


class CompatibilityGraph(Graph):
    def get_incompatible_type_pairs(self, nodes):
        incompatible_type_pairs = set()
        for node, other_node in combinations(nodes, 2):
            if other_node not in self.adj[node]:
                incompatible_type_pairs.add(tuple(sorted([node, other_node])))
        return incompatible_type_pairs

    def machine_types_are_compatible(self, nodes):
        """Check if a set of nodes are compatible.

        Args:
            nodes: a set of nodes to check if they are all compatible with each other.

        Returns:
            True if all nodes are compatible, False if any are not.

        """
        return all(nodes.issubset((node, *self.adj[node])) for node in nodes)


@unique
class Virtualization(StrEnum):
    AMAZON_EC2_CLOUD = 'Amazon EC2 Cloud'
    AMAZON_RDS_CLOUD = 'Amazon RDS Cloud'
    GENERIC_CLOUD = 'Generic Cloud'
    GOOGLE_CLOUD = 'Google Cloud'
    HVM = 'HVM'
    HYPER_V = 'Hyper-V'
    LDOM = 'LDOM'
    LPAR = 'LPAR'
    MICROSOFT_CLOUD = 'Microsoft Cloud'
    OLKVM = 'Oracle Linux KVM'
    ORACLE_CLOUD = 'Oracle Cloud'
    OVM_X86 = 'OVM x86'
    SOLARIS_ZONE = 'Solaris Zone'
    UNKNOWN = '(unknown)'
    VMWARE = 'VMware'


@unique
class MachineTypes(StrEnum):
    AZURE_INSTANCE = 'Microsoft Azure instance'
    EC2_INSTANCE = 'Amazon EC2 instance'
    GENERIC_CLOUD_INSTANCE = 'Generic Cloud instance'
    GENERIC_HOST = 'Generic host'
    GENERIC_VIRTUAL = 'Generic virtual'
    GLOBAL_ZONE = 'Global Solaris zone'
    GLOBAL_ZONE_NON_PRIMARY_LDOM = 'Global Solaris zone in Non-Primary Domain'  # TODO: sunset this
    GLOBAL_ZONE_PRIMARY_LDOM = 'Global Solaris zone in Primary LDOM'  # TODO: sunset this
    HYPER_V_HOST = 'Hyper-V host'
    HYPER_V_VIRTUAL = 'Hyper-V virtual'
    IVM_HOST = 'IVM host'
    IVM_VIRTUAL = 'IVM virtual'
    LPAR = 'LPAR'
    # TODO: this LPAR_MACHINE entry is a workaround for the moment. Maybe it could be named something more helpful?
    # It is used in the hardware infrastructure report to denote a row representing the physical machine in an LPAR setup.
    # It doesn't really belong here, in my opinion...
    LPAR_MACHINE = 'LPAR Machine'
    MANAGING_VPAR_IN_NPAR = 'Managing vPar in nPar'  # TODO: sunset this
    NON_GLOBAL_ZONE = 'Non-global Solaris zone'
    NON_GLOBAL_ZONE_NON_PRIMARY_LDOM = 'Non-global Solaris zone in Non-Primary Domain'  # TODO: sunset this
    NON_GLOBAL_ZONE_PRIMARY_LDOM = 'Non-global Solaris zone in Primary LDOM'  # TODO: sunset this
    NON_PRIMARY_LDOM = 'Non-Primary LDOM'
    NPAR = 'nPar'
    OLKVM_HOST = 'Oracle Linux KVM host'
    OLKVM_VIRTUAL = 'Oracle Linux KVM virtual'
    OVM_HOST = 'OVM host'
    OVM_VIRTUAL = 'OVM virtual'
    PHYSICAL = 'Physical'
    PRIMARY_LDOM = 'Primary LDOM'
    RDS_INSTANCE = 'Amazon RDS instance'
    UNKNOWN = '(unknown)'
    VIRTUAL = 'Virtual'
    VMWARE_ESXI_HOST = 'ESXi host'
    VMWARE_VCENTER_SERVER = 'vCenter server'
    VMWARE_VIRTUAL = 'VMware virtual'
    VPAR = 'vPar'
    MANAGING_VPAR = 'Managing vPar'  # According to Jasper, this is a useful distinction to make
    VPAR_IN_NPAR = 'vPar in nPar'  # TODO: sunset this
    WPAR = 'WPAR'


# key is more specific machine type, value is more generic
# only use this for types that are ALWAYS child types
HIERARCHICAL_TYPES = {
    # Virtualisation Technologies
    MachineTypes.GENERIC_VIRTUAL: [MachineTypes.VIRTUAL],
    MachineTypes.HYPER_V_VIRTUAL: [MachineTypes.VIRTUAL],
    MachineTypes.IVM_VIRTUAL: [MachineTypes.VIRTUAL],
    MachineTypes.OLKVM_VIRTUAL: [MachineTypes.VIRTUAL],
    MachineTypes.OVM_VIRTUAL: [MachineTypes.VIRTUAL],
    MachineTypes.VMWARE_VIRTUAL: [MachineTypes.VIRTUAL],
    # Virtual Partitioning Technologies
    MachineTypes.VPAR: [MachineTypes.VIRTUAL],
    MachineTypes.MANAGING_VPAR: [MachineTypes.VPAR, MachineTypes.VIRTUAL],
    # Physical Partitioning Technologies
    MachineTypes.LPAR: [MachineTypes.PHYSICAL],
    MachineTypes.NPAR: [MachineTypes.PHYSICAL],
    MachineTypes.WPAR: [MachineTypes.PHYSICAL],
}

# If two nodes are directly connected then they are compatible types
# E.g.
# GLOBAL_ZONE is connected to PHYSICAL
# NON_GLOBAL_ZONE is also connected to PHYSICAL
# but GLOBAL_ZONE is NOT directly connected to NON_GLOBAL_ZONE
# GLOBAL_ZONE and NON_GLOBAL_ZONE are not compatible types because they are only connected *indirectly*
COMPATIBLE_TYPES = CompatibilityGraph(
    {
        **HIERARCHICAL_TYPES,
        MachineTypes.PHYSICAL: [
            # Virtualisation Hosts
            MachineTypes.GENERIC_HOST,
            MachineTypes.HYPER_V_HOST,
            MachineTypes.IVM_HOST,
            MachineTypes.OLKVM_HOST,
            MachineTypes.OVM_HOST,
            MachineTypes.VMWARE_ESXI_HOST,
            # Solaris Zones
            MachineTypes.PRIMARY_LDOM,
            MachineTypes.GLOBAL_ZONE,
            MachineTypes.NON_GLOBAL_ZONE,
            MachineTypes.PRIMARY_LDOM,
            # Partitioning Technologies that can be physical or virtual
            MachineTypes.MANAGING_VPAR,
            MachineTypes.PRIMARY_LDOM,
        ],
        MachineTypes.VIRTUAL: [
            MachineTypes.AZURE_INSTANCE,
            MachineTypes.VMWARE_VCENTER_SERVER,
        ],
        # Solaris Zones
        MachineTypes.GLOBAL_ZONE: [MachineTypes.NON_PRIMARY_LDOM, MachineTypes.PRIMARY_LDOM],
        MachineTypes.NON_GLOBAL_ZONE: [MachineTypes.NON_PRIMARY_LDOM, MachineTypes.PRIMARY_LDOM],
        # Cloud
        MachineTypes.AZURE_INSTANCE: [
            MachineTypes.VIRTUAL,
            # This is to account for a quirk in flexera identifying Azure VMs as HyperV
            MachineTypes.HYPER_V_VIRTUAL,
        ],
        MachineTypes.EC2_INSTANCE: [],
        MachineTypes.RDS_INSTANCE: [],
        MachineTypes.GENERIC_CLOUD_INSTANCE: [],
        # Just here while these machine types exist
        MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM: [],
        MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM: [],
        MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM: [],
        MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM: [],
        MachineTypes.MANAGING_VPAR_IN_NPAR: [],
        MachineTypes.VPAR_IN_NPAR: [],
        MachineTypes.LPAR_MACHINE: [],
        # Should be compatible with all types
        MachineTypes.UNKNOWN: MachineTypes.__members__.values(),
    },
)


# simple operators to help with checks that were previously performed in arangodb
def not_in(a, b):
    return a not in b


def starts_with(a, b):
    if not isinstance(a, str):
        return False
    return a.startswith(b)


def not_starts_with(a, b):
    return not starts_with(a, b)


RELATIONS_FOR_MACHINE_TYPE_MAPPING = {
    paths.ConsolidatedAbstractMachine.to_ldom_config,
    paths.ConsolidatedAbstractMachine.to_zone_config,
    paths.ConsolidatedAbstractMachine.to_physical_machine,
    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_vmware_config_from_host,
    paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_lpar_config,
    paths.ConsolidatedAbstractMachine.to_wpar_config,
    paths.ConsolidatedAbstractMachine.to_ovm_config,
    paths.ConsolidatedAbstractMachine.to_kvm_config,
    paths.ConsolidatedAbstractMachine.to_managed_kvm_config,
    paths.ConsolidatedAbstractMachine.to_software_component,
    paths.ConsolidatedAbstractMachine.to_cloud_config,
    paths.ConsolidatedAbstractMachine.to_npar_config,
    paths.ConsolidatedAbstractMachine.to_vpar_config,
    paths.ConsolidatedAbstractMachine.to_ivm_config,
    paths.ConsolidatedAbstractMachine.to_hyperv_config,
    paths.ConsolidatedAbstractMachine.to_generic_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_generic_config_from_host,
}

MACHINE_TYPE_CHECKS = {
    MachineTypes.GLOBAL_ZONE: {
        paths.ConsolidatedAbstractMachine.to_zone_config: [(all, 'zone_name', eq, 'global')],
    },
    MachineTypes.NON_GLOBAL_ZONE: {
        paths.ConsolidatedAbstractMachine.to_zone_config: [(all, 'zone_name', ne, 'global')],
    },
    MachineTypes.PRIMARY_LDOM: {
        paths.ConsolidatedAbstractMachine.to_ldom_config: [(all, 'name', eq, 'primary')],
    },
    MachineTypes.NON_PRIMARY_LDOM: {
        paths.ConsolidatedAbstractMachine.to_ldom_config: [(all, 'name', ne, 'primary')],
    },
    MachineTypes.PHYSICAL: {
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
    },
    MachineTypes.VMWARE_ESXI_HOST: {
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'esxi')],
    },
    MachineTypes.VMWARE_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual: True,
    },
    MachineTypes.VMWARE_VCENTER_SERVER: {
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'vcenter server')],
        paths.ConsolidatedAbstractMachine.to_vmware_config_from_host: True,
    },
    MachineTypes.VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
    },
    MachineTypes.LPAR: {
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        paths.ConsolidatedAbstractMachine.to_lpar_config: True,
    },
    MachineTypes.WPAR: {
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        paths.ConsolidatedAbstractMachine.to_wpar_config: True,
    },
    MachineTypes.OVM_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        paths.ConsolidatedAbstractMachine.to_ovm_config: True,
    },
    MachineTypes.OVM_HOST: {
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'oracle vm manager')],
    },
    MachineTypes.EC2_INSTANCE: {
        paths.ConsolidatedAbstractMachine.to_cloud_config: [
            (any, 'provider', eq, 'amazon'),
            (any, 'family', not_starts_with, 'db'),
        ],
    },
    MachineTypes.RDS_INSTANCE: {
        paths.ConsolidatedAbstractMachine.to_cloud_config: [
            (any, 'provider', eq, 'amazon'),
            (any, 'family', starts_with, 'db'),
        ],
    },
    MachineTypes.AZURE_INSTANCE: {
        paths.ConsolidatedAbstractMachine.to_cloud_config: [(any, 'provider', eq, 'microsoft')],
    },
    MachineTypes.GENERIC_CLOUD_INSTANCE: {
        paths.ConsolidatedAbstractMachine.to_cloud_config: [(all, 'provider', not_in, ('amazon', 'microsoft'))],
    },
    MachineTypes.NPAR: {
        paths.ConsolidatedAbstractMachine.to_npar_config: True,
    },
    MachineTypes.VPAR: {
        paths.ConsolidatedAbstractMachine.to_vpar_config: True,
    },
    MachineTypes.MANAGING_VPAR: {
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'vpar application software')],
        paths.ConsolidatedAbstractMachine.to_vpar_config: True,
    },
    MachineTypes.IVM_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_ivm_config: True,
    },
    MachineTypes.IVM_HOST: {
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'integrity virtual machine')],
    },
    MachineTypes.HYPER_V_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        paths.ConsolidatedAbstractMachine.to_hyperv_config: True,
    },
    MachineTypes.HYPER_V_HOST: {
        paths.ConsolidatedAbstractMachine.to_software_component: [(any, 'name', eq, 'hyper-v')],
    },
    MachineTypes.OLKVM_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True,
        paths.ConsolidatedAbstractMachine.to_kvm_config: True,
    },
    MachineTypes.OLKVM_HOST: {
        paths.ConsolidatedAbstractMachine.to_managed_kvm_config: True,
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
    },
    MachineTypes.GENERIC_VIRTUAL: {
        paths.ConsolidatedAbstractMachine.to_generic_config_from_virtual: True,
    },
    MachineTypes.GENERIC_HOST: {
        paths.ConsolidatedAbstractMachine.to_physical_machine: True,
        paths.ConsolidatedAbstractMachine.to_generic_config_from_host: True,
    },
}


def check_machine_type(machine, checks):
    """Run machine type checks on a machine and return the result.

    `checks` are of the following format: keys are paths to related records and
    values are either boolean (checking that the relation exists) or a list of tuples
    where each tuple contains 4 entries:
        - collector (`any`/`all`) to indicate if the value must match for all related records, or at least 1
        - attribute (str) of the related record to compare the value of
        - operator (function) to be used to compare the values
        - value (any type) to compare with that of the related record
    .
    If any checks fail, return `False` early.

    Args:
        machine: the ConsolidatedAbstractMachine to run the checks against
        checks: A dict containing the checks to perform.

    Returns:
        A boolean value of whether all checks pass (True) or if any fail (False).

    Raises:
        ValueError when `checks` is not of the expected format.

    Caveats:
        This assumes all relevant `_related` entries to be present on the machine.
        If a relation is not present it will act as though it is present but empty.
    """
    if not isinstance(checks, dict):
        raise ValueError(f'Expected `checks` to be of type `dict`, got `{type(checks)}`.')
    for path, check_value in checks.items():
        related_models = machine._related.get(path)
        # if it's a bool, we are just testing that a relation exists or not
        if isinstance(check_value, bool):
            if bool(related_models) != check_value:
                return False
        elif isinstance(check_value, list):
            return all(check_tuple(check, related_models) for check in check_value)

        else:
            raise ValueError(
                f'Expected value in dict `checks` to be bool or list got type `{type(check_value)}` for key `{path}`.',
            )
    return True


def check_tuple(check, related_models):
    """Check a tuple against an attribute of related models.

    Args:
        check (tuple): A tuple containing the collector function, attribute name,
            operator function, and value to check against.
        related_models (list): A list of related models to perform the check on.

    Returns:
        bool: True if all checks pass, False otherwise.
    """
    # if the relation doesn't exist, return early
    if not related_models:
        return False
    collector, attribute, operator, value = check
    check_result = collector(operator(getattr(model, attribute), value) for model in related_models)
    return check_result


def get_machine_types(machine, relations_prepopulated=False):
    """Get all machine types for a machine.

    Args:
        machine: the ConsolidatedAbstractMachine to get machine types for
        relations_prepopulated: boolean (default=`False`) indicating if the required `_related' are already present
            on `machine`. If `False`, the `_related` on the machine will be checked and, if any are missing, populated.
            This should only be set to True from trusted places like `get_all_machine_types` as this is an optimisation measure.

    Returns:
        A list of MachineType values

    Caveats:
        This will automatically add any hierarchical
    """
    if not relations_prepopulated and not RELATIONS_FOR_MACHINE_TYPE_MAPPING.issubset(machine._related):
        machine_with_relations = db.get(
            infrastructure.ConsolidatedAbstractMachine,
            _id=machine._id,
            select_related=RELATIONS_FOR_MACHINE_TYPE_MAPPING,
        )
    else:
        machine_with_relations = machine

    result = [
        machine_type
        for machine_type, checks in MACHINE_TYPE_CHECKS.items()
        if check_machine_type(machine_with_relations, checks)
    ]

    # Remove hierarchical parent types
    if len(result) > 1:
        for child_type, parent_types in HIERARCHICAL_TYPES.items():
            if child_type in result and not set(parent_types).isdisjoint(result):
                result = [machine_type for machine_type in result if machine_type not in parent_types]

    if not result:
        result = [MachineTypes.UNKNOWN]

    return result


def get_all_machine_types():
    machines = db.all(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=RELATIONS_FOR_MACHINE_TYPE_MAPPING,
    )
    return {machine: get_machine_types(machine, relations_prepopulated=True) for machine in machines}


MACHINE_TYPES_BATCH_SIZE = 2000


def get_machine_types_bulk(machines):
    """Get the machine types for many machines, fetching the required relations with one query per batch.

    Equivalent to calling `get_machine_types` for each machine, which needs a query per machine.

    Returns:
        A mapping of the machine `_id` to its list of MachineType values

    """
    machine_ids = list(dict.fromkeys(machine._id for machine in machines))
    machine_types = {}
    for start in range(0, len(machine_ids), MACHINE_TYPES_BATCH_SIZE):
        machines_with_relations = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            select_related=list(RELATIONS_FOR_MACHINE_TYPE_MAPPING),
            _id__in=machine_ids[start : start + MACHINE_TYPES_BATCH_SIZE],
        )
        for machine in machines_with_relations:
            machine_types[machine._id] = get_machine_types(machine, relations_prepopulated=True)

    # Machines which were not found, e.g. ignored ones, are handled as get_machine_types does
    for machine in machines:
        if machine._id not in machine_types:
            machine_types[machine._id] = get_machine_types(machine)

    return machine_types


@registered_lru_cache
def create_machine_type_map():
    # Centralized paths from shared.consolidated_paths
    path_to_ldomconfig = paths.ConsolidatedAbstractMachine.to_ldom_config
    path_to_zoneconfig = paths.ConsolidatedAbstractMachine.to_zone_config
    path_to_physicalmachine = paths.ConsolidatedAbstractMachine.to_physical_machine
    path_to_virtualconfig = paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual
    path_to_managed_vmwareconfig = paths.ConsolidatedAbstractMachine.to_vmware_config_from_host
    path_to_vmwareconfig = paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual
    path_to_lparconfig = paths.ConsolidatedAbstractMachine.to_lpar_config
    path_to_wparconfig = paths.ConsolidatedAbstractMachine.to_wpar_config
    path_to_ovm_config = paths.ConsolidatedAbstractMachine.to_ovm_config
    path_to_kvm_config = paths.ConsolidatedAbstractMachine.to_kvm_config
    path_to_managed_kvm_config = paths.ConsolidatedAbstractMachine.to_managed_kvm_config
    path_to_cloudconfig = paths.ConsolidatedAbstractMachine.to_cloud_config
    path_to_nparconfig = paths.ConsolidatedAbstractMachine.to_npar_config
    path_to_vparconfig = paths.ConsolidatedAbstractMachine.to_vpar_config
    path_to_ivm_config = paths.ConsolidatedAbstractMachine.to_ivm_config
    path_to_hyperv_config = paths.ConsolidatedAbstractMachine.to_hyperv_config
    path_to_generic_config = paths.ConsolidatedAbstractMachine.to_generic_config_from_virtual
    path_to_generic_config_from_host = paths.ConsolidatedAbstractMachine.to_generic_config_from_host

    # EACH-prefixed and field-suffixed paths
    path_to_each_vmwareconfig = paths.ConsolidatedAbstractMachine.to_each_vmware_config_from_virtual
    path_to_each_ovm_config = paths.ConsolidatedAbstractMachine.to_each_ovm_config
    path_to_each_kvm_config = paths.ConsolidatedAbstractMachine.to_each_kvm_config
    path_to_softwarecomponent_name = paths.ConsolidatedAbstractMachine.to_software_component_name
    path_to_softwarecomponent_name_ne = paths.ConsolidatedAbstractMachine.to_each_software_component_name_ne
    path_to_cloudconfig_provider = paths.ConsolidatedAbstractMachine.to_cloud_config_provider
    path_to_cloudconfig_provider_notin = paths.ConsolidatedAbstractMachine.to_cloud_config_provider_notin
    path_to_cloudconfig_family_like = paths.ConsolidatedAbstractMachine.to_cloud_config_family_like
    path_to_each_hyperv_config = paths.ConsolidatedAbstractMachine.to_each_hyperv_config
    path_to_generic_hypervisor_name = paths.ConsolidatedAbstractMachine.to_software_component_name

    solaris_zones_in_ldoms = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: True,
            path_to_zoneconfig: True,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    ldom_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: True,
            path_to_zoneconfig: False,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    global_solaris_zones = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: True,
            path_to_physicalmachine: True,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    non_global_solaris_zones = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: True,
            path_to_physicalmachine: False,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    physical_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: True,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
            path_to_softwarecomponent_name_ne: 'esxi',
        },
    )

    esxi_physical_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_physicalmachine: True,
            path_to_softwarecomponent_name: 'esxi',
        },
    )
    vmware_virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: False,
            path_to_virtualconfig: True,
            path_to_vmwareconfig: True,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_each_ovm_config: False,
            path_to_each_kvm_config: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    vcenter_server_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name: 'vcenter server',
            path_to_managed_vmwareconfig: True,
        },
    )

    virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: False,
            path_to_virtualconfig: True,
            path_to_generic_config: False,
            path_to_each_vmwareconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_each_ovm_config: False,
            path_to_each_kvm_config: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    lpar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: True,
            path_to_virtualconfig: False,
            path_to_lparconfig: True,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
        },
    )

    wpar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: True,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: True,
            path_to_cloudconfig: False,
        },
    )

    ovm_virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: False,
            path_to_virtualconfig: True,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_ovm_config: True,
            path_to_each_kvm_config: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    ovm_host_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name: 'oracle vm manager',
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_wparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    amazon_rds_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_cloudconfig_provider: 'amazon',
            path_to_cloudconfig_family_like: 'db%',
        },
    )

    amazon_ec2_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_cloudconfig_provider: 'amazon',
        },
    )

    microsoft_azure_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_cloudconfig_provider: 'microsoft',
        },
    )

    generic_cloud_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_cloudconfig_provider_notin: ('amazon', 'microsoft'),
        },
    )

    npar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_virtualconfig: False,
            path_to_wparconfig: False,
            path_to_lparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: True,
            path_to_vparconfig: False,
            path_to_ivm_config: False,
        },
    )

    vpar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: True,
            path_to_ivm_config: False,
        },
    )

    managing_vpar_in_npar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name: 'vpar application software',
            path_to_nparconfig: True,
        },
    )

    vpar_in_npar_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name_ne: 'vpar application software',
            path_to_nparconfig: True,
            path_to_vparconfig: True,
        },
    )

    ivm_virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_virtualconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_cloudconfig: False,
            path_to_ivm_config: True,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
        },
    )

    ivm_host_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name: 'integrity virtual machine',
            path_to_cloudconfig: False,
        },
    )

    hyper_v_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: False,
            path_to_virtualconfig: True,
            path_to_vmwareconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_each_ovm_config: False,
            path_to_each_kvm_config: False,
            path_to_cloudconfig: False,
            path_to_hyperv_config: True,
            path_to_nparconfig: False,
            path_to_ivm_config: False,
            path_to_vparconfig: False,
        },
    )

    hyper_v_host_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_softwarecomponent_name: 'hyper-v',
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_wparconfig: False,
            path_to_ivm_config: False,
            path_to_each_hyperv_config: False,
        },
    )

    kvm_virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_ldomconfig: False,
            path_to_zoneconfig: False,
            path_to_physicalmachine: False,
            path_to_virtualconfig: True,
            path_to_vmwareconfig: False,
            path_to_lparconfig: False,
            path_to_wparconfig: False,
            path_to_each_ovm_config: False,
            path_to_kvm_config: True,
            path_to_cloudconfig: False,
            path_to_each_hyperv_config: False,
            path_to_nparconfig: False,
            path_to_ivm_config: False,
            path_to_vparconfig: False,
        },
    )

    kvm_host_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_managed_kvm_config: True,
            path_to_physicalmachine: True,
            path_to_cloudconfig: False,
            path_to_nparconfig: False,
            path_to_vparconfig: False,
            path_to_wparconfig: False,
            path_to_ivm_config: False,
        },
    )

    generic_virtual_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_generic_config: True,
            path_to_virtualconfig: True,
            path_to_physicalmachine: False,
        },
    )

    generic_host_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            path_to_physicalmachine: True,
            path_to_generic_config_from_host: True,
            path_to_generic_hypervisor_name: 'generic hypervisor',
        },
    )

    result = defaultdict(lambda: '(unknown)')
    for machine in solaris_zones_in_ldoms:
        ldom_configuration = db.get_one_related(machine, path_to_ldomconfig)
        zone_configuration = db.get_one_related(machine, path_to_zoneconfig)
        if ldom_configuration.name == 'primary':
            if zone_configuration.zone_name == 'global':
                result[machine] = MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM
            else:
                result[machine] = MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM
        elif zone_configuration.zone_name == 'global':
            result[machine] = MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM
        else:
            result[machine] = MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM
    for machine in ldom_machines:
        ldom_configuration = db.get_one_related(machine, path_to_ldomconfig)
        if ldom_configuration.name == 'primary':
            result[machine] = MachineTypes.PRIMARY_LDOM
        else:
            result[machine] = MachineTypes.NON_PRIMARY_LDOM
    for machine in global_solaris_zones:
        zone_configuration = db.get_one_related(machine, path_to_zoneconfig)
        if zone_configuration.zone_name == 'global':
            result[machine] = MachineTypes.GLOBAL_ZONE
    for machine in non_global_solaris_zones:
        zone_configuration = db.get_one_related(machine, path_to_zoneconfig)
        if zone_configuration.zone_name != 'global':
            result[machine] = MachineTypes.NON_GLOBAL_ZONE
    for machine in physical_machines:
        result[machine] = MachineTypes.PHYSICAL
    for machine in esxi_physical_machines:
        result[machine] = MachineTypes.VMWARE_ESXI_HOST
    for machine in vmware_virtual_machines:
        result[machine] = MachineTypes.VMWARE_VIRTUAL
    for machine in vcenter_server_machines:
        result[machine] = MachineTypes.VMWARE_VCENTER_SERVER
    for machine in virtual_machines:
        result[machine] = MachineTypes.VIRTUAL
    for machine in lpar_machines:
        result[machine] = MachineTypes.LPAR
    for machine in wpar_machines:
        result[machine] = MachineTypes.WPAR
    for machine in ovm_virtual_machines:
        result[machine] = MachineTypes.OVM_VIRTUAL
    for machine in ovm_host_machines:
        result[machine] = MachineTypes.OVM_HOST
    for machine in amazon_ec2_machines:
        result[machine] = MachineTypes.EC2_INSTANCE
    for machine in amazon_rds_machines:
        result[machine] = MachineTypes.RDS_INSTANCE
    for machine in microsoft_azure_machines:
        result[machine] = MachineTypes.AZURE_INSTANCE
    for machine in generic_cloud_machines:
        result[machine] = MachineTypes.GENERIC_CLOUD_INSTANCE
    for machine in npar_machines:
        result[machine] = MachineTypes.NPAR
    for machine in managing_vpar_in_npar_machines:
        result[machine] = MachineTypes.MANAGING_VPAR_IN_NPAR
    for machine in vpar_in_npar_machines:
        result[machine] = MachineTypes.VPAR_IN_NPAR
    for machine in vpar_machines:
        result[machine] = MachineTypes.VPAR
    for machine in ivm_virtual_machines:
        result[machine] = MachineTypes.IVM_VIRTUAL
    for machine in ivm_host_machines:
        result[machine] = MachineTypes.IVM_HOST
    for machine in hyper_v_machines:
        result[machine] = MachineTypes.HYPER_V_VIRTUAL
    for machine in hyper_v_host_machines:
        result[machine] = MachineTypes.HYPER_V_HOST
    for machine in kvm_virtual_machines:
        result[machine] = MachineTypes.OLKVM_VIRTUAL
    for machine in kvm_host_machines:
        result[machine] = MachineTypes.OLKVM_HOST
    for machine in generic_virtual_machines:
        result[machine] = MachineTypes.GENERIC_VIRTUAL
    for machine in generic_host_machines:
        result[machine] = MachineTypes.GENERIC_HOST

    return result


def get_machine_host(machine, machine_type, hw_infrastructure_report=False):
    if machine_type[machine] == MachineTypes.OVM_VIRTUAL:
        path_to_software_component = paths.ConsolidatedAbstractMachine.to_managing_software_component_from_virtual
        path_to_physical_machine = paths.ConsolidatedSoftwareComponent.to_physical_machine_via_abstract_machine
        path_to_host = paths.ConsolidatedSoftwareComponent.to_abstract_machine

        try:
            software_component = db.get_one_related(
                machine,
                path_to_software_component,
                **{path_to_physical_machine: True},
            )
            host_machine = db.get_one_related(software_component, path_to_host)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return host_machine
    elif machine_type[machine] in [
        MachineTypes.NON_GLOBAL_ZONE,
        MachineTypes.NON_GLOBAL_ZONE_NON_PRIMARY_LDOM,
        MachineTypes.NON_GLOBAL_ZONE_PRIMARY_LDOM,
    ]:
        # For non-global solaris zones, report the name of the global solaris zone
        path_to_global_zone_abstract_machine = paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config
        try:
            global_machine = db.get_one_related(machine, path_to_global_zone_abstract_machine)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return global_machine
    elif machine_type[machine] in [
        MachineTypes.NON_PRIMARY_LDOM,
        MachineTypes.GLOBAL_ZONE_NON_PRIMARY_LDOM,
    ]:
        # For non-primary LDOMs, report the name of the primary LDOM.
        # Note: non-global solaris zones not included, as the global needs to be reported
        path_to_primary_ldom_abstract_machine = paths.ConsolidatedAbstractMachine.to_managing_host_via_ldom_config
        try:
            primary_machine = db.get_one_related(machine, path_to_primary_ldom_abstract_machine)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return primary_machine
    elif machine_type[machine] in [
        MachineTypes.GENERIC_HOST,
        MachineTypes.GLOBAL_ZONE,
        MachineTypes.GLOBAL_ZONE_PRIMARY_LDOM,
        MachineTypes.OVM_HOST,
        MachineTypes.OLKVM_HOST,
        MachineTypes.HYPER_V_HOST,
        MachineTypes.VMWARE_VCENTER_SERVER,
        MachineTypes.IVM_HOST,
        MachineTypes.NPAR,
        MachineTypes.MANAGING_VPAR_IN_NPAR,
    ]:
        return machine
    elif machine_type[machine] == MachineTypes.GENERIC_VIRTUAL:
        try:
            path_to_generic_host = paths.ConsolidatedAbstractMachine.to_generic_host_via_generic_config
            host = db.get_one_related(machine, path_to_generic_host)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return host
    elif machine_type[machine] == MachineTypes.HYPER_V_VIRTUAL:
        try:
            path_to_hyper_v_host = paths.ConsolidatedAbstractMachine.to_hyperv_host_via_hyperv_config
            host = db.get_one_related(machine, path_to_hyper_v_host)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return host
    elif machine_type[machine] == MachineTypes.VMWARE_VIRTUAL and not hw_infrastructure_report:
        # First try to find the vCenter server
        try:
            path_to_vcenter_from_vmware_virtual = paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config
            vcenter_machine = db.get_one_related(machine, path_to_vcenter_from_vmware_virtual)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            # Try to find the ESXi host when vCenter is not found
            try:
                path_to_esxi_host_from_vmware_virtual = paths.ConsolidatedAbstractMachine.to_esxi_host_via_vmware_config
                esxi_machine = db.get_one_related(machine, path_to_esxi_host_from_vmware_virtual)
            except (MultipleObjectsReturned, ObjectDoesNotExist):
                return None
            return esxi_machine
        return vcenter_machine
    elif machine_type[machine] == MachineTypes.VMWARE_VIRTUAL and hw_infrastructure_report:
        # Try to find the ESXi host when vCenter is not found
        try:
            path_to_esxi_host_from_vmware_virtual = paths.ConsolidatedAbstractMachine.to_esxi_host_via_vmware_config
            esxi_machine = db.get_one_related(machine, path_to_esxi_host_from_vmware_virtual)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return esxi_machine
    elif machine_type[machine] == MachineTypes.IVM_VIRTUAL:
        path_to_ivm_host_abstract_machine = paths.ConsolidatedAbstractMachine.to_ivm_host_via_ivm_config
        try:
            host_machine = db.get_one_related(machine, path_to_ivm_host_abstract_machine)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return host_machine
    elif machine_type[machine] == MachineTypes.VPAR or machine_type[machine] == MachineTypes.VPAR_IN_NPAR:
        path_to_vpar_host_abstract_machine = paths.ConsolidatedAbstractMachine.to_vpar_host_via_vpar_config
        try:
            host_machine = db.get_one_related(machine, path_to_vpar_host_abstract_machine)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            return None
        return host_machine
    else:
        try:
            # First check if a vCenter server can be found
            path_to_vcenter_from_esxi = paths.ConsolidatedAbstractMachine.to_managing_host_from_host
            vcenter_machine = db.get_one_related(machine, path_to_vcenter_from_esxi)
        except (MultipleObjectsReturned, ObjectDoesNotExist):
            # Check if this is an ESXi host when vCenter server is not found
            try:
                path_to_vmware_configuration_from_host = (
                    paths.ConsolidatedAbstractMachine.to_vmware_virtual_configuration_from_host
                )
                db.get_one_related(machine, path_to_vmware_configuration_from_host)
            except (MultipleObjectsReturned, ObjectDoesNotExist):
                path_to_host = paths.ConsolidatedAbstractMachine.to_host_machine_via_virtual_configuration_has_relation
                path_to_physicalmachine = paths.ConsolidatedAbstractMachine.to_physical_machine
                try:
                    physicalmachine_machine = db.get_one_related(
                        machine,
                        path_to_host,
                        **{path_to_physicalmachine: True},
                    )
                except (MultipleObjectsReturned, ObjectDoesNotExist):
                    path_to_host_manages_relation = (
                        paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config
                    )
                    path_to_physicalmachine = paths.ConsolidatedAbstractMachine.to_physical_machine
                    try:
                        physicalmachine_machine = db.get_one_related(
                            machine,
                            path_to_host_manages_relation,
                            **{path_to_physicalmachine: True},
                        )
                    except (MultipleObjectsReturned, ObjectDoesNotExist):
                        return None
                    return physicalmachine_machine
                return physicalmachine_machine
            return machine
        return vcenter_machine


def find_software_version_for_db_feature(db_feature):
    """Get database software component version for a given database feature."""
    path_to_software = paths.ConsolidatedDbFeatureCatalog.to_software_component_via_db_instance

    software_components = db.get_related(db_feature, path_to_software)

    if not software_components:
        path_to_software = paths.ConsolidatedDbFeatureCatalog.to_software_component_via_container_db_instance

        software_components = db.get_related(db_feature, path_to_software)

    if not software_components:
        raise ObjectDoesNotExist('Could not find any related SoftwareComponent', model_class=None)

    versions = {software_component.version for software_component in software_components}
    versions.discard(None)

    if len(versions) > 1:
        raise MultipleObjectsReturned('Found multiple different software versions', model_class=None)
    elif versions:
        return versions.pop()


def get_applied_tags_for_model(model):
    """Given a model, return Tags that "AppliesTo" the model.

    Preference is given to tags that come from Provided sources so, if any exist,
    other tags with the same key from non-Provided sources will not be returned.

    If multiple tags from Provided Sources with the same key are found, they will all be returned
    even if they have different values. If tags from provided sources should be checked for conflicting values,
    that should be done in `consolidation/sanity_checks.py`.

    """
    tags = []

    if path_to_tag in model._related:
        related_tags = model._related[path_to_tag]
    else:
        related_tags = db.get_related(model, path_to_tag)

    for _, tag_group in groupby(sorted(related_tags, key=attrgetter('key')), attrgetter('key')):
        tag_group = list(tag_group)
        # Try to get a provided tag
        tags_for_key = [tag for tag in tag_group if tag.provided]
        # If it doesn't exist, try to get it from non-provided
        if not tags_for_key:
            tags_for_key = [tag for tag in tag_group if not tag.provided]
        tags.extend(tags_for_key)
    return tags


def report_failure(results):
    failure_count = sum(1 for section in results if section['errors'])

    if failure_count:
        try:
            failure_impact = max(section['impact'] for section in results)
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(
            count=failure_count,
            status=failure_impact,
            message=f'{failure_count} section(s) with errors/messages',
        )


def get_java_products(abstract_machine, get_related_software=False):
    path_to_product = paths.ConsolidatedAbstractMachine.to_software_product_via_software_component
    path_from_product_to_software_component = paths.SoftwareProductCoverage.to_software_component

    java_products = db.get_related(
        abstract_machine,
        path_to_product,
        name__in=(
            ProductName.JAVA.value,
            ProductName.JAVA_FLIGHT_RECORDER.value,
            ProductName.JAVA_MISSION_CONTROL.value,
            ProductName.JAVA_PLATFORM.value,
            ProductName.JAVA_VM.value,
            ProductName.JDK.value,
            ProductName.JRE.value,
            ProductName.JROCKIT.value,
            ProductName.JROCKIT_JDK.value,
            ProductName.JROCKIT_JRE.value,
        ),
        publisher__in=('sun', 'oracle', None),
        select_related=[path_from_product_to_software_component] if get_related_software else [],
    )

    return java_products


def is_java_in_software_component_name(software_component):
    return software_component.name and 'java' in software_component.name
