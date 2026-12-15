# %% [markdown]
# # ZAE Run Overview Outcome
#
# This task creates a ZAE run overview describing the infrastructure and relevance of certain hw aspects of the customers infrastructure.

# %%
from itertools import combinations

from first import first
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils import reporting
from taskrunner.task_utils.reporting import ReportField

from identification.reports.software_deployment_details import SddReport
from licensing.metrics import HardwareClass
from shared import consolidated_paths as paths

# %%
INPUT = ['licensing_done']
OUTPUT = ['file~6_high_level_infrastructure_overview.xlsx']

# %%
# Infrastructure paths — all sourced from the central registry.
path_to_ovm_configuration_managed = paths.ConsolidatedAbstractMachine.to_managed_ovm_config
path_to_oracle_linux_kvm_configuration_managed = paths.ConsolidatedAbstractMachine.to_managed_kvm_config
path_to_vmware_configuration_has = paths.ConsolidatedAbstractMachine.to_vmware_virtual_configuration_from_host
path_to_ldom_configuration = paths.ConsolidatedAbstractMachine.to_ldom_config
path_to_zone_configuration = paths.ConsolidatedAbstractMachine.to_zone_config
path_to_cloud_configuration = paths.ConsolidatedAbstractMachine.to_cloud_config
path_through_virtual_configuration_manages_to_host = (
    paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config
)
path_through_zone_configuration_manages_to_host = (
    paths.ConsolidatedZoneConfigurationRunOverview.to_managing_host_via_managing_software_component
)
path_to_virtual_configuration_through_has_software = (
    paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component
)
path_to_ovm_configuration = paths.ConsolidatedAbstractMachine.to_ovm_config
path_to_kvm_configuration = paths.ConsolidatedAbstractMachine.to_kvm_config
path_to_lpar_configuration = paths.ConsolidatedAbstractMachine.to_lpar_config
path_to_vmware_configuration = paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual
path_to_hvm_configuration = paths.ConsolidatedAbstractMachine.to_hvm_config
path_to_hyper_v_configuration = paths.ConsolidatedAbstractMachine.to_hyperv_config
path_to_ivm_configuration = paths.ConsolidatedAbstractMachine.to_ivm_config
path_to_npar_configuration = paths.ConsolidatedAbstractMachine.to_npar_config
path_to_vpar_configuration = paths.ConsolidatedAbstractMachine.to_vpar_config
path_to_wpar_configuration = paths.ConsolidatedAbstractMachine.to_wpar_config

# Tangible paths
path_to_physical_machine = paths.ConsolidatedAbstractMachine.to_physical_machine

# Software paths
path_to_software_product = paths.ConsolidatedAbstractMachineReports.to_software_products_via_belongs_to

# Licensable unit paths
path_to_licensable_unit = paths.ConsolidatedAbstractMachineReports.to_licensable_units_via_belongs_to

# Evidence file paths
path_from_parent_data_to_evidence_file = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA


# %%
def has_product_of_type(abstract_machine, product_group):
    """Use the software classification method from the SDD.

    Expected return value of the SDD classification method is a ReportGroup
    object with multiple ReportFields. This needs to be unpacked.

    The return value of this function is True if the abstract machine has software products
    and any of those products is of product_group type. Otherwise it returns False.

    """
    sdd = SddReport(sheet_type='Complete', report='infrastructure_overview')
    software_components_counts = sdd.get_software_component_counts(abstract_machine)
    if not software_components_counts:
        return False

    return any(product_group == field.header for field in software_components_counts[0].fields)


# %%
def get_evidence_set_types_for_machines(abstract_machines):
    evidence_types_for_all_abstract_machines = set()

    for machine in abstract_machines:
        for evidence_file in machine._related[path_from_parent_data_to_evidence_file]:
            if evidence_file.identified_evidence_set_type in ['fnms_reports', 'sccm', 'snow']:
                evidence_types_for_all_abstract_machines.add(
                    f'{evidence_file.identified_evidence_set_type} {evidence_file.identified_type}',
                )
            else:
                evidence_types_for_all_abstract_machines.add(evidence_file.identified_evidence_set_type)

    return evidence_types_for_all_abstract_machines


