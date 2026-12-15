# %% [markdown]
# # TDV report
#
# Generate a formatted Excel report in the output directory

# %%
from collections import defaultdict
from collections.abc import Iterable

from first import first
from zae_data_models import files, infrastructure, oracle_db, provided
from zae_data_models.base_models import RawDataRecord
from zae_data_models.infrastructure import DbInstanceStatus, SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils import reporting
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from discovery.catalog import EVIDENCE_SETS_CATALOG
from identification.utils import (
    MachineTypes,
    create_machine_type_map,
    get_java_products,
    get_machine_host,
    is_java_in_software_component_name,
)
from inventory.features import DbFeatureName
from inventory.utils import extract_machine_name_from_evidence_set, get_machine_name_field
from raw_data_loading.utils import validity_direct_mw_evidences
from shared import consolidated_paths as paths
from shared import raw_paths
from shared.report_formulas import Formula

# %%
INPUT = ['identification']
OUTPUT = ['file~5_tdv.xlsx']

# %%
path_to_software_component = paths.ConsolidatedAbstractMachine.to_software_component
path_from_proven_to_evidence_file = paths.TO_EVIDENCE_FILE_VIA_RAW_DATA
path_to_ldom_configuration = paths.ConsolidatedAbstractMachine.to_ldom_config
path_to_vmware_virtual_configuration = paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual
path_to_ovm_configuration = paths.ConsolidatedAbstractMachine.to_ovm_config
path_to_kvm_configuration = paths.ConsolidatedAbstractMachine.to_kvm_config
path_to_hvm_configuration = paths.ConsolidatedAbstractMachine.to_hvm_config
path_to_hyper_v_configuration = paths.ConsolidatedAbstractMachine.to_hyperv_config
path_to_zone_configuration = paths.ConsolidatedAbstractMachine.to_zone_config
path_to_db_instance_from_abstract_machine = paths.ConsolidatedAbstractMachine.to_db_instance
path_from_db_instance_to_abstract_machine = paths.ConsolidatedDbInstance.to_abstract_machine
path_to_connected_databases = paths.ConsolidatedDbInstance.to_database
path_to_contained_databases = paths.ConsolidatedDatabase.to_pluggable_database
path_to_lpar_configuration = paths.ConsolidatedAbstractMachine.to_lpar_config
path_from_non_global_zone_machine_to_global_zone_machine = (
    paths.ConsolidatedAbstractMachine.to_managing_host_via_zone_config
)
path_from_software_component_to_product = paths.ConsolidatedSoftwareComponent.to_product
path_from_product_to_software_component = paths.SoftwareProductCoverage.to_software_component
path_from_product_to_evidence_set = paths.SoftwareProductCoverage.to_evidence_set_via_covered
path_from_proven_to_evidence_set = paths.TO_EVIDENCE_SET_VIA_RAW_DATA
path_from_db_instance_to_db_instance_via_connected_database = paths.ConsolidatedDbInstance.to_rac_instances
path_to_oracle_db_gv_instances = paths.TO_GV_INSTANCES
path_to_oracle_db_v_instance = paths.OracleDbGvInstance.to_v_instance
path_to_db_feature = paths.ConsolidatedDatabase.to_db_feature
path_to_raw_data = paths.TO_RAW_DATA
path_from_virtual_machine_with_virtual_configuration_to_host_machine_has_relation = (
    paths.ConsolidatedAbstractMachine.to_host_machine_via_virtual_configuration_has_relation
)
path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation = (
    paths.ConsolidatedAbstractMachine.to_managing_host_via_virtual_config
)
path_from_ldom_configuration_to_primary_ldom_abstract_machine = (
    paths.ConsolidatedLdomConfiguration.to_managed_abstract_machine_via_software_component
)
path_to_tag = paths.TO_TAG


# %%
def get_related_rac_node_statuses(db_instance: infrastructure.ConsolidatedDbInstance) -> list[DbInstanceStatus] | None:
    statuses = {
        rac_instance.status
        for rac_instance in db.get_related_iter(
            db_instance,
            path_from_db_instance_to_db_instance_via_connected_database,
            _id__ne=db_instance._id,
            status__ne=None,
            **{path_to_oracle_db_gv_instances: True},
        )
    }

    if not statuses:
        return None

    return sorted(statuses)


# %%
def get_related_active_dataguard_statuses(
    connected_database: infrastructure.ConsolidatedDatabase,
    db_instance: infrastructure.ConsolidatedDbInstance,
) -> set[DbInstanceStatus] | None:
    if not db.get_related(
        connected_database,
        path_to_db_feature,
        name=DbFeatureName.ACTIVE_DATA_GUARD.value,
    ):
        return None

    statuses = {
        related_instance.status
        for related_instance in db.get_related_iter(
            db_instance,
            path_from_db_instance_to_db_instance_via_connected_database,
            _id__ne=db_instance._id,
            status__ne=None,
        )
    }

    if not statuses:
        return None

    return statuses


# %%
def fetch_db_data_sources(sources: Iterable[RawDataRecord]) -> list[files.EvidenceSet]:
    db_sources_to_exclude = (
        oracle_db.MgmtLicenseDefinitions | oracle_db.MgmtLicensedTargets | oracle_db.MgmtTarget | oracle_db.MgmtTargets
    )
    evidence_set_ids = {source._evidence_set_id for source in sources if not isinstance(source, db_sources_to_exclude)}
    evidence_sets = db.filter(files.EvidenceSet, _id__in=evidence_set_ids, type__in=['oracle_lms', 'review_lite'])

    return evidence_sets


# %%
def check_correct_data_collection_single_tenant(
    machine: infrastructure.ConsolidatedAbstractMachine,
    db_instance: infrastructure.ConsolidatedDbInstance,
    db_instance_evidence_sets: list[files.EvidenceSet],
) -> str | None:
    # Assume correct analysis data collection in case the evidence set type is 'oracle_lms'
    if any(evidence_set.type == 'oracle_lms' for evidence_set in db_instance_evidence_sets):
        return None

    evidence_set_names = [
        evidence_set.name.lower() for evidence_set in db_instance_evidence_sets if evidence_set.type == 'review_lite'
    ]

    reconstructed_evidence_set_names = {
        f'{machine.hostname}_{db_instance.name}'.lower(),
        f'{machine.name}_{db_instance.name}'.lower(),
    }

    if reconstructed_evidence_set_names.intersection(evidence_set_names):
        return None

    # For RAC nodes, do validate data collection on related OPEN instances
    rac_instances = db.get_related_iter(
        db_instance,
        path_from_db_instance_to_db_instance_via_connected_database,
        _id__ne=db_instance._id,
        status=DbInstanceStatus.OPEN,
        **{path_to_oracle_db_gv_instances: True},
    )
    for rac_instance in rac_instances:
        rac_machine = db.get_one_related(
            rac_instance,
            path_from_db_instance_to_abstract_machine,
        )
        reconstructed_evidence_set_names = {
            f'{rac_machine.hostname}_{rac_instance.name}'.lower(),
            f'{rac_machine.name}_{rac_instance.name}'.lower(),
        }

        if reconstructed_evidence_set_names.intersection(evidence_set_names):
            return None

    return (
        'There was no direct DB script output provided for this database, which prevents evaluating the used options '
        'and packs. Please run the Review Lite script on this database.'
    )


# %%
def check_correct_data_collection_multi_tenant(
    machine: infrastructure.ConsolidatedAbstractMachine,
    db_instance: infrastructure.ConsolidatedDbInstance,
    contained_database: infrastructure.ConsolidatedDatabase,
    contained_database_evidence_sets: list[files.EvidenceSet],
) -> str | None:
    # We assume in our analysis correct data collection in case the evidence set type is 'oracle_lms'
    if any(evidence_set.type == 'oracle_lms' for evidence_set in contained_database_evidence_sets):
        return None

    reconstructed_evidence_set_names = {
        f'{machine.hostname}_{db_instance.name}~{contained_database.name.replace("$", "_")}'.lower(),
        f'{machine.hostname}_{db_instance.name}{contained_database.name.replace("$", "_")}'.lower(),
        f'{machine.name}_{db_instance.name}~{contained_database.name.replace("$", "_")}'.lower(),
        f'{machine.name}_{db_instance.name}{contained_database.name.replace("$", "_")}'.lower(),
    }
    evidence_set_names = [
        evidence_set.name.lower()
        for evidence_set in contained_database_evidence_sets
        if evidence_set.type == 'review_lite'
    ]
    if reconstructed_evidence_set_names.intersection(evidence_set_names):
        return None

    return (
        'There was no direct DB script output provided for this database, which prevents evaluating the used options '
        'and packs. Please run the Review Lite script on this database.'
    )