# %%
def get_machines_with_products(abstract_machines, product_group=None):
    if product_group:
        return [
            machine
            for machine in abstract_machines
            if machine._related[path_to_software_product] and has_product_of_type(machine, product_group)
        ]
    return [machine for machine in abstract_machines if machine._related[path_to_software_product]]


# %%
def report_per_machine_set(abstract_machines):
    machines_with_products = len(get_machines_with_products(abstract_machines))
    return {
        'Total machine count': len(abstract_machines),
        'Unique machines with Software': machines_with_products,
        'Unique DB machines': len(get_machines_with_products(abstract_machines, 'Database')),
        'Unique FMW machines': len(get_machines_with_products(abstract_machines, 'Middleware')),
        'Unique Java machines': len(get_machines_with_products(abstract_machines, 'Java')),
        'Established PROC': None,
        'Assumed PROC': None,
        'Evidence Types': get_evidence_set_types_for_machines(abstract_machines),
        'variant': reporting.CellVariant.PERFECT if machines_with_products == 0 else None,
    }


# %%
def machine_is_classified_as(machine, hardware_class):
    """Use the calculated licensable units to determine the hardware technology.

    This method is not optimal for the classification, but its advantage is that
    it reuses licensable unit logic. The main issue is that a single machine can
    get multiple licensable unit calculations and as such, a machine could be
    classified in multiple different classes.

    """
    for licensable_unit in machine._related[path_to_licensable_unit]:
        return any(hardware_class in key for key, _ in licensable_unit)


# %%
def filter_machines(machines, hardware_class):
    return [machine for machine in machines if machine_is_classified_as(machine, hardware_class)]


# %%
def define_cell_color(report):
    critical_bad_categories = [
        ('VMware', 'ESXi hosts with conflicting virtual configuration'),
        ('VMware', 'VMware virtual machines with known host and conflicting virtual configuration'),
        ('VMware', 'VMware virtual machines with unknown host and conflicting virtual configuration'),
    ]

    bad_bad_categories = [
        ('VMware', 'VMware virtual machines with unknown hosts and non-conflicting virtual configuration'),
    ]

    bad_moderate_categories = [
        ('floating', 'Unidentified floating'),
    ]

    bad_fine_categories = [
        ('Cloud machines', 'Other cloud'),
        ('OVM x86', 'OVM x86 virtual machines not linked to host'),
        ('Oracle Linux KVM', 'Oracle Linux KVM virtual machines not linked to host'),
        ('OVM SPARC', 'Primary domain with Solaris zones and unknown hardware'),
        ('OVM SPARC', 'Non-Primary domain with Solaris zones and unknown primary'),
        ('OVM SPARC', 'Primary domain without Solaris zones and unknown hardware'),
        ('OVM SPARC', 'Non-Primary domain without Solaris zones and unknown primary'),
        ('Oracle Solaris Zones', 'Non-Global Solaris zone with unknown Global'),
        ('Oracle Solaris Zones', 'Solaris zone without OVM SPARC and unknown hardware'),
    ]

    moderate_fine_categories = [
        ('floating', 'HVM Virtual'),
        ('floating', 'Hyper-V Virtual'),
        ('floating', 'IVM Virtual'),
        ('floating', 'nPar Virtual'),
        ('floating', 'vPar Virtual'),
        ('floating', 'WPAR Virtual'),
    ]

    moderate_great_categories = [
        ('IBM LPAR', 'LPAR not linked to physical machine'),
    ]

    for category, information in report.items():
        if category in (
            'All abstract machines',
            'Physical machines',
        ):
            continue
        for subcategory, subcategory_information in information.items():
            if not subcategory_information['Total machine count']:
                continue
            if (category, subcategory) in bad_bad_categories:
                subcategory_information['variant'] = reporting.CellVariant.BAD
            elif subcategory_information['Unique machines with Software']:
                if (category, subcategory) in critical_bad_categories:
                    subcategory_information['variant'] = reporting.CellVariant.CRITICAL
                elif (category, subcategory) in [*bad_fine_categories, *bad_moderate_categories]:
                    subcategory_information['variant'] = reporting.CellVariant.BAD
                elif (category, subcategory) in [*moderate_great_categories, *moderate_fine_categories]:
                    subcategory_information['variant'] = reporting.CellVariant.MODERATE
            else:
                if (category, subcategory) in critical_bad_categories:
                    subcategory_information['variant'] = reporting.CellVariant.BAD
                elif (category, subcategory) in bad_moderate_categories:
                    subcategory_information['variant'] = reporting.CellVariant.MODERATE
                elif (category, subcategory) in [*bad_fine_categories, *moderate_fine_categories]:
                    subcategory_information['variant'] = reporting.CellVariant.FINE
                elif (category, subcategory) in moderate_great_categories:
                    subcategory_information['variant'] = reporting.CellVariant.GREAT