# %%
def get_general_completeness_errors(machine: infrastructure.ConsolidatedAbstractMachine) -> list[str]:
    completeness_errors = []

    machine_type = create_machine_type_map()

    operating_system = first(
        db.get_related_iter(
            machine,
            path_to_software_component,
            type=SoftwareComponentType.OPERATING_SYSTEM,
        ),
    )
    evidence_set_types = {
        evidence_file.identified_evidence_set_type
        for evidence_file in machine._related[path_from_proven_to_evidence_file]
    }

    # Check missing CPU Queries for LPAR machine
    if (
        operating_system
        and operating_system.name == 'aix'
        and 'cpu_queries' not in evidence_set_types
        and machine._related[path_to_lpar_configuration]
    ):
        completeness_errors.append(
            'LPAR machine not proven by CPU Queries script output. CPU Queries output is required to establish '
            'partitioning information. Please run the CPU Queries script on this machine.',
        )

    # Check missing CPU Queries for Solar Zone machine
    if (
        operating_system
        and operating_system.name == 'sunos'
        and operating_system.version in ('5.9', '5.10', '5.11')
        and machine._related[path_to_zone_configuration]
    ):
        global_zone_machine = first(
            db.get_related_iter(
                machine,
                path_from_non_global_zone_machine_to_global_zone_machine,
                select_related=[
                    path_from_proven_to_evidence_file,
                ],
            ),
        )
        if not global_zone_machine:
            completeness_errors.append(
                'Non-Global Solaris Zone with no related Global Zone found. Please run the CPU Queries on the '
                'Global Solaris zone.',
            )
            if 'cpu_queries' not in evidence_set_types:
                completeness_errors.append(
                    'Non-Global Solaris Zone not proven by CPU Queries output. Please run the CPU Queries '
                    'on this machine.',
                )
        else:
            global_zone_evidence_set_types = {
                evidence_file.identified_evidence_set_type
                for evidence_file in global_zone_machine._related[path_from_proven_to_evidence_file]
            }
            if 'cpu_queries' not in global_zone_evidence_set_types and machine != global_zone_machine:
                completeness_errors.append(
                    'Non-Global Solaris Zone for which no CPU Queries is run on the Global Solaris zone. Please '
                    'run the CPU Queries on the Global Solaris zone.',
                )

    # Check missing Power CLI and/or RV Tools for VMware Virtual machine
    if machine._related[path_to_vmware_virtual_configuration]:
        vmware_virtual_evidence_set_types = {
            evidence_file.identified_evidence_set_type
            for evidence_file in machine._related[path_from_proven_to_evidence_file]
        }
        if 'power_cli' not in vmware_virtual_evidence_set_types and 'rv_tools' not in vmware_virtual_evidence_set_types:
            completeness_errors.append(
                'VMware virtual machine for which no RVTools and/or PowerCLI script output was provided. '
                'Without these files we lack insights in the VMware environments. '
                'Please provide us with RVTools or PowerCLI script output of all vCenters.',
            )

    if (
        machine._related[path_to_hyper_v_configuration]
        and not machine._related[path_from_virtual_machine_with_virtual_configuration_to_host_machine_has_relation]
    ):
        completeness_errors.append(
            'Host machine unknown for this Hyper-V Virtual machine. Please provide us with a mapping between this '
            'virtual and its host machine as well as CPU Queries script output from the host. In case the host is '
            'part of a cluster of hosts, please perform the same task for all hosts part of the cluster.',
        )

    if machine._related[path_to_ovm_configuration]:
        ovm_host_machine = first(
            machine._related[path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation],
        )
        if not ovm_host_machine:
            completeness_errors.append(
                'Host machine unknown for this OVM x86 Virtual machine. Please provide us with CPU Queries script '
                'output from the host machine. In case the host is part of a cluster, please run the CPU Queries '
                'script on all hosts part of the cluster.',
            )
        else:
            ovm_host_evidence_sets = db.get_related(
                ovm_host_machine,
                path_from_proven_to_evidence_set,
                type='cpu_queries',
            )
            if not ovm_host_evidence_sets:
                completeness_errors.append(
                    'CPU Queries script output was not provided for the host machine of this OVM x86 Virtual machine. '
                    'Without CPU Queries we are unable to establish hard partitioning configuration. Please run the '
                    'CPU Queries script on the host machine. In case the host is part of a cluster, please provide '
                    'CPU Queries script output for all hosts part of the cluster.',
                )

    if machine._related[path_to_kvm_configuration]:
        kvm_host_machine = first(
            machine._related[path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation],
        )
        if not kvm_host_machine:
            completeness_errors.append(
                'Host machine unknown for this Oracle Linux KVM Virtual machine. Please provide us with CPU Queries '
                'script output from the host machine. In case the host is part of a cluster, please run the CPU '
                'Queries script on all hosts part of the cluster.',
            )
        else:
            kvm_host_evidence_sets = db.get_related(
                kvm_host_machine,
                path_from_proven_to_evidence_set,
                type='cpu_queries',
            )
            if not kvm_host_evidence_sets:
                completeness_errors.append(
                    'CPU Queries script output was not provided for the host machine of this Oracle Linux KVM Virtual '
                    'machine. Without CPU Queries we are unable to establish hard partitioning configuration. Please '
                    'run the CPU Queries script on the host machine. In case the host is part of a cluster, please '
                    'provide CPU Queries script output for all hosts part of the cluster.',
                )

    if machine._related[path_to_ldom_configuration]:
        ldom_configuration = first(
            ldom_configuration
            for ldom_configuration in machine._related[path_to_ldom_configuration]
            if ldom_configuration.name != 'primary'
        )

        if ldom_configuration:
            primary_domain_machine = first(
                db.get_related(
                    ldom_configuration,
                    path_from_ldom_configuration_to_primary_ldom_abstract_machine,
                ),
            )
            if not primary_domain_machine:
                completeness_errors.append(
                    'No Primary LDOM could be found for this non-primary LDOM. '
                    'CPU Queries ran on the Primary LDOM is required to evaluate the hard partitioning configuration. '
                    'Please run the CPU Queries on the Primary LDOM for this machine.',
                )
            else:
                primary_ldom_evidence_sets = db.get_related(
                    primary_domain_machine,
                    path_from_proven_to_evidence_set,
                    type='cpu_queries',
                )
                if not primary_ldom_evidence_sets:
                    completeness_errors.append(
                        'CPU Queries script output was not provided for the Primary LDOM machine of this machine. '
                        'Without CPU Queries we are unable to establish hard partitioning configuration. Please '
                        'run the CPU Queries script on the host machine (Primary LDOM).',
                    )

        if machine_type[machine] == MachineTypes.VIRTUAL:
            if machine._related[path_to_hvm_configuration]:
                if not machine._related[
                    path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation
                ]:
                    completeness_errors.append(
                        'This is a HVM domU virtual machine. If this is an Amazon EC2 instance please declare the instance '
                        'type and assigned vCPU count and whether or not multithreading is enabled, if this is an OVM X86 '
                        'virtual machine please run the CPU Queries script on the physical host; in case this machine is '
                        'clustered please run the CPU Queries script on all hosts part of that cluster.',
                    )
            else:
                if not machine._related[
                    path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation
                ]:
                    completeness_errors.append(
                        'Unknown host for this virtual machine. If this machine is a VMware virtual machine, please run '
                        'the PowerCLI or RVTools script on all vCenter servers. If a physical machine, please run the CPU queries '
                        'script on this machine. If another virtualisation technology is used, please run the CPU queries '
                        'script on this machine and its physical host and provide a mapping from the VM to the physical.',
                    )

    if machine_type[machine] == MachineTypes.UNKNOWN:
        completeness_errors.append(
            'No known hardware details for this machine. If this machine is a VMware virtual machine, please '
            'run the PowerCLI or RVTools script on all vCenter servers. If a physical machine, please run the CPU queries '
            'script on this machine. If another virtualisation technology is used, please run the CPU queries '
            'script on this machine and its physical host and provide a mapping from the VM to the physical.',
        )

    return completeness_errors


# %%
def get_db_completeness_errors(
    machine: infrastructure.ConsolidatedAbstractMachine,
) -> tuple[
    dict[infrastructure.ConsolidatedDbInstance, list[str]],
    dict[tuple[infrastructure.ConsolidatedDbInstance, infrastructure.ConsolidatedDatabase], str],
]:
    db_instance_errors = defaultdict(list)
    contained_database_errors = {}

    db_instances = machine._related[path_to_db_instance_from_abstract_machine]
    for db_instance in db_instances:
        db_instance_evidence_sets = fetch_db_data_sources(
            db.get_related_iter(
                db_instance,
                path_to_raw_data,
            ),
        )

        if db_instance.status == DbInstanceStatus.STARTED:
            db_instance_errors[db_instance].append(
                'Instance status "STARTED" which prohibits collecting insights in option/pack usage. '
                'Please set this instance to "OPEN" and collect Review Lite script output for the database.',
            )

        connected_database = first(
            db.get_related_iter(
                db_instance,
                path_to_connected_databases,
            ),
        )
        if connected_database:
            if db_instance.status == DbInstanceStatus.MOUNTED:
                active_dataguard_dr_statuses = get_related_active_dataguard_statuses(
                    connected_database,
                    db_instance,
                )
                rac_statuses = get_related_rac_node_statuses(db_instance)

                if rac_statuses and DbInstanceStatus.OPEN not in rac_statuses:
                    db_instance_errors[db_instance].append(
                        'None of the RAC Nodes for the RAC cluster this instance is part of has status "OPEN". '
                        'This prohibits collecting insight in option/pack usage. If possible, please set any '
                        'node of the RAC cluster to status "OPEN" and collect Review Lite script output for '
                        'that node. If not possible, please declare the used options and packs.',
                    )
                elif (
                    active_dataguard_dr_statuses
                    and not rac_statuses
                    and DbInstanceStatus.OPEN not in active_dataguard_dr_statuses
                ):
                    db_instance_errors[db_instance].append(
                        'None of the Active Dataguard instances have status "OPEN" which prohibits collecting '
                        'insights in option/pack usage. If possible, please set this instance to status "OPEN" '
                        'and collect Review Lite script output for the database. If not possible, please '
                        'declare the used options and packs.',
                    )
                elif not active_dataguard_dr_statuses and not rac_statuses:
                    db_instance_errors[db_instance].append(
                        'Instance status "MOUNTED" which prohibits collecting insights in option/pack usage. '
                        'If possible, please set this instance to "OPEN" and collect Review Lite script output '
                        'for the database. If not possible, please declare the used options and packs.',
                    )

            contained_databases = db.get_related_iter(
                connected_database,
                path_to_contained_databases,
                name__ne='pdb$seed',
            )
            if contained_databases:
                for contained_database in contained_databases:
                    contained_database_evidence_sets = fetch_db_data_sources(
                        db.get_related_iter(
                            contained_database,
                            path_to_raw_data,
                        ),
                    )
                    db_script_collected_errors = check_correct_data_collection_multi_tenant(
                        machine,
                        db_instance,
                        contained_database,
                        contained_database_evidence_sets,
                    )
                    if db_script_collected_errors:
                        contained_database_errors[(db_instance, contained_database)] = db_script_collected_errors
            else:
                db_script_collected_errors = check_correct_data_collection_single_tenant(
                    machine,
                    db_instance,
                    db_instance_evidence_sets,
                )
                if db_script_collected_errors:
                    db_instance_errors[db_instance].append(db_script_collected_errors)
        else:
            if db_instance.status == DbInstanceStatus.MOUNTED:
                db_instance_errors[db_instance].append(
                    'Instance status "MOUNTED" which prohibits collecting insights in option/pack usage. '
                    'If possible, please set this instance to "OPEN" and collect Review Lite script output '
                    'for the database. If not possible, please declare the used options and packs.',
                )

            db_script_collected_errors = check_correct_data_collection_single_tenant(
                machine,
                db_instance,
                db_instance_evidence_sets,
            )
            if db_script_collected_errors:
                db_instance_errors[db_instance].append(db_script_collected_errors)

    return db_instance_errors, contained_database_errors