# %%
def return_statistics_per_category():
    all_abstract_machines = db.all(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[
            path_to_software_product,
            path_to_licensable_unit,
            path_from_parent_data_to_evidence_file,
            path_to_ovm_configuration_managed,
            path_to_oracle_linux_kvm_configuration_managed,
            path_to_vmware_configuration_has,
            path_to_ldom_configuration,
            path_to_zone_configuration,
            path_to_physical_machine,
            path_to_cloud_configuration,
            path_through_virtual_configuration_manages_to_host,
            path_through_zone_configuration_manages_to_host,
            path_to_virtual_configuration_through_has_software,
            path_to_ovm_configuration,
            path_to_kvm_configuration,
            path_to_lpar_configuration,
            path_to_vmware_configuration,
            path_to_hvm_configuration,
            path_to_hyper_v_configuration,
            path_to_ivm_configuration,
            path_to_npar_configuration,
            path_to_vpar_configuration,
            path_to_wpar_configuration,
        ],
    )

    # handling physical machines
    all_physical_machines = filter_machines(all_abstract_machines, HardwareClass.PHYSICAL_MACHINE.value)
    ovm_x86_hosts = []
    oracle_linux_kvm_hosts = []
    vmware_hosts = []
    ovm_sparc_host = []
    solaris_host = []
    physical_machines = []

    for machine in all_physical_machines:
        if machine._related[path_to_ovm_configuration_managed]:
            ovm_x86_hosts.append(machine)
        elif machine._related[path_to_oracle_linux_kvm_configuration_managed]:
            oracle_linux_kvm_hosts.append(machine)
        elif machine._related[path_to_vmware_configuration_has]:
            vmware_hosts.append(machine)
        elif machine._related[path_to_ldom_configuration]:
            ovm_sparc_host.append(machine)
        # Store solaris_host for now separately. Not used later on, as these are double flagged with solaris zones
        elif machine._related[path_to_zone_configuration]:
            solaris_host.append(machine)
        else:
            physical_machines.append(machine)

    # handling cloud machines
    all_cloud_machines = filter_machines(all_abstract_machines, HardwareClass.CLOUD.value)
    amazon_cloud_machines = []
    microsoft_cloud_machines = []
    oracle_cloud_machines = []
    other_cloud_machines = []

    for machine in all_cloud_machines:
        cloud_config = first(machine._related[path_to_cloud_configuration])
        if cloud_config.provider == 'amazon':
            amazon_cloud_machines.append(machine)
        elif cloud_config.provider == 'microsoft':
            microsoft_cloud_machines.append(machine)
        elif cloud_config.provider == 'oracle':
            oracle_cloud_machines.append(machine)
        else:
            other_cloud_machines.append(machine)

    # handling OVM x86 machines
    all_ovm_x86_machines = filter_machines(all_abstract_machines, HardwareClass.OVM_X86.value)

    # handling Oracle Linux KVM machines
    all_kvm_machines = filter_machines(all_abstract_machines, HardwareClass.ORACLE_LINUX_KVM.value)

    # handling Solaris Zones and LDOMs.
    all_solaris_zone_machines = filter_machines(all_abstract_machines, HardwareClass.SOLARIS.value)
    all_ovm_sparc_machines = filter_machines(all_abstract_machines, HardwareClass.OVM_SPARC.value)

    primary_domain_solaris_zone = []
    primary_domain_no_solaris_zone = []
    for machine in ovm_sparc_host:
        if machine._related[path_to_zone_configuration]:
            primary_domain_solaris_zone.append(machine)
        else:
            primary_domain_no_solaris_zone.append(machine)

    non_primary_machines = [machine for machine in all_ovm_sparc_machines if machine not in ovm_sparc_host]
    non_primary_domain_solaris_zone = []
    non_primary_domain_no_solaris_zone = []

    for machine in non_primary_machines:
        if machine._related[path_to_zone_configuration]:
            non_primary_domain_solaris_zone.append(machine)
        else:
            non_primary_domain_no_solaris_zone.append(machine)

    solaris_machines = [machine for machine in all_solaris_zone_machines if machine not in all_ovm_sparc_machines]
    solaris_machines_global = []
    solaris_machines_non_global = []

    for machine in solaris_machines:
        if machine._related[path_to_physical_machine]:
            solaris_machines_global.append(machine)
        else:
            solaris_machines_non_global.append(machine)

    non_global_solaris_known_global = []
    non_global_solaris_unknown_global = []

    for machine in solaris_machines_non_global:
        if machine._related[path_through_zone_configuration_manages_to_host]:
            non_global_solaris_known_global.append(machine)
        else:
            non_global_solaris_unknown_global.append(machine)

    # handling lpar machines
    all_ibm_machines = filter_machines(all_abstract_machines, HardwareClass.IBM_LPAR.value)

    # handling vmware machines
    all_vmware_machines = filter_machines(all_abstract_machines, HardwareClass.VMWARE.value)

    vmware_hosts_no_conflicts = []
    vmware_hosts_conflicts = []

    for machine in vmware_hosts:
        virtual_config = first(machine._related[path_to_virtual_configuration_through_has_software])
        if virtual_config and virtual_config._conflicts:
            vmware_hosts_conflicts.append(machine)
        else:
            vmware_hosts_no_conflicts.append(machine)

    vmware_virtuals_known_host_no_conflict = []
    vmware_virtuals_conflict = []

    for machine in all_vmware_machines:
        virtual_config = first(machine._related[path_to_virtual_configuration_through_has_software])
        if virtual_config and virtual_config._conflicts:
            vmware_virtuals_conflict.append(machine)
        else:
            vmware_virtuals_known_host_no_conflict.append(machine)

    # handling generic virtualization machines
    all_soft_partitioned_vms = filter_machines(all_abstract_machines, HardwareClass.SOFT_PARTITIONED_VM.value)
    all_hard_partitioned_vms = filter_machines(all_abstract_machines, HardwareClass.HARD_PARTITIONED_VM.value)

    # handling floating machines
    all_floating_machines = filter_machines(all_abstract_machines, HardwareClass.FLOATING_MACHINE.value)

    ovm_x86_floating = []
    oracle_linux_kvm_floating = []
    ovm_sparc_floating = []
    solaris_zone_floating = []
    ibm_lpar_floating = []
    vmware_virtuals_floating = []
    hvm_virtuals_floating = []
    hyper_v_virtuals_floating = []
    ivm_virtuals_floating = []
    npar_virtuals_floating = []
    vpar_virtuals_floating = []
    wpar_virtuals_floating = []
    remaining_floating = []

    for machine in all_floating_machines:
        if machine._related[path_to_ovm_configuration]:
            ovm_x86_floating.append(machine)
        elif machine._related[path_to_kvm_configuration]:
            oracle_linux_kvm_floating.append(machine)
        elif machine._related[path_to_ldom_configuration]:
            ovm_sparc_floating.append(machine)
        elif machine._related[path_to_zone_configuration]:
            solaris_zone_floating.append(machine)
        elif machine._related[path_to_lpar_configuration]:
            ibm_lpar_floating.append(machine)
        elif machine._related[path_to_vmware_configuration]:
            vmware_virtuals_floating.append(machine)
        elif machine._related[path_to_hvm_configuration]:
            hvm_virtuals_floating.append(machine)
        elif machine._related[path_to_hyper_v_configuration]:
            hyper_v_virtuals_floating.append(machine)
        elif machine._related[path_to_ivm_configuration]:
            ivm_virtuals_floating.append(machine)
        elif machine._related[path_to_npar_configuration]:
            npar_virtuals_floating.append(machine)
        elif machine._related[path_to_vpar_configuration]:
            vpar_virtuals_floating.append(machine)
        elif machine._related[path_to_wpar_configuration]:
            wpar_virtuals_floating.append(machine)
        else:
            remaining_floating.append(machine)

    # vmware floating
    vmware_unknown_host_no_conflicts = []
    vmware_unknown_host_conflicts = []

    for machine in vmware_virtuals_floating:
        virtual_config = first(machine._related[path_to_vmware_configuration])
        if virtual_config and virtual_config._conflicts:
            vmware_unknown_host_conflicts.append(machine)
        else:
            vmware_unknown_host_no_conflicts.append(machine)

    # OVM SPARC and Solaris floating
    primary_domain_unknown_hardware_solaris_zone = []
    non_primary_domain_unknown_hardware_solaris_zone = []
    primary_domain_unknown_hardware_no_solaris_zone = []
    non_primary_domain_unknown_hardware_no_solaris_zone = []

    for machine in ovm_sparc_floating:
        if (
            machine._related[path_to_zone_configuration]
            and first(machine._related[path_to_ldom_configuration]).name == 'primary'
        ):
            primary_domain_unknown_hardware_solaris_zone.append(machine)
        elif (
            machine._related[path_to_zone_configuration]
            and first(machine._related[path_to_ldom_configuration]).name != 'primary'
        ):
            non_primary_domain_unknown_hardware_solaris_zone.append(machine)
        elif (
            not machine._related[path_to_zone_configuration]
            and first(machine._related[path_to_ldom_configuration]).name == 'primary'
        ):
            primary_domain_unknown_hardware_no_solaris_zone.append(machine)
        else:
            non_primary_domain_unknown_hardware_no_solaris_zone.append(machine)

    all_floating_solaris_virtual_machines = [
        machine for machine in solaris_zone_floating if machine not in ovm_sparc_floating
    ]

    report = {
        'All abstract machines': report_per_machine_set(all_abstract_machines),
        'Physical machines': report_per_machine_set(physical_machines),
        'Cloud machines': {
            'Amazon cloud': report_per_machine_set(amazon_cloud_machines),
            'Microsoft cloud': report_per_machine_set(microsoft_cloud_machines),
            'Oracle cloud': report_per_machine_set(oracle_cloud_machines),
            'Other cloud': report_per_machine_set(other_cloud_machines),
        },
        'OVM x86': {
            'OVM x86 hosts': report_per_machine_set(ovm_x86_hosts),
            'OVM x86 virtual machines linked to host': report_per_machine_set(all_ovm_x86_machines),
            'OVM x86 virtual machines not linked to host': report_per_machine_set(ovm_x86_floating),
        },
        'Oracle Linux KVM': {
            'Oracle Linux KVM hosts': report_per_machine_set(oracle_linux_kvm_hosts),
            'Oracle Linux KVM virtual machines linked to host': report_per_machine_set(all_kvm_machines),
            'Oracle Linux KVM virtual machines not linked to host': report_per_machine_set(oracle_linux_kvm_floating),
        },
        'OVM SPARC': {
            'Primary domain with Solaris zones and known hardware': report_per_machine_set(primary_domain_solaris_zone),
            'Primary domain with Solaris zones and unknown hardware': report_per_machine_set(
                primary_domain_unknown_hardware_solaris_zone,
            ),
            'Non-Primary domain with Solaris zones and known primary': report_per_machine_set(
                non_primary_domain_solaris_zone,
            ),
            'Non-Primary domain with Solaris zones and unknown primary': report_per_machine_set(
                non_primary_domain_unknown_hardware_solaris_zone,
            ),
            'Primary domain without Solaris zones and known hardware': report_per_machine_set(
                primary_domain_no_solaris_zone,
            ),
            'Primary domain without Solaris zones and unknown hardware': report_per_machine_set(
                primary_domain_unknown_hardware_no_solaris_zone,
            ),
            'Non-Primary domain without Solaris zones and known primary': report_per_machine_set(
                non_primary_domain_no_solaris_zone,
            ),
            'Non-Primary domain without Solaris zones and unknown primary': report_per_machine_set(
                non_primary_domain_unknown_hardware_no_solaris_zone,
            ),
        },
        'Oracle Solaris Zones': {
            'Global Solaris zone without OVM SPARC and known hardware': report_per_machine_set(solaris_machines_global),
            'Non-Global Solaris zone with known Global': report_per_machine_set(non_global_solaris_known_global),
            'Non-Global Solaris zone with unknown Global': report_per_machine_set(non_global_solaris_unknown_global),
            'Solaris zone without OVM SPARC and unknown hardware': report_per_machine_set(
                all_floating_solaris_virtual_machines,
            ),
        },
        'IBM LPAR': {
            'LPAR linked to physical machine': report_per_machine_set(all_ibm_machines),
            'LPAR not linked to physical machine': report_per_machine_set(ibm_lpar_floating),
        },
        'VMware': {
            'ESXi hosts': report_per_machine_set(vmware_hosts_no_conflicts),
            'ESXi hosts with conflicting virtual configuration': report_per_machine_set(vmware_hosts_conflicts),
            'VMware virtual machines with known hosts and non-conflicting virtual configuration': report_per_machine_set(
                vmware_virtuals_known_host_no_conflict,
            ),
            'VMware virtual machines with unknown hosts and non-conflicting virtual configuration': report_per_machine_set(
                vmware_unknown_host_no_conflicts,
            ),
            'VMware virtual machines with known host and conflicting virtual configuration': report_per_machine_set(
                vmware_virtuals_conflict,
            ),
            'VMware virtual machines with unknown host and conflicting virtual configuration': report_per_machine_set(
                vmware_unknown_host_conflicts,
            ),
        },
        'Generic Virtualization': {
            'Soft Partitioned VMs': report_per_machine_set(all_soft_partitioned_vms),
            'Hard Partitioned VMs': report_per_machine_set(all_hard_partitioned_vms),
        },
        'floating': {
            'HVM Virtual': report_per_machine_set(hvm_virtuals_floating),
            'Hyper-V Virtual': report_per_machine_set(hyper_v_virtuals_floating),
            'IVM Virtual': report_per_machine_set(ivm_virtuals_floating),
            'nPar Virtual': report_per_machine_set(npar_virtuals_floating),
            'vPar Virtual': report_per_machine_set(vpar_virtuals_floating),
            'WPAR Virtual': report_per_machine_set(wpar_virtuals_floating),
            'Unidentified floating': report_per_machine_set(remaining_floating),
        },
    }

    define_cell_color(report)

    printable_machine_categories = [
        physical_machines,
        amazon_cloud_machines,
        microsoft_cloud_machines,
        oracle_cloud_machines,
        other_cloud_machines,
        ovm_x86_hosts,
        all_ovm_x86_machines,
        ovm_x86_floating,
        oracle_linux_kvm_hosts,
        all_kvm_machines,
        oracle_linux_kvm_floating,
        primary_domain_solaris_zone,
        primary_domain_unknown_hardware_solaris_zone,
        non_primary_domain_solaris_zone,
        non_primary_domain_unknown_hardware_solaris_zone,
        primary_domain_no_solaris_zone,
        primary_domain_unknown_hardware_no_solaris_zone,
        non_primary_domain_no_solaris_zone,
        non_primary_domain_unknown_hardware_no_solaris_zone,
        solaris_machines_global,
        non_global_solaris_known_global,
        non_global_solaris_unknown_global,
        all_floating_solaris_virtual_machines,
        all_ibm_machines,
        ibm_lpar_floating,
        vmware_hosts_no_conflicts,
        vmware_hosts_conflicts,
        vmware_virtuals_known_host_no_conflict,
        vmware_unknown_host_no_conflicts,
        vmware_virtuals_conflict,
        vmware_unknown_host_conflicts,
        hvm_virtuals_floating,
        hyper_v_virtuals_floating,
        ivm_virtuals_floating,
        npar_virtuals_floating,
        vpar_virtuals_floating,
        wpar_virtuals_floating,
        all_soft_partitioned_vms,
        all_hard_partitioned_vms,
        remaining_floating,
    ]
    amount_of_machines = sum(len(category) for category in printable_machine_categories)

    intersected_objects = set()
    for category, other_category in combinations(printable_machine_categories, 2):
        intersected_objects.update(set(category).intersection(other_category))

    if len(intersected_objects) > 0:
        raise ValueError(
            f'There is an overlap of objects between categories. Please investigate. Objects: {intersected_objects}',
        )

    if amount_of_machines != len(all_abstract_machines):
        raise ValueError('The number of machines for all categories does not match with the total amount of machines.')

    return report