# %%
def get_completeness_validations_data() -> dict:
    lines = []
    machine_type = create_machine_type_map()

    abstract_machines = db.filter_iter(
        infrastructure.ConsolidatedAbstractMachine,
        select_related=[
            path_to_software_component,
            path_from_proven_to_evidence_file,
            path_to_vmware_virtual_configuration,
            path_to_ldom_configuration,
            path_to_ovm_configuration,
            path_to_kvm_configuration,
            path_to_hvm_configuration,
            path_to_hyper_v_configuration,
            path_to_zone_configuration,
            path_to_lpar_configuration,
            path_to_db_instance_from_abstract_machine,
            path_from_proven_to_evidence_set,
            path_from_virtual_machine_with_virtual_configuration_to_host_machine_has_relation,
            path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation,
        ],
    )

    for machine in abstract_machines:
        machine_host = get_machine_host(machine, machine_type)

        bu_tags = db.get_related(
            machine,
            path_to_tag,
            key='business_unit',
        )

        java_products = get_java_products(machine, get_related_software=True)
        java_sources = (
            evidence_set.name
            for product in java_products
            for evidence_set in db.get_related(
                product,
                path_from_product_to_evidence_set,
            )
        )

        oracle_software_components = db.get_related(
            machine,
            path_to_software_component,
            publisher='oracle',
            name__ne='open java development kit',
        )

        oracle_products = [
            product
            for component in oracle_software_components
            for product in db.get_related(
                component,
                path_from_software_component_to_product,
                select_related=[
                    path_from_product_to_software_component,
                    path_from_product_to_evidence_set,
                ],
            )
        ]

        counts = {
            'Database': 0,
            'Middleware': 0,
            'Java': len(java_products),
        }

        database_sources = set()
        middleware_sources = set()
        hardware_sources = (evidence_set.name for evidence_set in machine._related[path_from_proven_to_evidence_set])

        for product in oracle_products:
            if (
                all(
                    component.type == SoftwareComponentType.MIDDLEWARE
                    for component in product._related[path_from_product_to_software_component]
                )
                and product not in java_products
            ):
                counts['Middleware'] += 1
                middleware_sources.update(
                    evidence_set.name for evidence_set in product._related[path_from_product_to_evidence_set]
                )
            elif all(
                component.type == SoftwareComponentType.DATABASE and component.edition != 'express'
                for component in product._related[path_from_product_to_software_component]
            ):
                counts['Database'] += 1
                database_sources.update(
                    evidence_set.name for evidence_set in product._related[path_from_product_to_evidence_set]
                )

        sub_lines = []

        if counts['Database'] or counts['Middleware'] or counts['Java']:
            db_instance_errors, contained_database_errors = get_db_completeness_errors(machine)

            for db_instance, errors in db_instance_errors.items():
                sub_lines.append(
                    {
                        'data': [
                            ReportGroup(
                                'Databases',
                                ReportField(
                                    'Machine - Instance',
                                    value=(
                                        f'{getattr(machine, get_machine_name_field(machine))}'
                                        f' - {db_instance.name.upper() if db_instance.name else ""}'
                                    ),
                                ),
                                ReportField('Instance', value=f'{db_instance.name.upper()}'),
                            ),
                            ReportField('Action', value=' '.join(errors)),
                        ],
                    },
                )

            for (db_instance, contained_database), errors in contained_database_errors.items():
                sub_lines.append(
                    {
                        'data': [
                            ReportGroup(
                                'Databases',
                                ReportField(
                                    'Machine - Instance',
                                    value=(
                                        f'{getattr(machine, get_machine_name_field(machine))}'
                                        f' - {db_instance.name.upper()}'
                                        f' - {contained_database.name.upper().replace("$", "_")}'
                                    ),
                                ),
                                ReportField('Instance', value=f'{db_instance.name.upper()}'),
                                ReportField(
                                    'Contained database',
                                    value=f'{contained_database.name.upper().replace("$", "_")}',
                                ),
                            ),
                            ReportField('Action', value=errors),
                        ],
                    },
                )

            completeness_errors = get_general_completeness_errors(machine)
            if completeness_errors:
                sub_lines.append(
                    {
                        'data': [
                            ReportField('Action', value=' '.join(completeness_errors)),
                        ],
                    },
                )

            if sub_lines:
                lines.append(
                    {
                        'data': [
                            ReportField('Machine Name', machine, get_machine_name_field(machine)),
                            ReportField('Domain Name', machine, 'domain_name'),
                            ReportField(
                                'BU / Location',
                                value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                            ),
                            ReportGroup(
                                'Machine Information',
                                ReportField('Machine Type', value=machine_type[machine]),
                                ReportField('Host', machine_host, get_machine_name_field(machine_host)),
                            ),
                            ReportGroup(
                                'Sources',
                                ReportField('Hardware', value=list(hardware_sources)),
                                ReportField('Database', value=list(database_sources)),
                                ReportField('Middleware', value=list(middleware_sources)),
                                ReportField('Java', value=list(java_sources)),
                            ),
                            ReportGroup(
                                'Software Found on Machine (counts)',
                                ReportField(
                                    'Combined',
                                    value=sum([counts['Database'], counts['Middleware'], counts['Java']]),
                                ),
                                ReportField('Database', value=counts['Database']),
                                ReportField('Middleware', value=counts['Middleware']),
                                ReportField('Java', value=counts['Java']),
                            ),
                        ],
                        'children': sub_lines,
                    },
                )

    header = [
        ReportField('Machine Name'),
        ReportField('Domain Name'),
        ReportField('BU / Location'),
        ReportGroup(
            'Machine Information',
            ReportField('Machine Type'),
            ReportField('Host'),
        ),
        ReportGroup(
            'Sources',
            ReportField('Hardware'),
            ReportField('Database'),
            ReportField('Middleware'),
            ReportField('Java'),
        ),
        ReportGroup(
            'Databases',
            ReportField('Machine - Instance'),
            ReportField('Instance'),
            ReportField('Contained database'),
        ),
        ReportGroup(
            'Software Found on Machine (counts)',
            ReportField('Combined'),
            ReportField('Database'),
            ReportField('Middleware'),
            ReportField('Java'),
        ),
        ReportField('Action'),
    ]

    column_groups = [
        (('Sources', 'Hardware'), ('Sources', 'Java')),
        (('Databases', 'Instance'), ('Databases', 'Contained database')),
        (('Software Found on Machine (counts)', 'Database'), ('Software Found on Machine (counts)', 'Java')),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_manual_database_data(machine, db_instance, database=None) -> list[ReportField | ReportGroup]:
    conflict = False
    try:
        if database:
            database_completeness = db.get(
                provided.DatabaseCompleteness,
                machine_name=machine.name or machine.ip_address,
                **{paths.DatabaseCompleteness.to_abstract_machine_id: machine._id},
                **{paths.DatabaseCompleteness.to_db_instance_id: db_instance._id},
                **{paths.DatabaseCompleteness.to_database_id: database._id},
            )
        else:
            database_completeness = db.get(
                provided.DatabaseCompleteness,
                machine_name=machine.name or machine.ip_address,
                **{paths.DatabaseCompleteness.to_abstract_machine_id: machine._id},
                **{paths.DatabaseCompleteness.to_db_instance_id: db_instance._id},
            )
    except ObjectDoesNotExist:
        return []
    except MultipleObjectsReturned:
        database_completeness = None
        conflict = True

    return [
        ReportGroup(
            'Provided',
            ReportField('Reported', database_completeness, 'reported', conflicted=conflict),
            ReportField('Edition', database_completeness, 'edition', conflicted=conflict),
            ReportField('Version', database_completeness, 'version', conflicted=conflict),
            ReportField('Options', database_completeness, 'options', conflicted=conflict),
            ReportField('Packs', database_completeness, 'packs', conflicted=conflict),
            ReportField('OEM', database_completeness, 'oem', conflicted=conflict),
            ReportField('Application', database_completeness, 'application', conflicted=conflict),
            ReportField('License Metric Applied', database_completeness, 'license_metric_applied', conflicted=conflict),
            ReportField('Users', database_completeness, 'users', conflicted=conflict),
            ReportField('Devices', database_completeness, 'devices', conflicted=conflict),
            ReportField('Env.', database_completeness, 'env', conflicted=conflict),
            ReportField('Source', database_completeness, 'source', conflicted=conflict),
        ),
        ReportGroup(
            'Disaster Recovery (DR)',
            ReportField('Machine', database_completeness, 'disaster_recovery_machine', conflicted=conflict),
            ReportField('Instance', database_completeness, 'disaster_recovery_instance', conflicted=conflict),
            ReportField('Container', database_completeness, 'disaster_recovery_container', conflicted=conflict),
            ReportField('Solution', database_completeness, 'disaster_recovery_solution', conflicted=conflict),
            ReportField('Source', database_completeness, 'disaster_recovery_source', conflicted=conflict),
        ),
        ReportGroup(
            'Validation',
            ReportField('Missing', database_completeness, 'validation_missing', conflicted=conflict),
            ReportField('Comments', database_completeness, 'validation_comments', conflicted=conflict),
        ),
    ]


# %%
def get_manual_machine_data(machine=None, machine_completeness=None) -> list[ReportField | ReportGroup]:
    if machine and machine_completeness:
        raise AttributeError('Only provide a machine or a machine_completeness object')

    if machine:
        try:
            machine_completeness = db.get(
                provided.MachineCompleteness,
                machine_name=machine.name or machine.ip_address,
                **{paths.DatabaseCompleteness.to_abstract_machine_id: machine._id},
            )
        except ObjectDoesNotExist:
            return []

    return [
        ReportGroup(
            'Provided Hardware Infrastructure',
            ReportField('Reported', machine_completeness, 'reported'),
            ReportField('Type', machine_completeness, 'type'),
            ReportField('VM / Partition Technology', machine_completeness, 'vm_partition_technology'),
            ReportField(
                'Type of virtualization - Oracle Licensing perspective',
                machine_completeness,
                'type_of_virtualization',
            ),
            ReportField('Host', machine_completeness, 'host'),
            ReportField('vCenter', machine_completeness, 'vcenter'),
            ReportField('vCenter Version', machine_completeness, 'vcenter_version'),
            ReportField('Hosted in / Datacenter', machine_completeness, 'hosted_in_datacenter'),
            ReportField('Cluster', machine_completeness, 'cluster'),
            ReportField('OS', machine_completeness, 'os'),
            ReportField('Manufacturer', machine_completeness, 'manufacturer'),
            ReportField('Server Model', machine_completeness, 'server_model'),
            ReportField('No. of Sockets (capacity)', machine_completeness, 'no_of_sockets'),
            ReportField('No. of CPU (occupied sockets)', machine_completeness, 'no_of_cpu'),
            ReportField('Cores per CPU', machine_completeness, 'cores_per_cpu'),
            ReportField('Threads per core', machine_completeness, 'threads_per_cpu'),
            ReportField('CPU Type', machine_completeness, 'cpu_type'),
            ReportField('CPU Speed (GHz)', machine_completeness, 'cpu_speed'),
            ReportGroup(
                'Cloud',
                ReportField('Cloud Provider', machine_completeness, 'cloud_cloud_provider'),
                ReportField('Instance Type / Model', machine_completeness, 'cloud_instance_type_model'),
                ReportField("vCPU's", machine_completeness, 'cloud_vcpus'),
                ReportField('OCPU Per Hour (Oracle)', machine_completeness, 'cloud_ocpu_per_hour'),
                ReportField('Hyper-Threading', machine_completeness, 'cloud_hyper_threading'),
            ),
            ReportGroup(
                'IBM LPAR',
                ReportField("Online Virtual CPU's", machine_completeness, 'ibm_lpar_online_virtual_cpus'),
                ReportField('Active CPUs in Pool', machine_completeness, 'ibm_lpar_active_cpus_in_pool'),
                ReportField('Entitled Capacity', machine_completeness, 'ibm_lpar_entitled_capacity'),
                ReportField('Pool ID', machine_completeness, 'ibm_lpar_pool_id'),
                ReportField('LPAR Type', machine_completeness, 'ibm_lpar_lpar_type'),
                ReportField('LPAR Mode', machine_completeness, 'ibm_lpar_lpar_mode'),
            ),
            ReportGroup(
                'Oracle / Sun Solaris',
                ReportField('Pset.size Value', machine_completeness, 'oracle_pset_size_value'),
                ReportField('Capped-cpus (ncpu)', machine_completeness, 'oracle_capped_cpus'),
                ReportField('Pset Name', machine_completeness, 'oracle_pset_name'),
            ),
            ReportGroup(
                'LDOM',
                ReportField('LDOM Manager Version', machine_completeness, 'ldom_ldom_manager_version'),
                ReportField('LDOM Max Cores', machine_completeness, 'ldom_ldom_max_cores'),
            ),
            ReportGroup(
                'OVM',
                ReportField('vCPUs', machine_completeness, 'ovm_vcpus'),
                ReportField('CPU Affinity', machine_completeness, 'ovm_cpus_affinity'),
            ),
            ReportGroup(
                'HP-UX',
                ReportField('vPar - Total number of virtual processors', machine_completeness, 'hpux_vpar'),
                ReportField('nPar - Active CPUs / CPU OK', machine_completeness, 'hpux_npar'),
            ),
            ReportField('Env.', machine_completeness, 'env'),
            ReportField('Source', machine_completeness, 'source'),
        ),
        ReportGroup(
            'Validation',
            ReportField('Missing', machine_completeness, 'validation_missing'),
            ReportField('Comments', machine_completeness, 'validation_comments'),
        ),
    ]


# %%
def get_manual_fmw_data(machine) -> dict:
    conflict = False
    try:
        fmw_completeness = db.get(
            provided.FmwCompleteness,
            machine_name=machine.name or machine.ip_address,
            **{paths.DatabaseCompleteness.to_abstract_machine_id: machine._id},
        )
    except ObjectDoesNotExist:
        fmw_completeness = None
    except MultipleObjectsReturned:
        fmw_completeness = None
        conflict = True

    provided_data = [
        ReportGroup(
            'Provided Software Infrastructure',
            ReportField('Reported', fmw_completeness, 'reported', conflicted=conflict),
            ReportField('Product', fmw_completeness, 'product', conflicted=conflict),
            ReportField('Version', fmw_completeness, 'version', conflicted=conflict),
            ReportField('Application', fmw_completeness, 'application', conflicted=conflict),
            ReportField('License Metric Applied', fmw_completeness, 'license_metric_applied', conflicted=conflict),
            ReportField('Users', fmw_completeness, 'users', conflicted=conflict),
            ReportField('Devices', fmw_completeness, 'devices', conflicted=conflict),
            ReportField('Env.', fmw_completeness, 'env', conflicted=conflict),
            ReportField('Source', fmw_completeness, 'source', conflicted=conflict),
        ),
    ]
    validation_data = [
        ReportGroup(
            'Validation',
            ReportField('Missing', fmw_completeness, 'validation_missing', conflicted=conflict),
            ReportField('Comments', fmw_completeness, 'validation_comments', conflicted=conflict),
        ),
    ]

    return {'provided_data': provided_data, 'validation_data': validation_data}


# %%
def get_instance_db_completeness_detail_data(sources, oracle_db_gv_instances) -> dict:
    oem_sources = (
        oracle_db.MgmtLicenseDefinitions | oracle_db.MgmtLicensedTargets | oracle_db.MgmtTarget | oracle_db.MgmtTargets
    )

    evidence_set_ids = {
        source._evidence_set_id for source in sources if not isinstance(source, oracle_db.GvInstance | oem_sources)
    }
    evidence_sets = db.filter(
        files.EvidenceSet,
        _id__in=evidence_set_ids,
        type__ne='provided',
    )

    oracle_db_gv_instances_evidence_set_ids = {gv_instance._evidence_set_id for gv_instance in oracle_db_gv_instances}
    rac_node = any(set_id not in evidence_set_ids for set_id in oracle_db_gv_instances_evidence_set_ids)
    status = ', '.join(sorted({oracle_db_gv_instance.status for oracle_db_gv_instance in oracle_db_gv_instances}))

    if rac_node:
        provided_database_completenesses_evidence_set_ids = {
            source._evidence_set_id for source in sources if isinstance(source, provided.DatabaseCompleteness)
        }
        rac_node_evidence_sets = db.filter(
            files.EvidenceSet,
            _id__in=oracle_db_gv_instances_evidence_set_ids | provided_database_completenesses_evidence_set_ids,
        )
        source = ', '.join(
            sorted({evidence_set.name for evidence_set in rac_node_evidence_sets if evidence_set.type != 'provided'}),
        )
    else:
        oem_and_direct_evidence_set_ids = {
            source._evidence_set_id for source in sources if not isinstance(source, oracle_db.GvInstance)
        }
        oem_and_direct_evidence_sets = db.filter(
            files.EvidenceSet,
            _id__in=oem_and_direct_evidence_set_ids,
            type__ne='provided',
        )
        source = ', '.join(sorted({evidence_set.name for evidence_set in oem_and_direct_evidence_sets}))

    # TODO: improve determining main_evidence_set
    if evidence_set_ids:
        main_evidence_set = None
        path_to_evidence_files = raw_paths.EvidenceSet.to_evidence_files
        path_from_main_evidence_set_to_gv_instance = raw_paths.EvidenceSet.to_gv_instance
        for evidence_set_id in evidence_set_ids:
            try:
                main_evidence_set = db.get(
                    files.EvidenceSet,
                    type__ne='provided',
                    _id=evidence_set_id,
                    select_related=[path_to_evidence_files, path_from_main_evidence_set_to_gv_instance],
                )
                break
            except ObjectDoesNotExist:
                main_evidence_set = None
    else:
        main_evidence_set = None

    if main_evidence_set and source:
        found_evidence_files = len(main_evidence_set._related[path_to_evidence_files])
        expected_evidence_files = len(EVIDENCE_SETS_CATALOG[main_evidence_set.type]['evidence_files'])
        evidence_files_count = f'{found_evidence_files}/{expected_evidence_files}'
        rac_node = len(main_evidence_set._related[path_from_main_evidence_set_to_gv_instance]) > 1
    else:
        evidence_files_count = None

    oem_data = any(isinstance(source, oem_sources) for source in sources)

    return {
        'evidence_sets': evidence_sets,
        'rac_node': rac_node,
        'status': status,
        'source': source,
        'evidence_files_count': evidence_files_count,
        'oem_data': oem_data,
    }


# %%
def db_evidence_set_validity(detail_data) -> bool:
    return any(
        (evidence_set.type == 'review_lite' and evidence_set.valid)
        or (evidence_set.type == 'oracle_lms' and detail_data['evidence_files_count'] == '6/6')
        for evidence_set in detail_data['evidence_sets']
    )


# %%
def get_db_completeness_data() -> dict:
    lines = []

    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        software_components = db.get_related_iter(
            machine,
            paths.ConsolidatedAbstractMachine.to_software_component,
            type=SoftwareComponentType.DATABASE,
        )

        for software_component in software_components:
            path_to_db_instance = paths.ConsolidatedSoftwareComponent.to_db_instance

            db_instances = db.get_related_iter(
                software_component,
                path_to_db_instance,
                select_related=[
                    path_to_connected_databases,
                    path_to_raw_data,
                    path_to_oracle_db_gv_instances,
                ],
            )

            for db_instance in db_instances:
                connected_databases = db_instance._related[path_to_connected_databases]
                if connected_databases:
                    for connected_database in connected_databases:
                        bu_tags = db.get_related(
                            connected_database,
                            path_to_tag,
                            key='business_unit',
                        )
                        contained_databases = db.get_related_iter(
                            connected_database,
                            path_to_contained_databases,
                            select_related=[
                                path_to_raw_data,
                                path_to_oracle_db_gv_instances,
                            ],
                        )

                        if contained_databases:
                            for contained_database in contained_databases:
                                if contained_database.name == 'pdb$seed':
                                    continue

                                detail_data = get_instance_db_completeness_detail_data(
                                    [
                                        *db_instance._related[path_to_raw_data],
                                        *contained_database._related[path_to_raw_data],
                                    ],
                                    [
                                        *db_instance._related[path_to_oracle_db_gv_instances],
                                        *contained_database._related[path_to_oracle_db_gv_instances],
                                    ],
                                )
                                contained_database_detail_data = get_instance_db_completeness_detail_data(
                                    contained_database._related[path_to_raw_data],
                                    contained_database._related[path_to_oracle_db_gv_instances],
                                )

                                valid = db_evidence_set_validity(detail_data)
                                if hasattr(contained_database, 'name') and contained_database.name is not None:
                                    reconstructed_evidence_set_names = {
                                        f'{machine.hostname}_{db_instance.name}~{contained_database.name.replace("$", "_")}'.lower(),
                                        f'{machine.hostname}_{db_instance.name}{contained_database.name.replace("$", "_")}'.lower(),
                                        f'{machine.name}_{db_instance.name}~{contained_database.name.replace("$", "_")}'.lower(),
                                        f'{machine.name}_{db_instance.name}{contained_database.name.replace("$", "_")}'.lower(),
                                    }
                                else:
                                    reconstructed_evidence_set_names = set()
                                evidence_set_names = [
                                    evidence_set.name.lower()
                                    for evidence_set in contained_database_detail_data['evidence_sets']
                                ]

                                if reconstructed_evidence_set_names.intersection(evidence_set_names):
                                    received_data = [
                                        ReportField('Provided', value='TRUE'),
                                        ReportField('Status', value=detail_data['status']),
                                        ReportField(
                                            'Files',
                                            value=contained_database_detail_data['evidence_files_count'],
                                        ),
                                        ReportField('Valid', value='TRUE' if valid else 'FALSE'),
                                    ]
                                elif detail_data['rac_node']:
                                    received_data = [
                                        ReportField('Status', value=detail_data['status']),
                                    ]
                                else:
                                    received_data = []

                                if detail_data['rac_node']:
                                    rac_statuses = get_related_rac_node_statuses(db_instance)
                                else:
                                    rac_statuses = None

                                lines.append(
                                    [
                                        ReportField('Machine Name', machine, get_machine_name_field(machine)),
                                        ReportField('Domain', machine, 'domain_name'),
                                        ReportField(
                                            'BU / Location',
                                            value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                                        ),
                                        ReportField(
                                            'Instance',
                                            contained_database,
                                            'name',
                                            contained_database.name.upper().replace('$', '_')
                                            if contained_database.name is not None
                                            else '',
                                        ),
                                        ReportField('Container', db_instance, 'name', db_instance.name.upper()),
                                        ReportField(
                                            'Machine - Instance',
                                            value=(
                                                f'{getattr(machine, get_machine_name_field(machine))}'
                                                f' - {db_instance.name.upper()}'
                                                f' - {contained_database.name.upper().replace("$", "_")}'
                                            )
                                            if contained_database.name
                                            else (
                                                f'{getattr(machine, get_machine_name_field(machine))}'
                                                f' - {db_instance.name.upper()} - '
                                            ),
                                        ),
                                        ReportGroup(
                                            'Received Data',
                                            *received_data,
                                            ReportField('OEM data', value='TRUE' if detail_data['oem_data'] else None),
                                            ReportField(
                                                'OEM reliability',
                                                value=db_instance._reliability if detail_data['oem_data'] else None,
                                            ),
                                            ReportField('RAC Node', value='TRUE' if detail_data['rac_node'] else None),
                                            ReportField('Status related RAC Nodes', value=rac_statuses),
                                            ReportField('Source', value=contained_database_detail_data['source']),
                                        ),
                                        *get_manual_database_data(machine, db_instance, contained_database),
                                    ],
                                )
                        else:
                            detail_data = get_instance_db_completeness_detail_data(
                                db_instance._related[path_to_raw_data],
                                db_instance._related[path_to_oracle_db_gv_instances],
                            )
                            valid = db_evidence_set_validity(detail_data)

                            reconstructed_evidence_set_names = {
                                f'{machine.hostname}_{db_instance.name}'.lower(),
                                f'{machine.name}_{db_instance.name}'.lower(),
                            }
                            evidence_set_names = [
                                evidence_set.name.lower() for evidence_set in detail_data['evidence_sets']
                            ]

                            if reconstructed_evidence_set_names.intersection(evidence_set_names):
                                received_data = [
                                    ReportField('Provided', value='TRUE'),
                                    ReportField('Status', value=detail_data['status']),
                                    ReportField('Files', value=detail_data['evidence_files_count']),
                                    ReportField('Valid', value='TRUE' if valid else 'FALSE'),
                                ]
                            elif detail_data['rac_node']:
                                received_data = [
                                    ReportField('Status', value=detail_data['status']),
                                ]
                            else:
                                received_data = []

                            lines.append(
                                [
                                    ReportField('Machine Name', machine, get_machine_name_field(machine)),
                                    ReportField('Domain', machine, 'domain_name'),
                                    ReportField(
                                        'BU / Location',
                                        value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                                    ),
                                    ReportField(
                                        'Instance',
                                        db_instance,
                                        'name',
                                        value=db_instance.name.upper() if db_instance.name else None,
                                    ),
                                    ReportField(
                                        'Machine - Instance',
                                        value=(
                                            f'{getattr(machine, get_machine_name_field(machine))}'
                                            f' - {db_instance.name.upper() if db_instance.name else ""}'
                                        ),
                                    ),
                                    ReportGroup(
                                        'Received Data',
                                        *received_data,
                                        ReportField('OEM data', value='TRUE' if detail_data['oem_data'] else None),
                                        ReportField(
                                            'OEM reliability',
                                            value=db_instance._reliability if detail_data['oem_data'] else None,
                                        ),
                                        ReportField('RAC Node', value='TRUE' if detail_data['rac_node'] else None),
                                        ReportField(
                                            'Status related RAC Nodes',
                                            value=get_related_rac_node_statuses(db_instance),
                                        ),
                                        ReportField('Source', value=detail_data['source']),
                                    ),
                                    *get_manual_database_data(machine, db_instance),
                                ],
                            )
                else:
                    bu_tags = db.get_related(
                        db_instance,
                        path_to_tag,
                        key='business_unit',
                    )
                    detail_data = get_instance_db_completeness_detail_data(
                        db_instance._related[path_to_raw_data],
                        db_instance._related[path_to_oracle_db_gv_instances],
                    )
                    valid = any(evidence_set.valid for evidence_set in detail_data['evidence_sets'])
                    reconstructed_evidence_set_names = {
                        f'{machine.hostname}_{db_instance.name}'.lower(),
                        f'{machine.name}_{db_instance.name}'.lower(),
                    }
                    evidence_set_names = [evidence_set.name.lower() for evidence_set in detail_data['evidence_sets']]

                    if reconstructed_evidence_set_names.intersection(evidence_set_names):
                        received_data = [
                            ReportField('Provided', value='TRUE'),
                            ReportField('Status', value=detail_data['status']),
                            ReportField('Files', value=detail_data['evidence_files_count']),
                            ReportField('Valid', value='TRUE' if valid else 'FALSE'),
                        ]
                    elif detail_data['rac_node']:
                        received_data = [
                            ReportField('Status', value=detail_data['status']),
                        ]
                    else:
                        received_data = []

                    lines.append(
                        [
                            ReportField('Machine Name', machine, get_machine_name_field(machine)),
                            ReportField('Domain', machine, 'domain_name'),
                            ReportField(
                                'BU / Location',
                                value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags)),
                            ),
                            ReportField(
                                'Instance',
                                db_instance,
                                'name',
                                db_instance.name.upper() if db_instance.name else '',
                            ),
                            ReportField(
                                'Machine - Instance',
                                value=(
                                    f'{getattr(machine, get_machine_name_field(machine))}'
                                    f' - {db_instance.name.upper() if db_instance.name else ""}'
                                ),
                            ),
                            ReportGroup(
                                'Received Data',
                                *received_data,
                                ReportField('OEM data', value='TRUE' if detail_data['oem_data'] else None),
                                ReportField(
                                    'OEM reliability',
                                    value=db_instance._reliability if detail_data['oem_data'] else None,
                                ),
                                ReportField('RAC Node', value='TRUE' if detail_data['rac_node'] else None),
                                ReportField('Source', value=detail_data['source']),
                            ),
                            *get_manual_database_data(machine, db_instance),
                        ],
                    )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportField('Instance', formula=Formula.COUNT),
        ReportField('Container', formula=Formula.COUNT),
        ReportField('Machine - Instance', formula=Formula.COUNT),
        ReportGroup(
            'Provided',
            ReportField('Reported', formula=Formula.COUNT),
            ReportField('Edition'),
            ReportField('Version'),
            ReportField('Options'),
            ReportField('Packs'),
            ReportField('OEM'),
            ReportField('Application'),
            ReportField('License Metric Applied'),
            ReportField('Users'),
            ReportField('Devices'),
            ReportField('Env.'),
            ReportField('Source'),
        ),
        ReportGroup(
            'Disaster Recovery (DR)',
            ReportField('Machine', formula=Formula.COUNT),
            ReportField('Instance'),
            ReportField('Container'),
            ReportField('Solution'),
            ReportField('Source'),
        ),
        ReportGroup(
            'Received Data',
            ReportField('Provided', formula=Formula.COUNT),
            ReportField('Status'),
            ReportField('Files'),
            ReportField('Valid', formula=Formula.COUNT),
            ReportField('OEM data', formula=Formula.COUNT),
            ReportField('OEM reliability'),
            ReportField('RAC Node', formula=Formula.COUNT),
            ReportField('Status related RAC Nodes'),
            ReportField('Source'),
        ),
        ReportGroup(
            'Validation',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Comments'),
        ),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (('Provided', 'Source'), ('Provided', 'Source')),
        (('Disaster Recovery (DR)', 'Source'), ('Disaster Recovery (DR)', 'Source')),
        (('Received Data', 'Source'), ('Received Data', 'Source')),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def evidence_set_names_of_type(evidence_sets, identified_type) -> str:
    return ', '.join(
        sorted(evidence_set.name for evidence_set in evidence_sets if evidence_set.type == identified_type),
    )


# %%
def evidence_file_names_of_type(sources, identified_type) -> str:
    path_to_evidence_file = paths.TO_EVIDENCE_FILES_FROM_RAW_DATA
    return ', '.join(
        sorted(
            {
                evidence_file.name
                for source in sources
                for evidence_file in db.get_related_iter(
                    source,
                    path_to_evidence_file,
                    identified_evidence_set_type=identified_type,
                )
            },
        ),
    )


def is_relevant_for_mw(machine: infrastructure.ConsolidatedAbstractMachine) -> bool:
    middleware_software_components = db.get_related_iter(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.MIDDLEWARE,
        publisher__in=('sun', 'oracle', None),
    )
    mw_found = any(
        not is_java_in_software_component_name(middleware_software_component)
        for middleware_software_component in middleware_software_components
    )
    return mw_found


def is_relevant_for_db(machine: infrastructure.ConsolidatedAbstractMachine) -> bool:
    db_software_components = db.get_related_iter(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.DATABASE,
    )
    return db_software_components


def is_relevant_for_mw_and_db(machine: infrastructure.ConsolidatedAbstractMachine) -> bool:
    return is_relevant_for_mw(machine) and is_relevant_for_db(machine)


def is_relevant_for_java(machine: infrastructure.ConsolidatedAbstractMachine) -> bool:
    middleware_software_components = db.get_related_iter(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.MIDDLEWARE,
        publisher__in=('sun', 'oracle', None),
    )
    java_found = any(
        is_java_in_software_component_name(middleware_software_component)
        for middleware_software_component in middleware_software_components
    )
    return java_found