# %%
def get_infrastructure_overview_data():
    lines = []
    statistics_per_category = return_statistics_per_category()

    for category, information in statistics_per_category.items():
        if 'Total machine count' in information:
            variant = information['variant']
            lines.append(
                [
                    ReportField('Primary category', value=category, variant=variant),
                    ReportField('Secondary category', value=None, variant=variant),
                    ReportField('Total machine count', value=information['Total machine count'], variant=variant),
                    ReportField(
                        'Unique machines with Software',
                        value=information['Unique machines with Software'],
                        variant=variant,
                    ),
                    ReportField('Unique DB machines', value=information['Unique DB machines'], variant=variant),
                    ReportField('Unique FMW machines', value=information['Unique FMW machines'], variant=variant),
                    ReportField('Unique Java machines', value=information['Unique Java machines'], variant=variant),
                    ReportField('Established PROC', value=information['Established PROC'], variant=variant),
                    ReportField('Assumed PROC', value=information['Assumed PROC'], variant=variant),
                    ReportField(
                        'Evidence Types',
                        value=', '.join(sorted(information['Evidence Types'])),
                        variant=variant,
                    ),
                ],
            )
        else:
            for subcategory, subcategory_information in information.items():
                if 'Total machine count' in subcategory_information:
                    variant = subcategory_information['variant']
                    lines.append(
                        [
                            ReportField('Primary category', value=category, variant=variant),
                            ReportField('Secondary category', value=subcategory, variant=variant),
                            ReportField(
                                'Total machine count',
                                value=subcategory_information['Total machine count'],
                                variant=variant,
                            ),
                            ReportField(
                                'Unique machines with Software',
                                value=subcategory_information['Unique machines with Software'],
                                variant=variant,
                            ),
                            ReportField(
                                'Unique DB machines',
                                value=subcategory_information['Unique DB machines'],
                                variant=variant,
                            ),
                            ReportField(
                                'Unique FMW machines',
                                value=subcategory_information['Unique FMW machines'],
                                variant=variant,
                            ),
                            ReportField(
                                'Unique Java machines',
                                value=subcategory_information['Unique Java machines'],
                                variant=variant,
                            ),
                            ReportField(
                                'Established PROC',
                                value=subcategory_information['Established PROC'],
                                variant=variant,
                            ),
                            ReportField('Assumed PROC', value=subcategory_information['Assumed PROC'], variant=variant),
                            ReportField(
                                'Evidence Types',
                                value=', '.join(sorted(subcategory_information['Evidence Types'])),
                                variant=variant,
                            ),
                        ],
                    )
                else:
                    raise ValueError('Incorrect data structure.')

    header = [
        ReportField('Primary category'),
        ReportField('Secondary category'),
        ReportField('Total machine count'),
        ReportField('Unique machines with Software'),
        ReportField('Unique DB machines'),
        ReportField('Unique FMW machines'),
        ReportField('Unique Java machines'),
        ReportField('Established PROC'),
        ReportField('Assumed PROC'),
        ReportField('Evidence Types'),
    ]

    return {
        'data': lines,
        'header': header,
    }


# %%
def generate_report():
    with reporting.ExcelReport('6_high_level_infrastructure_overview.xlsx') as report:
        report.add_styled_data_sheet(
            **get_infrastructure_overview_data(),
            name='Infrastructure Overview',
        )


# %%
def run(*args):
    generate_report()
    return {'file~6_high_level_infrastructure_overview.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