# %%
def get_machine_completeness_data() -> dict:
    machine_type = create_machine_type_map()

    lines = []

    for machine in db.all_iter(infrastructure.ConsolidatedAbstractMachine):
        bu_tags = db.get_related(
            machine,
            path_to_tag,
            key='business_unit',
        )

        machine_host = get_machine_host(machine, machine_type)

        sources = db.get_related_iter(machine, paths.ConsolidatedAbstractMachine.to_raw_data)
        evidence_set_ids = {source._evidence_set_id for source in sources}
        evidence_sets = db.filter(files.EvidenceSet, _id__in=evidence_set_ids)

        cpu_queries_evidence_sets = [
            evidence_set for evidence_set in evidence_sets if evidence_set.type == 'cpu_queries'
        ]
        if cpu_queries_evidence_sets:
            cpu_queries_evidence_sets_valid = (
                'TRUE' if all(evidence_set.valid for evidence_set in cpu_queries_evidence_sets) else 'FALSE'
            )
        else:
            cpu_queries_evidence_sets_valid = None

        power_cli_evidence_sets = [evidence_set for evidence_set in evidence_sets if evidence_set.type == 'power_cli']
        if power_cli_evidence_sets:
            power_cli_evidence_sets_valid = (
                'TRUE' if all(evidence_set.valid for evidence_set in power_cli_evidence_sets) else 'FALSE'
            )
        else:
            power_cli_evidence_sets_valid = None

        lines.append(
            [
                ReportField('Machine Name', machine, get_machine_name_field(machine)),
                ReportField('Domain', machine, 'domain_name'),
                ReportField('BU / Location', value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags))),
                ReportGroup(
                    'Received Data',
                    ReportField('HW / virtualisation type', value=machine_type[machine]),
                    ReportField('VCenter / Host', machine_host, get_machine_name_field(machine_host)),
                    ReportGroup(
                        'Machine CPU Queries',
                        ReportField('Evidence Sets', value=evidence_set_names_of_type(evidence_sets, 'cpu_queries')),
                        ReportField(
                            'Valid',
                            value=cpu_queries_evidence_sets_valid or None,
                        ),
                    ),
                    ReportGroup(
                        'PowerCLI',
                        ReportField('Evidence Sets', value=evidence_set_names_of_type(evidence_sets, 'power_cli')),
                        ReportField(
                            'Valid',
                            value=power_cli_evidence_sets_valid or None,
                        ),
                    ),
                    ReportField('FNMS Evidence Files', value=evidence_file_names_of_type(sources, 'fnms_reports')),
                    ReportField('HP-UD Evidence Sets', value=evidence_set_names_of_type(evidence_sets, 'hp_ud')),
                    ReportField('RVTools Evidence Sets', value=evidence_set_names_of_type(evidence_sets, 'rv_tools')),
                    ReportField('SCCM Evidence Files', value=evidence_file_names_of_type(sources, 'sccm')),
                    ReportField('Snow Evidence Files', value=evidence_file_names_of_type(sources, 'snow')),
                ),
                ReportField('Relevant for MW', value='TRUE' if is_relevant_for_mw(machine) else None),
                ReportField('Relevant for DB', value='TRUE' if is_relevant_for_db(machine) else None),
                ReportField('Relevant for MW + DB', value='TRUE' if is_relevant_for_mw_and_db(machine) else None),
                ReportField('Relevant for Java', value='TRUE' if is_relevant_for_java(machine) else None),
                *get_manual_machine_data(machine=machine),
            ],
        )

    lines.extend(
        [
            ReportField('Machine Name', machine_completeness, 'machine_name'),
            ReportField('Domain', machine_completeness, 'domain'),
            ReportField('BU / Location', machine_completeness, 'bu_location'),
            *get_manual_machine_data(machine_completeness=machine_completeness),
        ]
        for machine_completeness in db.filter_iter(
            provided.MachineCompleteness,
            **{paths.MachineCompleteness.to_abstract_machine: False},
        )
    )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Provided Hardware Infrastructure',
            ReportField('Reported', formula=Formula.COUNT),
            ReportField('Type'),
            ReportField('VM / Partition Technology'),
            ReportField('Type of virtualization - Oracle Licensing perspective'),
            ReportField('Host'),
            ReportField('vCenter'),
            ReportField('vCenter Version'),
            ReportField('Hosted in / Datacenter'),
            ReportField('Cluster'),
            ReportField('OS'),
            ReportField('Manufacturer'),
            ReportField('Server Model'),
            ReportField('No. of Sockets (capacity)'),
            ReportField('No. of CPU (occupied sockets)'),
            ReportField('Cores per CPU'),
            ReportField('Threads per core'),
            ReportField('CPU Type'),
            ReportField('CPU Speed (GHz)'),
            ReportGroup(
                'Cloud',
                ReportField('Cloud Provider'),
                ReportField('Instance Type / Model'),
                ReportField("vCPU's"),
                ReportField('OCPU Per Hour (Oracle)'),
                ReportField('Hyper-Threading'),
            ),
            ReportGroup(
                'IBM LPAR',
                ReportField("Online Virtual CPU's"),
                ReportField('Active CPUs in Pool'),
                ReportField('Entitled Capacity'),
                ReportField('Pool ID'),
                ReportField('LPAR Type'),
                ReportField('LPAR Mode'),
            ),
            ReportGroup(
                'Oracle / Sun Solaris',
                ReportField('Pset.size Value'),
                ReportField('Capped-cpus (ncpu)'),
                ReportField('Pset Name'),
            ),
            ReportGroup(
                'LDOM',
                ReportField('LDOM Manager Version'),
                ReportField('LDOM Max Cores'),
            ),
            ReportGroup(
                'OVM',
                ReportField('vCPUs'),
                ReportField('CPU Affinity'),
            ),
            ReportGroup(
                'HP-UX',
                ReportField('vPar - Total number of virtual processors'),
                ReportField('nPar - Active CPUs / CPU OK'),
            ),
            ReportField('Env.'),
            ReportField('Source'),
        ),
        ReportGroup(
            'Received Data',
            ReportField('HW / virtualisation type', formula=Formula.COUNT),
            ReportField('VCenter / Host', formula=Formula.COUNT),
            ReportGroup(
                'Machine CPU Queries',
                ReportField('Evidence Sets', formula=Formula.COUNT),
                ReportField('Valid', formula=Formula.COUNT),
            ),
            ReportGroup(
                'PowerCLI',
                ReportField('Evidence Sets', formula=Formula.COUNT),
                ReportField('Valid', formula=Formula.COUNT),
            ),
            ReportField('FNMS Evidence Files', formula=Formula.COUNT),
            ReportField('HP-UD Evidence Sets', formula=Formula.COUNT),
            ReportField('RVTools Evidence Sets', formula=Formula.COUNT),
            ReportField('SCCM Evidence Files', formula=Formula.COUNT),
            ReportField('Snow Evidence Files', formula=Formula.COUNT),
        ),
        ReportField('Relevant for MW', formula=Formula.COUNT),
        ReportField('Relevant for DB', formula=Formula.COUNT),
        ReportField('Relevant for MW + DB', formula=Formula.COUNT),
        ReportField('Relevant for Java', formula=Formula.COUNT),
        ReportGroup(
            'Validation',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Comments'),
        ),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (
            ('Provided Hardware Infrastructure', 'Manufacturer'),
            ('Provided Hardware Infrastructure', 'HP-UX', 'nPar - Active CPUs / CPU OK'),
        ),
        (('Provided Hardware Infrastructure', 'Source'), ('Provided Hardware Infrastructure', 'Source')),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def get_fmw_completeness_data_row(
    machine: infrastructure.ConsolidatedAbstractMachine,
) -> list[ReportField | ReportGroup]:
    manual_fmw_data = get_manual_fmw_data(machine)

    bu_tags = db.get_related(
        machine,
        path_to_tag,
        key='business_unit',
    )

    middleware_software_components = db.get_related(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.MIDDLEWARE,
        publisher__in=('sun', 'oracle', None),
    )

    evidence_set_ids = {
        raw_source._evidence_set_id
        for middleware_software_component in middleware_software_components
        for raw_source in db.get_related_iter(middleware_software_component, path_to_raw_data)
    }
    evidence_sets = db.filter(
        files.EvidenceSet,
        _id__in=evidence_set_ids,
        type__in=('middleware', 'fnms_reports', 'hp_ud', 'sccm', 'snow'),
    )

    provided = False
    valid = False
    path_to_evidence_file = raw_paths.EvidenceSet.to_evidence_files

    for evidence_set in evidence_sets:
        mwcollection_evidence_files = db.get_related_iter(
            evidence_set,
            path_to_evidence_file,
            identified_type__in=('mwcollection', 'info'),
        )
        if mwcollection_evidence_files:
            stripped_evidence_set_name = extract_machine_name_from_evidence_set(evidence_set).lower()
            if stripped_evidence_set_name in (machine.name, machine.hostname):
                provided = True
                valid, _, _ = validity_direct_mw_evidences(evidence_set)

    fmw_found = any(
        not is_java_in_software_component_name(middleware_software_component)
        for middleware_software_component in middleware_software_components
    )
    java_found = bool(get_java_products(machine))

    return [
        ReportField('Machine Name', machine, get_machine_name_field(machine)),
        ReportField('Domain', machine, 'domain_name'),
        ReportField('BU / Location', value=', '.join(sorted(bu_tag.value for bu_tag in bu_tags))),
        *manual_fmw_data['provided_data'],
        ReportGroup(
            'Received Data',
            ReportField('Provided', value='TRUE' if provided else None),
            ReportField('Valid', value='TRUE' if valid else 'FALSE' if provided else None),
            ReportField('FMW Found', value='TRUE' if fmw_found else None),
            ReportField('Java Found', value='TRUE' if java_found else None),
            ReportField('FMW Source', value=', '.join(sorted(evidence_set.name for evidence_set in evidence_sets))),
        ),
        *manual_fmw_data['validation_data'],
    ]


# %%
def get_fmw_completeness_data() -> dict:
    fmw_machines = db.filter(
        infrastructure.ConsolidatedAbstractMachine,
        **{
            paths.ConsolidatedAbstractMachine.to_software_component: {
                'type': SoftwareComponentType.MIDDLEWARE,
                'publisher__in': ('sun', 'oracle', None),
            },
        },
    )
    lines = [get_fmw_completeness_data_row(machine) for machine in fmw_machines]

    fmw_machines_ids = {fmw_machine._id for fmw_machine in fmw_machines}

    lines.extend(
        get_fmw_completeness_data_row(machine)
        for machine in db.filter_iter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__notin=fmw_machines_ids,
            **{paths.ConsolidatedAbstractMachine.to_fmw_completeness: True},
        )
    )

    header = [
        ReportField('Machine Name', formula=Formula.COUNT_UNIQUE),
        ReportField('Domain', formula=Formula.COUNT_UNIQUE),
        ReportField('BU / Location', formula=Formula.COUNT_UNIQUE),
        ReportGroup(
            'Provided Software Infrastructure',
            ReportField('Reported', formula=Formula.COUNT),
            ReportField('Product'),
            ReportField('Version'),
            ReportField('Application'),
            ReportField('License Metric Applied'),
            ReportField('Users'),
            ReportField('Devices'),
            ReportField('Env.'),
            ReportField('Source'),
        ),
        ReportGroup(
            'Received Data',
            ReportField('Provided', formula=Formula.COUNT),
            ReportField('Valid', formula=Formula.COUNT),
            ReportField('FMW Found', formula=Formula.COUNT),
            ReportField('Java Found', formula=Formula.COUNT),
            ReportField('FMW Source', formula=Formula.COUNT),
        ),
        ReportGroup(
            'Validation',
            ReportField('Missing', formula=Formula.COUNT),
            ReportField('Comments'),
        ),
    ]

    column_groups = [
        (('Domain',), ('Domain',)),
        (('Provided Software Infrastructure', 'Source'), ('Provided Software Infrastructure', 'Source')),
        (('Received Data', 'FMW Source'), ('Received Data', 'FMW Source')),
    ]

    return {
        'data': lines,
        'header': header,
        'column_groups': column_groups,
    }


# %%
def generate_report() -> None:
    with reporting.ExcelReport('5_tdv.xlsx') as report:
        report.add_styled_nested_data_sheet(
            **get_completeness_validations_data(),
            name='Completeness Validations',
        )
        report.add_styled_data_sheet(
            **get_db_completeness_data(),
            name='DB Completeness',
        )
        report.add_styled_data_sheet(
            **get_machine_completeness_data(),
            name='Machine Completeness',
        )
        report.add_styled_data_sheet(
            **get_fmw_completeness_data(),
            name='FMW Completeness',
        )


# %%
def run(*args):
    generate_report()
    return {'file~5_tdv.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
