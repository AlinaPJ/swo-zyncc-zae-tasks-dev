# %%
import json

from collections import defaultdict

from first import first
from zae_data_models import (
    azure_exports,
    infrastructure,
    products,
)
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from augmentation.utils import machine_classifier
from identification.reporting_utils.sdd_report_utils import (
    LineType,
    MicrosoftReportWarning,
    SddReportUtils,
    get_ad_ou,
    get_full_physical_machine_model_name,
    get_last_successful_discovery,
    group_by_virtual_configuration,
)
from identification.reporting_utils.sdd_report_utils import (
    get_count_in_review as get_count_in_review_from_evidence,
)
from identification.reporting_utils.technologies.base import BaseTechnology
from identification.reporting_utils.technologies.cloud import CloudTechnology
from identification.reporting_utils.technologies.generic import GenericMachineTechnology
from identification.reporting_utils.technologies.oracle_linux_kvm import OracleLinuxKvmTechnology
from identification.reporting_utils.technologies.physical_machine import PhysicalMachineTechnology
from identification.reporting_utils.technologies.unclassified import UnclassifiedMachineTechnology
from identification.reporting_utils.technologies.vmware_vsphere_vcloud import VmwareVsphereVcloudTechnology
from identification.reports.microsoft_sdd_report_utils import computations, formulas
from identification.reports.microsoft_sdd_report_utils.azure_info import (
    get_azure_context_lookup,
)
from identification.reports.microsoft_sdd_report_utils.mappings import COLUMN_MAPPINGS, SheetName
from identification.utils import create_machine_type_map
from inventory.licenses import License
from inventory.products import ProductName
from inventory.utils import get_machine_name_field
from licensing import exceptions, metric_functions
from licensing.defaults_publishers import get_minimum_cores
from licensing.metrics import MetricCategory
from licensing.publishers import Publisher
from licensing.quantifiers import get_quantifier
from shared import consolidated_paths as paths

# %%
INPUT = ['identification']
OUTPUT = ['file~5_microsoft_software_deployment_details.xlsx']

sql_server_mapping = COLUMN_MAPPINGS[SheetName.SQL_SERVER]
windows_mapping = COLUMN_MAPPINGS[SheetName.WINDOWS]
windows_client_mapping = COLUMN_MAPPINGS[SheetName.WINDOWS_CLIENT]


def get_count_in_review(machine):
    """Get Count in Review, falling back to a formula on the Last Successful Discovery column when no evidence has it."""
    return get_count_in_review_from_evidence(machine, fallback=formulas.COUNT_IN_REVIEW_FROM_LAST_DISCOVERY)


# %%
# New calculations
def get_cluster_total_cores(machines_in_cluster):
    errors = []
    total_cores = 0
    for machine_in_cluster in machines_in_cluster:
        cloud_configurations = machine_in_cluster._related.get(paths.ConsolidatedAbstractMachine.to_cloud_config, [])
        # Cloud ESXi has no PhysicalMachine/Cpu relation; derive cores from its cloud configuration.
        if cloud_configurations:
            cores, new_errors = metric_functions.get_cloud_machine_total_cores(
                cloud_configurations[0],
                machine_in_cluster,
            )
            total_cores += cores
            errors.extend(new_errors)
        else:
            physical_machine = metric_functions.get_one_related_model_apply_inapplicable_error(
                machine_in_cluster,
                metric_functions.path_from_abstract_machine_to_physical_machine,
            )
            physical_machine_values, new_errors = metric_functions.get_model_required_fields(
                physical_machine,
                ['number_of_cpus'],
                publisher=Publisher.MICROSOFT,
            )
            errors.extend(new_errors)

            cpu = metric_functions.get_one_related_model_apply_missing_relation_error(
                physical_machine,
                metric_functions.path_from_physical_machine_to_cpu,
            )
            cpu_values, new_errors = metric_functions.get_model_required_fields(
                cpu,
                ['number_of_cores'],
                publisher=Publisher.MICROSOFT,
            )
            errors.extend(new_errors)
            total_cores += physical_machine_values['number_of_cpus'] * cpu_values['number_of_cores']

    return total_cores, errors


def get_cluster_total_logical_processors(machines_in_cluster):
    errors = []
    total_logical_processors = 0
    for machine_in_cluster in machines_in_cluster:
        physical_machine = metric_functions.get_one_related_model_apply_inapplicable_error(
            machine_in_cluster,
            metric_functions.path_from_abstract_machine_to_physical_machine,
        )
        physical_machine_values, new_errors = metric_functions.get_model_required_fields(
            physical_machine,
            ['number_of_cpus'],
            publisher=Publisher.MICROSOFT,
        )
        errors.extend(new_errors)

        cpu = metric_functions.get_one_related_model_apply_missing_relation_error(
            physical_machine,
            metric_functions.path_from_physical_machine_to_cpu,
        )
        cpu_values, new_errors = metric_functions.get_model_required_fields(
            cpu,
            ['number_of_cores', 'threads_per_core'],
            publisher=Publisher.MICROSOFT,
        )
        errors.extend(new_errors)
        total_logical_processors += (
            physical_machine_values['number_of_cpus'] * cpu_values['number_of_cores'] * cpu_values['threads_per_core']
        )

    return total_logical_processors, errors


def get_physical_machine_total_logical_processors(physical_machine, cpu):
    errors = []
    physical_machine_values, new_errors = metric_functions.get_model_required_fields(
        physical_machine,
        ['number_of_cpus'],
        publisher=Publisher.MICROSOFT,
    )
    errors.extend(new_errors)

    cpu_values, new_errors = metric_functions.get_model_required_fields(
        cpu,
        ['number_of_cores', 'threads_per_core'],
        publisher=Publisher.MICROSOFT,
    )
    errors.extend(new_errors)

    total_logical_processors = (
        physical_machine_values['number_of_cpus'] * cpu_values['number_of_cores'] * cpu_values['threads_per_core']
    )

    return total_logical_processors, errors


def get_number_of_windows_vms_in_cluster(virtual_configuration):
    errors = []
    number_of_vms_in_scope = 0
    try:
        windows_software_components = metric_functions.get_multiple_related_models(
            virtual_configuration,
            paths.ConsolidatedVirtualConfiguration.to_software_components_on_referred_machines,
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name='windows',
        )
        number_of_vms_in_scope = len(windows_software_components)
    except exceptions.MissingRelationError:
        pass
    return number_of_vms_in_scope, errors


def count_vms_with_non_freeware_sql(vms):
    recognized_sql_components = ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES | STANDARD_ASSUMED_SQL_COMPONENT_NAMES
    unique_vms = {vm._id: vm for vm in vms}.values()

    number_of_vms_in_scope = 0
    for vm in unique_vms:
        components = [
            component
            for component in vm._related[paths.ConsolidatedAbstractMachine.to_software_component]
            if component.type == SoftwareComponentType.DATABASE and component.name in recognized_sql_components
        ]
        has_authoritative_sql = any(_has_confirmed_sql_server_evidence(component) for component in components)
        eligible_components = (
            [component for component in components if _has_confirmed_sql_server_evidence(component)]
            if has_authoritative_sql
            else components
        )
        if any(
            not component.edition or not is_freeware_sql_edition(component.edition) for component in eligible_components
        ):
            number_of_vms_in_scope += 1
    return number_of_vms_in_scope


def _has_confirmed_sql_server_evidence(record):
    return (
        bool(db.get_related(record, paths.ConsolidatedAbstractMachine.to_lansweeper_all_sql_servers))
        or bool(
            db.get_related(
                record,
                paths.ConsolidatedAbstractMachine.to_snow_microsoft_sql_server_hardware_comparison,
            ),
        )
        or bool(db.get_related(record, paths.ConsolidatedAbstractMachine.to_azure_sql_resource_properties))
    )


def get_number_of_vms_with_sql_server_in_cluster(virtual_configuration):
    errors = []
    number_of_vms_in_scope = 0
    try:
        vms_with_sql_server = db.get_related(
            virtual_configuration,
            paths.ConsolidatedVirtualConfiguration.to_abstract_machine,
            **{
                f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__in': tuple(
                    ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES | STANDARD_ASSUMED_SQL_COMPONENT_NAMES,
                ),
            },
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__type': SoftwareComponentType.DATABASE},
            select_related=[paths.ConsolidatedAbstractMachine.to_software_component],
        )
        number_of_vms_in_scope = count_vms_with_non_freeware_sql(vms_with_sql_server)
    except exceptions.MissingRelationError:
        pass
    return number_of_vms_in_scope, errors


def get_number_of_windows_vms_on_esxi_host(machine, sheet_name):
    number_of_vms_in_scope = 0
    try:
        vms = metric_functions.get_multiple_related_models(
            machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_vmware_host,
            select_related=(paths.ConsolidatedAbstractMachine.to_vmware_virtual_configuration,),
        )
    except exceptions.MissingRelationError:
        return number_of_vms_in_scope, []

    for vm in vms:
        operating_system = get_operating_system(vm)
        if operating_system is None or operating_system.name != 'windows':
            continue
        product_type = get_product_type(operating_system, vm, sheet_name)
        if sheet_name == SheetName.WINDOWS and product_type and product_type.startswith('WIN_SVR'):
            number_of_vms_in_scope += 1
        elif sheet_name == SheetName.WINDOWS_CLIENT and product_type == 'WIN_CLIENT':
            number_of_vms_in_scope += 1
    return number_of_vms_in_scope, []


def get_number_of_windows_vms_on_hyper_v_host(machine, sheet_name):
    number_of_vms_in_scope = 0
    try:
        vms = metric_functions.get_multiple_related_models(
            machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_hyperv_host,
            select_related=(paths.ConsolidatedAbstractMachine.to_hyperv_config,),
        )
    except exceptions.MissingRelationError:
        return number_of_vms_in_scope, []

    for vm in vms:
        operating_system = get_operating_system(vm)
        if operating_system is None or operating_system.name != 'windows':
            continue
        product_type = get_product_type(operating_system, vm, sheet_name)
        if sheet_name == SheetName.WINDOWS and product_type and product_type.startswith('WIN_SVR'):
            number_of_vms_in_scope += 1
        elif sheet_name == SheetName.WINDOWS_CLIENT and product_type == 'WIN_CLIENT':
            number_of_vms_in_scope += 1
    return number_of_vms_in_scope, []


def get_number_of_vms_with_sql_server_on_hyper_v_host(machine):
    number_of_vms_in_scope = 0
    try:
        vms_with_sql_server = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_hyperv_host,
            **{
                f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__in': tuple(
                    ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES | STANDARD_ASSUMED_SQL_COMPONENT_NAMES,
                ),
            },
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__type': SoftwareComponentType.DATABASE},
            select_related=[paths.ConsolidatedAbstractMachine.to_software_component],
        )
        number_of_vms_in_scope = count_vms_with_non_freeware_sql(vms_with_sql_server)
    except exceptions.MissingRelationError:
        pass
    return number_of_vms_in_scope, []


def get_number_of_vms_with_sql_server_on_esxi_host(machine):
    number_of_vms_in_scope = 0
    try:
        vms_with_sql_server = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_vmware_host,
            **{
                f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__in': tuple(
                    ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES | STANDARD_ASSUMED_SQL_COMPONENT_NAMES,
                ),
            },
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__type': SoftwareComponentType.DATABASE},
            select_related=[paths.ConsolidatedAbstractMachine.to_software_component],
        )
        number_of_vms_in_scope = count_vms_with_non_freeware_sql(vms_with_sql_server)
    except exceptions.MissingRelationError:
        pass
    return number_of_vms_in_scope, []


# %%
DATABASE_EDITION_MAPPING = {
    'enterprise': 'SQL_EE',
    'standard': 'SQL_STD',
    'express': 'SQL_XE',
    'intelligence': 'SQL_BI',
    'developer': 'SQL_DEV',
    'compact': 'SQL_COMPACT',
    'web': 'SQL_WEB',
}

# Freeware SQL Server editions to exclude from reports
FREEWARE_SQL_EDITIONS = {'SQL_XE', 'SQL_DEV', 'SQL_COMPACT', 'SQL_WEB'}

# SQL Server component names assumed Enterprise edition when no edition is detected; all other names assume Standard
ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES = {'sql server data quality services', 'sql server master data services'}
STANDARD_ASSUMED_SQL_COMPONENT_NAMES = {
    'sql server',
    'sql server reporting services',
    'sql server integration services',
    'sql server database engine services',
    'sql server analysis services',
    'sql server azure connected services',
}


def is_freeware_sql_edition(edition):
    """Check if a SQL Server edition is freeware.

    Args:
        edition (str): The edition string to check (e.g., 'express', 'developer', 'standard')

    Returns:
        bool: True if the edition is freeware, False otherwise
    """
    if not edition:
        return False
    edition_code = DATABASE_EDITION_MAPPING.get(edition.lower().split(' ')[0])
    return edition_code in FREEWARE_SQL_EDITIONS


def has_unknown_sql_edition(machine):
    machine_has_all_sql_servers = _has_confirmed_sql_server_evidence(machine)
    return (
        not machine_has_all_sql_servers
        and any(
            software_component.name in ('sql server', 'sql server reporting services')
            and not software_component.edition
            for software_component in machine._related[paths.ConsolidatedAbstractMachine.to_software_component]
        )
        and not any(
            software_component.name == 'sql server'
            and software_component.edition
            and not is_freeware_sql_edition(software_component.edition)
            for software_component in machine._related[paths.ConsolidatedAbstractMachine.to_software_component]
        )
    )


def get_operating_system(machine):
    """Get software component object, which is operating system.

    Args:
        machine (object): abstract machine object

    Returns:
        class ConsolidatedSoftwareComponent: software component object

    """
    # Get all operating system components and select the one with highest reliability
    # to match the precedence order: operating_system > operating_system_ad > type
    operating_systems = db.get_related(
        machine,
        paths.ConsolidatedAbstractMachine.to_software_component,
        type=SoftwareComponentType.OPERATING_SYSTEM,
    )

    if not operating_systems:
        return None
    elif len(operating_systems) == 1:
        return operating_systems[0]
    else:
        # Multiple operating systems found - return the one with highest reliability
        return max(operating_systems, key=lambda os: os._reliability)


# Products to exclude from middleware license lines.
# This can be extended if more need to be excluded for a project,
# remember to undo those changes if they should not always be excluded.
EXCLUDED_MIDDLEWARE_PRODUCTS = {
    ProductName.WAREHOUSE_BUILDER.value,
}

# Environment designation formulas
environment_designation_physical_unknown_formula = f"=XLOOKUP(INDIRECT(\"{sql_server_mapping['Machine Name']}\"&ROW()),'{SheetName.WINDOWS}'!{windows_mapping['Machine Name']}:{windows_mapping['Machine Name']},'{SheetName.WINDOWS}'!{windows_mapping['Environment Designation']}:{windows_mapping['Environment Designation']})"
environment_designation_virtual_l1_formula = f"=XLOOKUP(INDIRECT(\"{sql_server_mapping['Virtual Machine L1']}\"&ROW()),'{SheetName.WINDOWS}'!{windows_mapping['Virtual Machine L1']}:{windows_mapping['Virtual Machine L1']},'{SheetName.WINDOWS}'!{windows_mapping['Environment Designation']}:{windows_mapping['Environment Designation']})"

MACHINE_TYPE_MAP = create_machine_type_map()


def has_vms_with_sql_server(host_machine):
    """Check if a host machine (VMware or Hyper-V) has VMs with SQL Server.

    Args:
        host_machine (class): abstract machine object which is a virtualization host

    Returns:
        list: VMs with SQL Server, or empty list if none found
    """
    # Try VMware path first
    try:
        vms = db.get_related(
            host_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_vmware_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name': 'sql server'},
        )
        if vms:
            return vms
    except (AttributeError, KeyError):
        # VMware configuration not available for this host
        pass

    # Try Hyper-V path if VMware didn't work
    try:
        vms = db.get_related(
            host_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_hyperv_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name': 'sql server'},
        )
        if vms:
            return vms
    except (AttributeError, KeyError):
        # Hyper-V configuration not available for this host
        pass

    return []


get_full_operating_system_name = BaseTechnology.get_full_operating_system_name


# Helper functions


def is_windows_edition_missing(operating_system):
    return (
        operating_system is not None
        and operating_system.name == 'windows'
        and (
            (
                not operating_system.edition
                and operating_system.version not in ['7', '8', '10', '11', 'xp', 'vista', '2000', 'me', '98', '95']
            )
            # A bare 'server' edition does not identify the licensable Windows Server edition
            or operating_system.edition == 'server'
        )
    )


def get_physical_hardware_details_warning(physical_machine, cpu):
    missing = []
    if physical_machine.number_of_cpus is None:
        missing.append('Number of CPUs')
    if cpu is None or cpu.number_of_cores is None:
        missing.append('Number of cores')
    if not missing:
        return None
    fields = ', '.join(missing)
    verb = 'is' if len(missing) == 1 else 'are'
    return f'{fields} {verb} missing, values are assumed and displayed in yellow font, considering the minimum licensing requirement.'


def get_vcpu_details_warning(machine):
    if machine.number_of_logical_processors is None:
        return 'Number of vCPUs is missing, value is assumed and displayed in yellow font, considering the minimum licensing requirement.'
    return None


def get_azure_windows_license_type(machine):
    """Get the license type of the machine from the Azure Windows Server VMs export, if present."""
    # Only the Windows Server VMs export has os_type; the SQL VMs license type must not be mixed in.
    resource_properties = db.get_related(
        machine,
        paths.ConsolidatedAbstractMachine.to_azure_sql_resource_properties,
        os_type__ne=None,
    )
    return first((item.license_type for item in resource_properties if item.license_type), None)


def get_product_type(operating_system, machine, sheet_name=None):
    """Get a product code string for a windows operating system.

    Args:
        operating_system (object): operating system ConsolidatedSoftwareComponent
        machine (object): abstract machine object
        sheet_name (str): name of the sheet for which the product type is requested

    Returns:
        str: WIN_SVR_DC (datacenter edition), WIN_SVR_STD (standard edition) or WIN_CLIENT (workstation)

    """
    # Only execute for Windows sheets
    if sheet_name not in (SheetName.WINDOWS, SheetName.WINDOWS_CLIENT, 'Windows', 'Windows Server', 'Windows Client'):
        return None

    # FIXME: More correct/strict product allocation rules, if properly onboarded needs rules in identification.
    if operating_system and operating_system.name == 'windows':
        if operating_system.edition:
            if 'storage server' in operating_system.edition:
                return 'WIN_SVR_OEM'
            if 'server essentials' in operating_system.edition:
                return 'WIN_SVR_ESSENTIALS'
            if 'server' in operating_system.edition:
                if 'standard' in operating_system.edition:
                    if 'evaluation' in operating_system.edition:
                        return 'WIN_SVR_STD_EVAL'
                    if 'azure' in operating_system.edition:
                        return 'WIN_SVR_STD_AZ'
                    return 'WIN_SVR_STD'
                if 'datacenter' in operating_system.edition:
                    if 'evaluation' in operating_system.edition:
                        return 'WIN_SVR_DC_EVAL'
                    if 'azure' in operating_system.edition:
                        return 'WIN_SVR_DC_AZ'
                    return 'WIN_SVR_DC'
                if (
                    'enterprise' in operating_system.edition
                    and operating_system.version
                    and ('2003' in operating_system.version or '2008' in operating_system.version)
                ):
                    return 'WIN_SVR_ENT'
                return 'WIN_SVR_STD'
            return 'WIN_CLIENT'
        elif not operating_system.edition and not operating_system.version:
            azure_product_type = computations.windows_product_type_from_azure_license(
                get_azure_windows_license_type(machine),
            )
            if azure_product_type:
                return azure_product_type

            # Check if machine is physical (has physical machine relation)
            is_physical = bool(machine._related.get(paths.ConsolidatedAbstractMachine.to_physical_machine))
            # Check if machine has any virtual infrastructure
            has_virtual_infrastructure = any(
                [
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_hyperv_config),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_kvm_config),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_zone_config),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_ldom_config),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_lpar_config),
                    machine._related.get(paths.ConsolidatedAbstractMachine.to_cloud_config),
                ],
            )
            # Check if machine is unclassified (no physical AND no virtual infrastructure)
            is_unclassified = not is_physical and not has_virtual_infrastructure

            if has_virtual_infrastructure:
                return 'WIN_SVR_STD'
            elif is_unclassified:
                return 'WIN_SVR_STD'
            elif is_physical:
                classification_mapping = {
                    'server': 'WIN_SVR_STD',
                    'workstation': 'WIN_CLIENT',
                    'unclassified': 'Check the machines_not_classified task in augmentation',
                }

                machine_classification = machine_classifier(machine)
                return classification_mapping[machine_classification]

        if operating_system.version:
            windows_client_versions = ['7', '8', '10', '11', 'xp', 'vista', '2000', 'me', '98', '95']
            for version in windows_client_versions:
                if version in operating_system.version:
                    return 'WIN_CLIENT'

    return None


def get_machine_scope(machine, sheet_name=None):
    """Get In/out of Scope value for a machine based on business rules.

    Rules for Windows sheet:
    - Any Machine with non-Windows OS (except for VMWare hosts) -> "Out of Scope"
    - Any Machine with Windows server OS -> "In Scope"
    - Physical machine with Windows client OS -> "Out of Scope"
    - Unclassified machine (no physical, no virtual infrastructure) with Windows client OS -> "Out of Scope"
    - Virtual machines with Windows client OS -> "In Scope"

    Args:
        machine (object): abstract machine object
        sheet_name (str): name of the sheet ('Windows' or 'SQL Server')

    Returns:
        str: "In Scope" or "Out of Scope" or None
    """
    if sheet_name in (SheetName.SQL_SERVER, 'SQL Server'):
        return 'In Scope'

    operating_system = get_operating_system(machine)

    # If no operating system found, do nothing
    if not operating_system or operating_system.name is None:
        return None
    # VMWare Hosts should always be In Scope
    elif 'esxi' in operating_system.name:
        return 'In Scope'
    # If not Windows, out of scope
    elif operating_system.name != 'windows' and 'esxi' not in operating_system.name:
        return 'Out of Scope'

    # Check if it's a Windows client OS
    product_type = get_product_type(operating_system, machine, sheet_name)
    is_windows_client = product_type == 'WIN_CLIENT'

    # Rule: All machines with Windows client OS -> Out of Scope
    if is_windows_client:
        return 'Out of Scope'
    # Rule: Windows server OS -> In Scope
    elif product_type and product_type.startswith('WIN_SVR'):
        return 'In Scope'
    else:
        return None


def get_column_name_for_product(product):
    """Get report's column header for a given product.

    Args:
        product (class): product name, license or software product object.

    Returns:
        str: header name for a given product.

    """
    product_name = get_name_for_product(product)
    if product_name is None:
        return None

    return f'{product_name} Used'.title()


def get_column_name_for_quantification_filters_section(filters):
    """Get report's column header for a given product coming from quantification filters section.

    Args:
        filters (dict): filters section from quantifications

    Returns:
        str: header name for a given product.

    """
    temporary_product = products.SoftwareProduct(
        name=filters['name'],
        edition=filters.get('edition'),
    )
    return get_column_name_for_product(temporary_product)


def get_name_for_product(product):
    """Get name of the product, which is either Oracle Product, a License or a Software Product object.

    Args:
        product (class): software product, license or product name object.

    Raises:
        RuntimeError: raised when unknown product type is given
    Returns:
        str | None: name of the product, or None if a non-Oracle ProductName is given

    """
    if isinstance(product, ProductName):
        name = product.value
    elif isinstance(product, License):
        if product in DATABASE_EDITION_MAPPING.values():
            return product.edition
        name = product.name
    elif isinstance(product, products.SoftwareProduct):
        try:
            license = License((product.name, product.edition))
        except ValueError:
            try:
                if ProductName(product.name) == ProductName.DATABASE and product.edition in DATABASE_EDITION_MAPPING:
                    return DATABASE_EDITION_MAPPING[product.edition].edition
                else:
                    return get_name_for_product(ProductName(product.name))
            except ValueError:
                return None
        return get_name_for_product(license)
    else:
        raise RuntimeError(f'Unexpected product type: {type(product)}')

    return name


def get_minimum_number_of_licensable_physical_cores(
    value,
    conflicted,
    default,
    sheet_name=None,
    number_of_cpus=None,
    product_type=None,
):
    """Convert the total number of cores into a viable minimum number of licensable physical cores.

    It is intended to unpack the get_metric_function_data function results to get the necessary arguments.

    Args:
        value: total number of cores from a metric function.
        conflicted: any error information regarding conflicts with metrics
        default: default values used in metric data value calculations.
        sheet_name: the name of the sheet that is being handled.
        number_of_cpus: the number of cpus in the system.
        product_type: the product type.

    Returns:
        dict: dictionary with metric data value, information if any fields used to calculate metric are in conflict and if
            any default values were used in metric data value calculations.

    """
    minimum_value = get_minimum_cores(
        sheet_name=sheet_name,
        number_of_cpus=number_of_cpus,
        publisher=Publisher.MICROSOFT,
    )

    # Handle None values
    if value is None:
        value = minimum_value

    # For Windows client machines, don't calculate minimum cores
    if product_type == 'WIN_CLIENT':
        return {
            'value': None,
            'conflicted': conflicted,
            'default': default,
        }

    return {
        'value': max(minimum_value, value),
        'conflicted': conflicted,
        'default': default,
    }


def get_cluster_minimum_licensable_cores(machines_in_cluster, sheet_name=None):
    """Get minimum number of licensable physical cores for a cluster.

    This function calculates the minimum licensable cores for each machine in the cluster
    and returns the sum, which represents the total minimum licensing requirement
    for the entire cluster.

    Args:
        machines_in_cluster (list): List of machines in the cluster
        sheet_name (str): Sheet name to determine licensing rules

    Returns:
        tuple: (total_minimum_cores, errors) where total_minimum_cores is int
               and errors is list of error objects
    """
    errors = []
    total_minimum_cores = 0

    for machine_in_cluster in machines_in_cluster:
        physical_machine = metric_functions.get_one_related_model_apply_inapplicable_error(
            machine_in_cluster,
            metric_functions.path_from_abstract_machine_to_physical_machine,
        )

        cpu = metric_functions.get_one_related_model_apply_missing_relation_error(
            physical_machine,
            metric_functions.path_from_physical_machine_to_cpu,
        )

        operating_system = get_operating_system(machine_in_cluster)
        total_cores_result = BaseTechnology.get_metric_function_data(
            metric_functions.get_physical_machine_total_cores,
            physical_machine,
            cpu,
        )

        minimum_cores_result = get_minimum_number_of_licensable_physical_cores(
            **total_cores_result,
            sheet_name=sheet_name,
            number_of_cpus=getattr(physical_machine, 'number_of_cpus', None),
            product_type=get_product_type(operating_system, machine_in_cluster, sheet_name),
            # TODO: Check WIN CLIENT inclusion when we have Hyper-V Clusters
        )

        # Add to total if we got a valid result
        if minimum_cores_result['value'] is not None:
            total_minimum_cores += minimum_cores_result['value']

        # Collect any conflicts or defaults as errors
        if minimum_cores_result['conflicted']:
            errors.append(
                exceptions.MissingDataError(
                    object_id=machine_in_cluster._id,
                    conflict=f'Conflicted data for machine {getattr(machine_in_cluster, "hostname", "unknown")}',
                ),
            )
        if minimum_cores_result['default']:
            errors.append(
                exceptions.MissingDataError(
                    object_id=machine_in_cluster._id,
                    default_value=minimum_cores_result['default'],
                ),
            )

    return total_minimum_cores, errors


def get_sql_editions(machine):
    return [
        software_component.edition
        for software_component in machine._related[paths.ConsolidatedAbstractMachine.to_software_component]
        if software_component.name
        and 'sql server' in software_component.name
        and not is_freeware_sql_edition(software_component.edition)
    ]


def has_non_freeware_sql_server(machine):
    """Check if machine has any non-freeware SQL Server components.

    Args:
        machine (class): abstract machine object

    Returns:
        bool: True if machine has at least one non-freeware SQL Server component, False otherwise
    """
    try:
        software_components = machine._related.get(paths.ConsolidatedAbstractMachine.to_software_component, [])
    except (KeyError, AttributeError):
        software_components = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_software_component)

    return any(
        software_component.type == SoftwareComponentType.DATABASE
        and software_component.name
        and 'sql server' in software_component.name.lower()
        and not is_freeware_sql_edition(software_component.edition)
        for software_component in software_components
    )


# %%
class MicrosoftSddReport(BaseTechnology, SddReportUtils):
    is_microsoft_variant = True

    def __init__(self, sheet_name, quantifications=None):
        self.encountered_abstract_machines = set()
        self.quantifications_by_key = defaultdict(dict)
        self.quantifications = quantifications
        self.sheet_name = sheet_name
        self.azure_context_lookup = get_azure_context_lookup()

    def get_sheet_related_lines(self, machine, operating_system=None):
        """Get line items relevant for sheet.

        Args:
            machine (class): abstract machine object.
            operating_system: software component object which is operating system. Computed from
                `machine` if not provided (this default keeps shared technology-class call sites,
                which are unaware of this report-specific parameter, working correctly).

        Returns:
            list: list of lines relevant for the sheet.

        """
        if operating_system is None:
            operating_system = get_operating_system(machine)

        if self.sheet_name in (SheetName.SQL_SERVER, 'SQL Server') and has_non_freeware_sql_server(machine):
            return self.get_db_instance_items(machine)
        elif self.sheet_name in (
            SheetName.WINDOWS,
            SheetName.WINDOWS_CLIENT,
            'Windows',
            'Windows Server',
            'Windows Client',
        ):
            return self.get_windows_line_items(machine)

        return []

    def get_windows_client_sheet(self):
        self.prepare_quantifications(self.quantifications)
        defined_machines_infrastructure_lines = self.get_machines_with_defined_infrastructure_lines()

        lines = [
            *self.get_cloud_machine_lines(),
            *UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machines_lines(self),
            *defined_machines_infrastructure_lines,
            *UnclassifiedMachineTechnology.get_unclassified_machines_lines(self),
        ]

        formulas = {
            'count_linetype': '=COUNTIFS(B{{start_row}}:B{{end_row}}, "{linetype}")',
            'sum': '=SUM({start}:{end})',
        }

        header = [
            ReportField('Line Type'),
            ReportField('Warnings'),
            ReportGroup(
                'Machine Scope',
                ReportField('Environment Designation'),
                ReportField('In/out of Scope'),
                ReportField('Reason for out of Scope'),
            ),
            ReportField(' '),
            ReportGroup(
                'Inventory Data',
                ReportField('AD OU', auto_hide=True),
                ReportField('Count in Review', auto_hide=True),
                ReportField('Last Successful Discovery', auto_hide=True),
            ),
            ReportField('  '),
            ReportGroup(
                'Hardware Inventory Details',
                ReportField('Datacenter', formula=formulas['count_linetype'].format(linetype='Datacenter')),
                ReportField('Cluster', formula=formulas['count_linetype'].format(linetype='Cluster')),
                ReportField(
                    'Machine Name',
                    formula=(
                        formulas['count_linetype'].format(linetype='Physical Machine')
                        + f' + COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.UNCLASSIFIED}")'
                    ),
                ),
                ReportField('Machine Model'),
                ReportField('Number of Processors'),
                ReportField('Cores per CPU'),
                ReportField('Total Physical Cores'),
                ReportField('Total Cluster Cores'),
                ReportField(
                    'Virtual Machine L1',
                    formula=(
                        formulas['count_linetype'].format(linetype=LineType.VIRTUAL_SERVER_L1)
                        + f'+COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.AZURE_VIRTUAL_SERVER}")'
                    ),
                ),
                ReportField('Machine Type'),
                ReportField('Operating System'),
                ReportField('Powerstate'),
                ReportField('vCPUs'),
                ReportField('Dynamically Provisioned'),
            ),
            ReportField('   '),
            ReportGroup(
                'Azure Information',
                ReportField('Subscription Name'),
                ReportField('Subscription Id'),
                ReportField('Resource Group'),
                ReportField('AHB Cores'),
                ReportField('License Type'),
                ReportField('Offer Type'),
                ReportField('Hybrid Benefit'),
            ),
            ReportField('    '),
            ReportGroup(
                'Hardware License Calculations',
                ReportField('Total Cores'),
                ReportField('Total Logical Processors'),
                ReportField('Number of VMs'),
                ReportField('Number of VMs in scope'),
                ReportField('Number of Production VMs in scope'),
                ReportField('Number of hosts in cluster'),
                ReportField('Minimum number of licensable physical cores'),
            ),
            ReportField('     '),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField('Product Type'),
                ReportField('Version'),
            ),
            ReportField('      '),
            ReportGroup(
                'Assigned Licenses',
                ReportField('SA Required'),
                ReportField('License Model'),
                ReportField('License Assigned'),
                ReportField('License Qty Assigned (No. of Cores)', formula=formulas['sum']),
                ReportField('Notes'),
            ),
            ReportField('           '),
            ReportField('Source'),
        ]

        column_groups = [
            (('Machine Scope', 'Environment Designation'), ('Machine Scope', 'Reason for out of Scope')),
            (('Inventory Data', 'AD OU'), ('Inventory Data', 'Last Successful Discovery')),
            (('Hardware Inventory Details', 'Datacenter'), ('Hardware Inventory Details', 'Dynamically Provisioned')),
            (('Azure Information', 'Subscription Name'), ('Azure Information', 'Hybrid Benefit')),
            (
                ('Hardware License Calculations', 'Total Cores'),
                ('Hardware License Calculations', 'Minimum number of licensable physical cores'),
            ),
            (
                ('Software Deployment & Usage Details', 'Product Type'),
                ('Software Deployment & Usage Details', 'Version'),
            ),
            (('Assigned Licenses', 'SA Required'), ('Assigned Licenses', 'Notes')),
            (('Source',), ('Source',)),
        ]

        return {'name': self.sheet_name, 'data': lines, 'header': header, 'column_groups': column_groups}

    def get_db_instance_items(self, machine):
        """Build the SQL Server Product Type / Component / Version / Instance Name fields for a machine.

        For each DbInstance on the machine, resolves the related SoftwareComponent (type=DATABASE) and
        determines the edition (Enterprise/Standard) to report, applying this precedence:

        1. Freeware editions (Express, Developer, Compact) are skipped entirely - not licensable.
        2. If any SQL Server component on the machine is confirmed by an authoritative source
           (Lansweeper AllSqlServers, Snow MicrosoftSqlServerHardwareComparison, or Azure
           ResourceProperties), they are all treated as equally trusted and reported side-by-side without excluding each other.
           Components sourced only from generic inventories (e.g. lansweeper.AllSoftware, snow.ApplicationsPerComputer)
           get skipped once any of the three trusted sources confirms SQL Server presence on that machine.
        3. If the component already resolved to a SoftwareProduct (through the identification catalog), its edition is used directly.
        4. Otherwise, if the raw component has an explicit edition string, it is mapped via
           DATABASE_EDITION_MAPPING.
        5. Otherwise (no edition known), the edition is assumed from the component name: names in
           ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES assume Enterprise, names in
           STANDARD_ASSUMED_SQL_COMPONENT_NAMES assume Standard, and any other unrecognized name is
           left without a Product Type rather than silently guessing.
        6. Ghost db instances (reliability 0) are deduplicated by software component id, so the same
           underlying install is not reported more than once.

        Args:
            machine (class): Machine with path to db instance

        Returns:
            list: list of ReportGroup objects, which contain relevant ReportFields, or an empty list
                if no Product Type could be determined for any db instance on the machine.

        """
        processed_software_components = set()
        db_instances = machine._related[paths.ConsolidatedAbstractMachine.to_db_instance]

        product_type = set()
        version = []
        component = set()
        instance_names = []
        application_supported = set()
        in_scope = False
        database_assumption = False

        for db_instance in db_instances:
            db_completeness = db.get_related(db_instance, paths.ConsolidatedAbstractMachine.to_db_completeness)

            try:
                sql_software_components = db.get_related(
                    machine,
                    paths.ConsolidatedAbstractMachine.to_software_component,
                    name__like='sql server%',
                    type=SoftwareComponentType.DATABASE,
                )
                all_sql_servers_found = any(
                    _has_confirmed_sql_server_evidence(sql_software_component)
                    for sql_software_component in sql_software_components
                )

                database_software_component = db.get_one_related(
                    db_instance,
                    paths.ConsolidatedDbInstance.to_software_component,
                    type=SoftwareComponentType.DATABASE,
                )
                # Skip freeware SQL Server editions
                if database_software_component.edition and is_freeware_sql_edition(database_software_component.edition):
                    continue

                if all_sql_servers_found and not _has_confirmed_sql_server_evidence(database_software_component):
                    continue

                software_product = first(
                    db.get_related_iter(
                        database_software_component,
                        paths.ConsolidatedSoftwareComponent.to_product,
                    ),
                )

                component_column = None
                if database_software_component:
                    component_column = ' '.join(
                        [
                            str(database_software_component.name),
                            str(database_software_component.version),
                            str(database_software_component.edition),
                        ],
                    )

                # Handle reporting when products are not yet available.
                if software_product:
                    product_type.add(
                        getattr(
                            DATABASE_EDITION_MAPPING.get(software_product.edition),
                            'name',
                            None,
                        ),
                    )
                else:
                    database_edition = getattr(database_software_component, 'edition', None)
                    if database_edition:
                        product_type.add(DATABASE_EDITION_MAPPING.get(database_edition.split()[0]))
                    elif database_software_component.name in ENTERPRISE_ASSUMED_SQL_COMPONENT_NAMES:
                        database_assumption = True
                        product_type.add(DATABASE_EDITION_MAPPING.get('enterprise'))
                    elif database_software_component.name in STANDARD_ASSUMED_SQL_COMPONENT_NAMES:
                        database_assumption = True
                        product_type.add(DATABASE_EDITION_MAPPING.get('standard'))
                    component.add(component_column)

                version.append(database_software_component.version)

                # For ghost instances, only process if this software component wasn't already processed
                if db_instance._reliability == 0 and database_software_component._id in processed_software_components:
                    continue

                # Track the software component to avoid duplicates
                processed_software_components.add(database_software_component._id)

                # Create the DB instance line
                instance_names.append(db_instance.name)
                application_supported.add(BaseTechnology.join_model_field_values(db_completeness, 'application'))

                in_scope = True
            except ObjectDoesNotExist:
                # Handle case where DB instance has no software component (mainly for ghost instances)
                continue

        if not product_type:
            return []
        else:
            return [
                ReportGroup(
                    'Software Deployment & Usage Details',
                    ReportField('Instance Name', value=instance_names),
                    ReportField('Product Type', value=list(product_type), default=database_assumption),
                    ReportField('Component', value=list(component)),
                    ReportField('Version', value=version),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField('In/out of Scope', value='In Scope' if in_scope else ''),
                ),
                ReportGroup(
                    'Non System Data',
                    ReportField('Application Supported', value=list(application_supported)),
                ),
            ]

    def get_windows_line_items(self, machine):
        """Get items for sheet_related_items for windows tab.

        Args:
            machine (class): Machine

        Returns:
            list: list of ReportGroup objects, which contain relevant ReportFields

        """
        operating_system = get_operating_system(machine)
        product_type_value = self.get_product_type(operating_system, machine)
        is_windows_client_sheet = self.sheet_name in (SheetName.WINDOWS_CLIENT, 'Windows Client')
        is_windows_server_sheet = self.sheet_name in (SheetName.WINDOWS, 'Windows', 'Windows Server')

        if is_windows_client_sheet and product_type_value != 'WIN_CLIENT':
            return []
        if is_windows_server_sheet and product_type_value == 'WIN_CLIENT':
            return []

        return [
            ReportGroup(
                'Machine Scope',
                ReportField(
                    'In/out of Scope',
                    value=self.get_machine_scope(machine),
                ),
            ),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField(
                    'Product Type',
                    value=self.get_product_type(operating_system, machine),
                    default=is_windows_edition_missing(operating_system),
                ),
                ReportField(
                    'Version',
                    value=getattr(operating_system, 'version', None),
                ),
            ),
        ]

    def prepare_quantifications(self, quantifications):
        """Prepare QUANTIFICATIONS_BY_KEY constant for given quantifications.

        The PROC and NUP license quantities are stored separately in the quantification results.
        Encountered quantities for both are stored in a dict to have access to both values for a product.

        Updates the self.quantifications_by_key dictionary which has a grouper as key and nested dict as value.
        This should then contain the product used as the key and a dict as the value which contains keys and
        values for the PROC and NUP quantity.

        Args:
            quantifications (list): list of dictionaries containing calculated quantities for certain products.

        """
        if quantifications:
            for section in quantifications:
                if get_column_name_for_quantification_filters_section(section['filters']):
                    product_used = get_column_name_for_quantification_filters_section(section['filters'])
                    for component in section['components']:
                        if product_used not in self.quantifications_by_key[component['key']]:
                            self.quantifications_by_key[component['key']][product_used] = {
                                MetricCategory.NUP: None,
                                MetricCategory.PROC: None,
                            }

                        quantity_type = get_quantifier(section['quantifier']).category

                        if self.quantifications_by_key[component['key']][product_used][quantity_type]:
                            raise ValueError(f'{product_used} {quantity_type.value} value is already assigned.')

                        self.quantifications_by_key[component['key']][product_used][quantity_type] = component[
                            'quantity'
                        ]

    def get_report(self):
        """Main function which generates all relevant lines for the Software Deployment Details report.

        Returns:
            dict: dictionary with data, header and column groups required to generate the report

        """
        self.prepare_quantifications(self.quantifications)

        # Calculate these lines first, so their abstract_machines are added to self.encountered_abstract_machines
        defined_machines_infrasturctures_lines = self.get_machines_with_defined_infrastructure_lines()

        lines = [
            *self.get_cloud_machine_lines(),
            *UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machines_lines(self),
            *defined_machines_infrasturctures_lines,
            *UnclassifiedMachineTechnology.get_unclassified_machines_lines(self),
        ]

        formulas = {
            'count_linetype': '=COUNTIFS(B{{start_row}}:B{{end_row}}, "{linetype}")',
            'sum': '=SUM({start}:{end})',
        }

        header = [
            ReportField('Line Type'),
            ReportField('Warnings'),
            ReportGroup(
                'Machine Scope',
                ReportField('Environment Designation'),
                ReportField('In/out of Scope'),
                ReportField('Reason for out of Scope'),
            ),
            ReportField(' '),
            ReportGroup(
                'Inventory Data',
                ReportField('AD OU', auto_hide=True),
                ReportField('Count in Review', auto_hide=True),
                ReportField('Last Successful Discovery', auto_hide=True),
            ),
            ReportField('  '),
            ReportGroup(
                'Hardware Inventory Details',
                ReportField('Datacenter', formula=formulas['count_linetype'].format(linetype='Datacenter')),
                ReportField('Cluster', formula=formulas['count_linetype'].format(linetype='Cluster')),
                ReportField(
                    'Machine Name',
                    formula=(
                        formulas['count_linetype'].format(linetype='Physical Machine')
                        + f' + COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.UNCLASSIFIED}")'
                    ),
                ),
                ReportField('Machine Model'),
                ReportField('Number of Processors'),
                ReportField('Cores per CPU'),
                ReportField('Total Physical Cores'),
                ReportField('Total Cluster Cores'),
                ReportField(
                    'Virtual Machine L1',
                    formula=(
                        formulas['count_linetype'].format(linetype=LineType.VIRTUAL_SERVER_L1)
                        + f'+COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.AZURE_VIRTUAL_SERVER}")'
                    ),
                ),
                ReportField('Machine Type'),
                ReportField('Operating System'),
                ReportField('Powerstate'),
                ReportField('vCPUs'),
                ReportField('Dynamically Provisioned'),
            ),
            ReportField('   '),
            ReportGroup(
                'Azure Information',
                ReportField('Subscription Name'),
                ReportField('Subscription Id'),
                ReportField('Resource Group'),
                ReportField('AHB Cores'),
                ReportField('License Type'),
                ReportField('Offer Type'),
                ReportField('Hybrid Benefit'),
            ),
            ReportField('    '),
            ReportGroup(
                'Hardware License Calculations',
                ReportField('Total Cores'),
                ReportField('Total Logical Processors'),
                ReportField('Number of VMs'),
                ReportField('Number of VMs in scope'),
                ReportField('Number of Production VMs in scope'),
                ReportField('Number of hosts in cluster'),
                ReportField('Minimum number of licensable physical cores'),
            ),
            ReportField('     '),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField('Product Type'),
                ReportField('Version'),
            ),
            ReportField('      '),
            ReportGroup(
                'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
                ReportField(
                    'Per VM',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Host',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Host - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Stand-alone Physical',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Stand-alone Physical - Cost',
                    formula=formulas['sum'],
                ),
            ),
            ReportField('       '),
            ReportGroup(
                'Windows Standard Licensing Scenarios (core licenses per host/physical)',
                ReportField(
                    'Per VM - All VMs',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - All VMs - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Production VMs',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Production VMs - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Non-Production VMs',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Non-Production VMs - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Stand-alone Physical',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per Stand-alone Physical - Cost',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Other Scenario',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Remarks',
                ),
            ),
            ReportField('        '),
            ReportGroup(
                'Cost Comparison',
                ReportField(
                    'Per Host - Cost (DC)',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Per VM - Cost (STD + DC)',
                    formula=formulas['sum'],
                ),
            ),
            ReportField('          '),
            ReportGroup(
                'Assigned Licenses',
                ReportField('SA Required'),
                ReportField('License Model'),
                ReportField('License Assigned'),
                ReportField(
                    'License Qty Assigned (No. of Cores)',
                    formula=formulas['sum'],
                ),
                ReportField('Notes'),
            ),
            ReportField('           '),
            ReportField('Source'),
        ]

        column_groups = [
            (('Machine Scope', 'Environment Designation'), ('Machine Scope', 'Reason for out of Scope')),
            (('Inventory Data', 'AD OU'), ('Inventory Data', 'Last Successful Discovery')),
            (('Hardware Inventory Details', 'Datacenter'), ('Hardware Inventory Details', 'Dynamically Provisioned')),
            (('Azure Information', 'Subscription Name'), ('Azure Information', 'Hybrid Benefit')),
            (
                ('Hardware License Calculations', 'Total Cores'),
                ('Hardware License Calculations', 'Minimum number of licensable physical cores'),
            ),
            (
                ('Software Deployment & Usage Details', 'Product Type'),
                ('Software Deployment & Usage Details', 'Version'),
            ),
            (
                ('Windows Datacenter Licensing Scenarios (core licenses per host/physical)', 'Per VM'),
                (
                    'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
                    'Per Stand-alone Physical - Cost',
                ),
            ),
            (
                ('Windows Standard Licensing Scenarios (core licenses per host/physical)', 'Per VM - All VMs'),
                (
                    'Windows Standard Licensing Scenarios (core licenses per host/physical)',
                    'Remarks',
                ),
            ),
            (
                ('Cost Comparison', 'Per Host - Cost (DC)'),
                ('Cost Comparison', 'Per VM - Cost (STD + DC)'),
            ),
            (('Assigned Licenses', 'SA Required'), ('Assigned Licenses', 'Notes')),
            (('Source',), ('Source',)),
        ]

        return {'name': self.sheet_name, 'data': lines, 'header': header, 'column_groups': column_groups}

    def get_sql_server_sheet(self):
        """Create lines for SQL Server Sheet."""
        sql_server_machines_lines = self.get_sql_server_machines_lines()
        lines = [
            *sql_server_machines_lines,
        ]
        formulas = {
            'count_linetype': '=COUNTIFS(B{{start_row}}:B{{end_row}}, "{linetype}")',
            'count_yes': '=COUNTIFS({start}:{end}, "Yes")',
            'sum': '=SUM({start}:{end})',
        }

        header = [
            ReportField('Line Type'),
            ReportField('Warnings'),
            ReportGroup(
                'Machine Scope',
                ReportField('Environment Designation'),
                ReportField('In/out of Scope'),
                ReportField('Reason for out of Scope'),
            ),
            ReportField(' '),
            ReportGroup(
                'Inventory Data',
                ReportField('AD OU', auto_hide=True),
                ReportField('Count in Review', auto_hide=True),
                ReportField('Last Successful Discovery', auto_hide=True),
            ),
            ReportField('  '),
            ReportGroup(
                'Hardware Inventory Details',
                ReportField('Datacenter', formula=formulas['count_linetype'].format(linetype='Datacenter')),
                ReportField('Cluster', formula=formulas['count_linetype'].format(linetype='Cluster')),
                ReportField(
                    'Machine Name',
                    formula=(
                        formulas['count_linetype'].format(linetype='Physical Machine')
                        + f' + COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.UNCLASSIFIED}")'
                    ),
                ),
                ReportField('Machine Model'),
                ReportField('Number of Processors'),
                ReportField('Cores per CPU'),
                ReportField('Total Physical Cores'),
                ReportField('Total Cluster Cores'),
                ReportField(
                    'Virtual Machine L1',
                    formula=(
                        formulas['count_linetype'].format(linetype=LineType.VIRTUAL_SERVER_L1)
                        + f'+COUNTIFS(B{{start_row}}:B{{end_row}}, "{LineType.AZURE_VIRTUAL_SERVER}")'
                    ),
                ),
                ReportField('Machine Type'),
                ReportField('Operating System'),
                ReportField('Powerstate'),
                ReportField('vCPUs'),
                ReportField('Dynamically Provisioned'),
            ),
            ReportField('   '),
            ReportGroup(
                'Azure Information',
                ReportField('Subscription Name'),
                ReportField('Subscription Id'),
                ReportField('Resource Group'),
                ReportField('License Type'),
                ReportField('STD AHB Cores'),
                ReportField('ENT AHB Cores'),
                ReportField('Offer Type'),
                ReportField('Hybrid Benefit'),
            ),
            ReportField('    '),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField('Product Type'),
                ReportField('Instance Name'),
                ReportField('Component'),
                ReportField('Version'),
                ReportField('Active / Passive'),
                ReportField('If Passive, Active Machine Name'),
            ),
            ReportField('     '),
            ReportGroup(
                'Hardware License Calculations',
                ReportField('Total Cores'),
                ReportField('Total Logical Processors'),
                ReportField('Number of VMs'),
                ReportField('Number of VMs in scope'),
                ReportField('Number of Production VMs in scope'),
                ReportField('Number of hosts in cluster'),
                ReportField('Minimum number of licensable physical cores'),
            ),
            ReportField('      '),
            ReportGroup(
                'Non System Data',
                ReportField('Application Supported'),
                ReportField('Unique Users Able to Access (for Server/CAL Calculations)'),
                ReportField('Licensable'),
            ),
            ReportField('       '),
            ReportGroup(
                'License Requirements',
                ReportField(
                    'Proc/Core Requirement - per VM',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Proc/Core Requirement - per Host',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Cost Proc/Core Requirement - per VMs (STD)',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'Cost Proc/Core Requirement - per VMs (EE)',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'TOTAL per VM Cost Proc/Core Requirement - per Host',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'TOTAL Physical Cost Proc/Core Requirement - per Host (STD)',
                    formula=formulas['sum'],
                ),
                ReportField(
                    'TOTAL Physical Cost Proc/Core Requirement - per Host (EE)',
                    formula=formulas['sum'],
                ),
                ReportField('License Level (Virtual Core / Physical Core / Server)'),
                ReportField('License Requirement'),
                ReportField('SA Required'),
            ),
            ReportField('        '),
            ReportGroup(
                'Assigned Licenses',
                ReportField('License Model'),
                ReportField('License Assigned'),
                ReportField(
                    'License Qty Assigned (No. of Cores)',
                    formula=formulas['sum'],
                ),
                ReportField('Notes'),
            ),
            ReportField('         '),
            ReportField('Source'),
        ]

        column_groups = [
            (('Machine Scope', 'Environment Designation'), ('Machine Scope', 'Reason for out of Scope')),
            (('Inventory Data', 'AD OU'), ('Inventory Data', 'Last Successful Discovery')),
            (('Hardware Inventory Details', 'Datacenter'), ('Hardware Inventory Details', 'Dynamically Provisioned')),
            (('Azure Information', 'Subscription Name'), ('Azure Information', 'Hybrid Benefit')),
            (
                ('Software Deployment & Usage Details', 'Product Type'),
                ('Software Deployment & Usage Details', 'If Passive, Active Machine Name'),
            ),
            (
                ('Hardware License Calculations', 'Total Cores'),
                ('Hardware License Calculations', 'Minimum number of licensable physical cores'),
            ),
            (('Non System Data', 'Application Supported'), ('Non System Data', 'Licensable')),
            (('License Requirements', 'Proc/Core Requirement - per VM'), ('License Requirements', 'SA Required')),
            (('Assigned Licenses', 'License Model'), ('Assigned Licenses', 'Notes')),
            (('Source',), ('Source',)),
        ]

        descriptions = [
            'The SQL Server sheet shows only the licensable SQL Server installations - SQL Server Standard Edition and SQL Server Enterprise Edition.',
            'The freeware SQL editions - Developer, Express, Compact - are not included in this overview.',
        ]

        return {
            'name': self.sheet_name,
            'data': lines,
            'header': header,
            'column_groups': column_groups,
            'descriptions': descriptions,
        }

    def get_sql_server_machines_lines(self):
        """Get lines for machines with a SQL Server software component."""
        self.prepare_quantifications(self.quantifications)
        defined_machines_infrastructure_lines = self.get_machines_with_defined_infrastructure_lines()

        lines = [
            *self.get_cloud_machine_lines(),
            *UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machines_lines(self),
            *defined_machines_infrastructure_lines,
            *UnclassifiedMachineTechnology.get_unclassified_machines_lines(self),
        ]

        return lines

    def get_machines_with_defined_infrastructure_lines(self):
        """Get lines for machines with known/defined infrastructure.

        This includes vmware with or without vcenter, physical machine related infrastructure, etc.

        Returns:
            list: list of lines (dictionaries with ReportFields)

        """
        physical_abstract_machines = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            **{paths.ConsolidatedAbstractMachine.to_physical_machine: True},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_generic_config,
                paths.ConsolidatedAbstractMachine.to_generic_config_from_host,
                paths.ConsolidatedAbstractMachine.to_hyperv_config,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
                paths.ConsolidatedAbstractMachine.to_lansweeper_all_devices,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_lpar_config,
                paths.ConsolidatedAbstractMachine.to_lpar_cpu_pool_configuration,
                paths.ConsolidatedAbstractMachine.to_lpar_physical_machine,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_ovm_config,
                paths.ConsolidatedAbstractMachine.to_ovs_agent_log,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_software_product,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_managing_host_from_host,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_zone_config,
                paths.ConsolidatedAbstractMachine.to_cloud_config,
            ],
        )

        cloud_esxi_abstract_machines = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            **{paths.ConsolidatedAbstractMachine.to_cloud_config: True},
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name': 'esxi'},
            **{paths.ConsolidatedAbstractMachine.to_managing_host_from_host: True},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cloud_config,
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_lpar_config,
                paths.ConsolidatedAbstractMachine.to_lpar_cpu_pool_configuration,
                paths.ConsolidatedAbstractMachine.to_lpar_physical_machine,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_ovm_config,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_software_product,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_managing_host_from_host,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component,
                paths.ConsolidatedAbstractMachine.to_zone_config,
            ],
        )

        machines = physical_abstract_machines + cloud_esxi_abstract_machines

        non_vcenter_lines = []
        vcenter_grouped_lines = []

        # Unlike the general SDD report, this report does not distinguish 'all vcenters machine' from
        # 'vcenter machine' with a dedicated wrapper line - both are flattened the same way.
        for machine_type, machine_type_grouped_machines in VmwareVsphereVcloudTechnology.group_by_machine_type(
            self,
            machines,
        ):
            machine_type_grouped_machines = list(machine_type_grouped_machines)
            if machine_type == 'non vcenter machine':
                non_vcenter_lines = self.get_machines_lines(machine_type_grouped_machines)
                continue

            for (
                vcenter_server_machine,
                vcenter_server_machine_grouped_machines,
            ) in VmwareVsphereVcloudTechnology.group_by_vcenter_machine(
                self,
                machine_type_grouped_machines,
            ):
                self.encountered_abstract_machines.add(vcenter_server_machine._id)
                vcenter_server_machine_grouped_machines = list(vcenter_server_machine_grouped_machines)
                machines_lines = self.get_machines_lines(vcenter_server_machine_grouped_machines)
                vcenter_grouped_lines.extend(machines_lines)

        return [
            *vcenter_grouped_lines,
            *non_vcenter_lines,
        ]

    def get_machines_lines(self, type_grouped_machines):
        """Get lines for machines which can be in datacenter, in cluster, physical or virtual.

        Args:
            type_grouped_machines (iterable): iterable with abstract machine objects

        Returns:
            list: list of lines (dictionaries with ReportFields)

        """
        lines = []

        datacenter_lines = {}
        type_grouped_machines = list(type_grouped_machines)
        for virtual_configuration, virtual_configuration_grouped_machines in group_by_virtual_configuration(
            type_grouped_machines,
        ):
            virtual_configuration_grouped_machines = list(virtual_configuration_grouped_machines)

            if not virtual_configuration:
                partitioning_technologies_lines = self.get_partitioning_technologies_lines(
                    virtual_configuration_grouped_machines,
                )
                lines.extend(partitioning_technologies_lines)

            # virtual configuration has Has relation with Software Component, which is only the case for vmware machines.
            # Therefore if such virtual configuration exists, it means that this is a vmware machine.
            # TODO: more correct way of defining vmware machine is through vmware configuration,
            # check if this needs to be implemented
            else:
                generic_virtualization_machines_lines = (
                    GenericMachineTechnology.get_generic_virtualization_machines_lines(
                        self,
                        virtual_configuration_grouped_machines,
                        virtual_configuration,
                    )
                )
                cluster_name = virtual_configuration.cluster_name
                if generic_virtualization_machines_lines:
                    if cluster_name:
                        cluster_line = VmwareVsphereVcloudTechnology.get_cluster_line(
                            self,
                            cluster_name,
                            virtual_configuration_grouped_machines,
                            virtual_configuration,
                        )
                        cluster_line['children'].extend(generic_virtualization_machines_lines)
                        lines.append(cluster_line)
                    else:
                        lines.extend(generic_virtualization_machines_lines)
                    continue

                (
                    _,
                    _,
                    cluster_name,
                ) = VmwareVsphereVcloudTechnology._append_vmware_hierarchy_lines_microsoft(
                    self,
                    type_grouped_machines,
                    virtual_configuration,
                    virtual_configuration_grouped_machines,
                    datacenter_lines,
                    lines,
                )

                hyper_v_machines_and_hosts_lines, _ = self.get_hyper_v_machines_and_hosts_lines(
                    virtual_configuration,
                    virtual_configuration_grouped_machines,
                )

                if hyper_v_machines_and_hosts_lines:
                    if cluster_name:
                        cluster_line = VmwareVsphereVcloudTechnology.get_cluster_line(
                            self,
                            cluster_name,
                            virtual_configuration_grouped_machines,
                            virtual_configuration,
                        )
                        cluster_line['children'].extend(hyper_v_machines_and_hosts_lines)
                        lines.append(cluster_line)
                    else:
                        lines.extend(hyper_v_machines_and_hosts_lines)

        return lines

    # VMware machines
    def get_vmware_machines_and_hosts_lines(self, virtual_configuration, vmware_host_machines):
        """Get lines for vmware host machines (which are esxi machines) and vmware machines.

        Args:
            virtual_configuration (class): virtual configuration object
            vmware_host_machines (iterable): iterable with vmware host machines

        Returns:
            list: list of lines (dictionaries with ReportFields)
            bool: whether SQL Server content was found in this virtual configuration group

        """
        return VmwareVsphereVcloudTechnology.get_vmware_machines_and_hosts_lines(
            self,
            virtual_configuration,
            vmware_host_machines,
        )

    # Hyper-V
    def get_hyper_v_machines_and_hosts_lines(self, virtual_configuration, hyper_v_host_machines):
        """Get lines for Hyper-V host machines and Hyper-V machines.

        Args:
            virtual_configuration (class): virtual configuration object
            hyper_v_host_machines (iterable): iterable with Hyper-V host machines

        Returns:
            list: list of lines (dictionaries with ReportFields)
            bool: whether SQL Server content was found in this virtual configuration group
        """
        hyper_v_host_machines = [
            machine
            for machine in hyper_v_host_machines
            if len(db.get_related(machine, paths.ConsolidatedAbstractMachine.to_hyperv_config_from_host)) > 0
        ]

        cluster_cores_data = (
            BaseTechnology.get_metric_function_data(get_cluster_total_cores, hyper_v_host_machines)
            if virtual_configuration.cluster_name is not None
            else {'value': None, 'conflicted': False, 'default': False}
        )
        number_of_hosts_in_cluster = (
            len(hyper_v_host_machines) if virtual_configuration.cluster_name is not None else None
        )

        hyper_v_host_machine_lines = []
        all_hyper_v_host_machine_lines = []
        for hyper_v_host_machine in hyper_v_host_machines:
            self.encountered_abstract_machines.add(hyper_v_host_machine._id)
            hyper_v_host_machine_line = self.get_hyper_v_host_machine_line(
                hyper_v_host_machine,
                cluster_cores_data,
                number_of_hosts_in_cluster,
            )

            # if Hyper-V machine lines were found for this Hyper-V infrastructure or if the host alone has
            # database or middleware on it
            if SddReportUtils.is_windows_sheet(self) or len(hyper_v_host_machine_line['children']) > 1:
                hyper_v_host_machine_lines.append(hyper_v_host_machine_line)
            all_hyper_v_host_machine_lines.append(hyper_v_host_machine_line)

        has_sql_server_content = any(len(line['children']) > 1 for line in all_hyper_v_host_machine_lines)

        return hyper_v_host_machine_lines, has_sql_server_content

    def get_hyper_v_host_machine_line(
        self,
        hyper_v_machine,
        cluster_cores_data=None,
        number_of_hosts_in_cluster=None,
    ):
        """Get report line for Hyper-V host machine.

        Args:
            hyper_v_machine (class): abstract machine object which is Hyper-V host machine
            cluster_cores_data (dict): pre-computed cluster total cores metric data
            number_of_hosts_in_cluster (int | None): number of hosts in cluster, or None if not in a cluster

        Returns:
            dict: dictionary with ReportFields
        """
        if cluster_cores_data is None:
            cluster_cores_data = {'value': None, 'conflicted': False, 'default': False}

        operating_system = get_operating_system(hyper_v_machine)
        sheet_related_lines = self.get_sheet_related_lines(hyper_v_machine, operating_system)

        # get Windows VMs hosted on this machine
        vms = db.get_related(
            hyper_v_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_hyperv_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__in': ['windows']},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_hyperv_config,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
                paths.ConsolidatedAbstractMachine.to_zone_config,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_lpar_config,
                paths.ConsolidatedAbstractMachine.to_cloud_config,
                paths.ConsolidatedAbstractMachine.to_tag,
            ],
        )

        other_vms = db.get_related(
            hyper_v_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_hyperv_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__ne': 'windows'},
        )

        for vm in other_vms:
            self.encountered_abstract_machines.add(vm._id)

        host_has_datacenter_vm = False

        sql_editions = []
        for vm in vms:
            for os in vm._related[paths.ConsolidatedAbstractMachine.to_software_component]:
                if os.edition and 'datacenter' in os.edition:
                    host_has_datacenter_vm = True
                    break

            # Collect SQL Server editions from all VMs on this host
            vm_sql_editions = get_sql_editions(vm)
            sql_editions.extend(vm_sql_editions)

        # ADD SQL SERVER EDITION DETECTION FOR THE HYPER-V HOST ITSELF
        # Check for SQL Server installed directly on the Hyper-V host machine
        host_sql_editions = get_sql_editions(hyper_v_machine)
        sql_editions.extend(host_sql_editions)

        cpu = first(hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
        physical_machine = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]

        warning = (
            ' | '.join(
                filter(
                    None,
                    [
                        MicrosoftReportWarning.DC_ON_HOST if host_has_datacenter_vm else None,
                        MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                        if SddReportUtils.shows_missing_windows_edition_warning(self)
                        and is_windows_edition_missing(operating_system)
                        else None,
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        get_physical_hardware_details_warning(physical_machine, cpu),
                    ],
                ),
            )
            or None
        )
        windows_sheet_lines = (
            formulas.host_windows_groups(
                BaseTechnology.get_metric_function_data(
                    get_number_of_windows_vms_on_hyper_v_host,
                    hyper_v_machine,
                    self.sheet_name,
                ),
            )
            if SddReportUtils.is_windows_sheet(self)
            else []
        )

        sql_server_sheet_lines = (
            formulas.host_sql_groups(
                BaseTechnology.get_metric_function_data(
                    get_number_of_vms_with_sql_server_on_hyper_v_host,
                    hyper_v_machine,
                ),
                sheet_related_lines,
            )
            if SddReportUtils.is_sql_server_sheet(self)
            else []
        )

        return {
            'data': [
                ReportField('Warnings', value=warning),
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', hyper_v_machine, 'hostname'),
                    ReportField(
                        'Machine Model',
                        physical_machine,
                        'manufacturer',
                        value=get_full_physical_machine_model_name(physical_machine),
                    ),
                    ReportField('Number of Processors', physical_machine, 'number_of_cpus'),
                    ReportField('Cores per CPU', cpu, 'number_of_cores'),
                    ReportField(
                        'Total Physical Cores',
                        **BaseTechnology.get_metric_function_data(
                            metric_functions.get_physical_machine_total_cores,
                            physical_machine,
                            cpu,
                        ),
                    ),
                    ReportField('Total Cluster Cores', **cluster_cores_data),
                ),
            ],
            'children': [
                *self.get_linetype_line(
                    LineType.PHYSICAL_MACHINE,
                    hyper_v_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Type', value=MACHINE_TYPE_MAP[hyper_v_machine]),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=get_full_operating_system_name(operating_system),
                        ),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_physical_machine_total_cores,
                                physical_machine,
                                cpu,
                            ),
                        ),
                        ReportField(
                            'Minimum number of licensable physical cores',
                            **get_minimum_number_of_licensable_physical_cores(
                                **BaseTechnology.get_metric_function_data(
                                    metric_functions.get_physical_machine_total_cores,
                                    physical_machine,
                                    cpu,
                                ),
                                sheet_name=self.sheet_name,
                                number_of_cpus=getattr(physical_machine, 'number_of_cpus', None),
                                product_type=get_product_type(operating_system, hyper_v_machine, self.sheet_name),
                            ),
                        ),
                        ReportField('Number of hosts in cluster', value=number_of_hosts_in_cluster),
                    ),
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=get_count_in_review(hyper_v_machine)),
                        ReportField('Last Successful Discovery', value=get_last_successful_discovery(hyper_v_machine)),
                        ReportField('AD OU', value=get_ad_ou(hyper_v_machine)),
                    ),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *self.get_metric_columns(hyper_v_machine._id),
                    *sheet_related_lines,
                ),
                *[self.get_hyper_v_machine_line(vm) for vm in vms if self.get_hyper_v_machine_line(vm) is not None],
            ],
        }

    def get_hyper_v_machine_line(self, hyper_v_machine):
        """Get report line for Hyper-V machine.

        Args:
            hyper_v_machine (class): abstract_machine object which is Hyper-V machine

        Returns:
            dict: dictionary with ReportFields
        """
        self.encountered_abstract_machines.add(hyper_v_machine._id)
        if self.sheet_name == SheetName.WINDOWS and self._is_win_client(hyper_v_machine):
            return None
        machine_completeness = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = get_operating_system(hyper_v_machine)

        sheet_related_lines = self.get_sheet_related_lines(hyper_v_machine, operating_system)
        if self.sheet_name in (SheetName.SQL_SERVER, SheetName.WINDOWS_CLIENT) and not sheet_related_lines:
            return None

        any_unknown_sql_edition = has_unknown_sql_edition(hyper_v_machine)

        warning = (
            ' | '.join(
                filter(
                    None,
                    [
                        MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                        if SddReportUtils.shows_missing_windows_edition_warning(self)
                        and is_windows_edition_missing(operating_system)
                        else None,
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        MicrosoftReportWarning.DC_ON_VM
                        if get_product_type(operating_system, hyper_v_machine, self.sheet_name) == 'WIN_SVR_DC'
                        else None,
                        MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                        if any_unknown_sql_edition and SddReportUtils.is_sql_server_sheet(self)
                        else None,
                        get_vcpu_details_warning(hyper_v_machine),
                    ],
                ),
            )
            or None
        )

        windows_sheet_lines = formulas.vm_windows_groups() if SddReportUtils.is_windows_sheet(self) else []
        sql_server_sheet_lines = (
            formulas.vm_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(self) else []
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', hyper_v_machine, get_machine_name_field(hyper_v_machine)),
                    ReportField('Machine Type', value=MACHINE_TYPE_MAP[hyper_v_machine]),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=get_full_operating_system_name(operating_system),
                    ),
                    ReportField('vCPUs', value=hyper_v_machine.number_of_logical_processors),
                    ReportField('Powerstate', hyper_v_machine, 'powerstate'),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField(
                        'Environment Designation',
                        value=environment_designation_virtual_l1_formula
                        if SddReportUtils.is_sql_server_sheet(self)
                        else BaseTechnology.join_model_field_values(machine_completeness, 'env') or 'Production',
                    ),
                ),
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=get_count_in_review(hyper_v_machine)),
                    ReportField('Last Successful Discovery', value=get_last_successful_discovery(hyper_v_machine)),
                    ReportField('AD OU', value=get_ad_ou(hyper_v_machine)),
                ),
            ],
            'children': [
                *self.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    hyper_v_machine,
                    ReportField('Warnings', value=warning),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *self.get_metric_columns(hyper_v_machine._id),
                    *sheet_related_lines,
                ),
            ],
        }

    # Other machines
    def get_partitioning_technologies_lines(self, machines):
        """Get lines for partitioning technologies such as KVM.

        #TODO
        Please note that there are functions for LDOM, OVM and Solaris machines, but they are not used right now.
        These functions are centralized in their respective technology type classes, and when needed, they can be called. As of now, the only tech that is used is KVM.

        Args:
            machines (iterable): iterable with abstract machine objects

        Returns:
            list: list of dictionaries with data and children keys with ReportFields and ReportGroups

        """
        lines = []
        for machine in machines:
            physical_machine_line = PhysicalMachineTechnology.get_physical_machine_line(self, machine)
            physical_machine_line, has_kvm_lines = OracleLinuxKvmTechnology.extend_physical_line_with_kvm(
                self,
                machine,
                physical_machine_line,
            )

            if not has_kvm_lines:
                physical_machine_line = PhysicalMachineTechnology.get_standalone_physical_machine_line(self, machine)

            # For SQL Server, Windows Client, and Middleware add physical machine line only if it has
            # sheet related lines. This is to avoid having only physical machine line in those sheets.
            sheet_related_lines = self.get_sheet_related_lines(machine)
            # physical_machine_line can be None here (e.g. WIN_CLIENT machine excluded from the Windows sheet)
            if isinstance(physical_machine_line, dict) and (
                SddReportUtils.is_windows_sheet(self)
                or (
                    (SddReportUtils.is_windows_client_sheet(self) or self.sheet_name in ['SQL Server', 'Middleware'])
                    and sheet_related_lines
                )
            ):
                lines.append(physical_machine_line)

        return lines

    def get_cloud_machine_lines(self):
        """Get lines for cloud machines.

        Returns:
            list: list of lines (dictionaries with ReportFields)

        """
        return CloudTechnology.get_cloud_machine_lines(self)

    def get_cloud_machine_line(self, machine):
        """Get report line for cloud machine (abstract machine with cloud configuration).

        Args:
            machine (class): abstract machine object

        Returns:
            dict: dictionary with ReportFields

        """
        return CloudTechnology._get_cloud_machine_line_microsoft(self, machine)

    def get_generic_virtualization_machine_line(self, machine):
        """Get report line for generic virtual machine and apply oracle classification partitioning metrics."""
        return GenericMachineTechnology.get_generic_virtualization_machine_line(self, machine)

    def get_licensable_product_line(self, licensable_product):
        """Get report line for licensable product.

        Args:
            licensable_product (class): software product object which covers other software product objects

        Returns:
            dict: dictionary with ReportFields

        """
        return {
            'data': [
                ReportGroup(
                    'Software Deployment & Usage Details',
                    ReportField(
                        'Product Type',
                        licensable_product,
                        'name',
                        value=get_name_for_product(licensable_product),
                    ),
                ),
            ],
        }

    # Metrics
    def get_metric_columns(self, key):
        """Get metric columns for given key (which is a grouper).

        Args:
            key (str): key to find quantification

        Returns:
            list: list of ReportGroup objects, which contain metric columns

        """
        return [
            ReportGroup(
                product_used,
                ReportField('Required # PROC', value=product[MetricCategory.PROC]),
                ReportField('Min # NUP Required', value=product[MetricCategory.NUP]),
                ReportField('Metric', value='PROC' if product[MetricCategory.PROC] else None),
            )
            for product_used, product in self.quantifications_by_key[key].items()
        ]

    def get_machine_scope(self, machine):
        return get_machine_scope(machine, self.sheet_name)

    def get_product_type(self, operating_system, machine):
        return get_product_type(operating_system, machine, self.sheet_name)

    def _is_win_client(self, machine):
        """Return True if this machine resolves to WIN_CLIENT product type."""
        operating_system = get_operating_system(machine)
        return get_product_type(operating_system, machine, SheetName.WINDOWS) == 'WIN_CLIENT'


# %%
def get_ms_pricing_sheet():
    headers = [
        ReportField(
            'Product (SA)',
            comment='Additional explanation goes here.',
        ),
        ReportField(
            'Price (1 Yr)',
            comment='Additional explanation goes here.',
        ),
    ]

    data = [
        [ReportField('Product (SA)', value='CIS DC 2-Core'), ReportField('Price (1 Yr)', value='')],
        [ReportField('Product (SA)', value='CIS Std 2-Core'), ReportField('Price (1 Yr)', value='')],
        [ReportField('Product (SA)', value='System Ctr DC 2-Core'), ReportField('Price (1 Yr)', value='')],
        [ReportField('Product (SA)', value='System Ctr Std 2-Core'), ReportField('Price (1 Yr)', value='')],
        [ReportField('Product (SA)', value='Win Svr DC 2-Core'), ReportField('Price (1 Yr)', value=167.72)],
        [ReportField('Product (SA)', value='Win Svr Std 2-Core'), ReportField('Price (1 Yr)', value=26.81)],
        [ReportField('Product (SA)', value='SQL Server EE'), ReportField('Price (1 Yr)', value='100')],
        [ReportField('Product (SA)', value='SQL Server STD'), ReportField('Price (1 Yr)', value='50')],
    ]

    return {'data': data, 'header': headers}


AZURE_AHB_HEADERS = [
    ReportField('Name'),
    ReportField('Offer Type'),
    ReportField('Type'),
    ReportField('Subscription Id'),
    ReportField('Subscription Name'),
    ReportField('Resource Group'),
    ReportField('SKU Name'),
    ReportField('SKU Tier'),
    ReportField('vCore'),
    ReportField('Additional Info'),
    ReportField('License Type'),
    ReportField('STD AHB Cores'),
    ReportField('ENT AHB Cores'),
    ReportField('Convert to STD Cores'),
    ReportField('Convert to ENT Cores'),
    ReportField('SKU'),
    ReportField('Kind'),
    ReportField('Properties'),
    ReportField('Hybrid Benefit'),
]


def _parse_azure_ahb_sku_json(sku_json):
    """Parse sku JSON string into a dict."""
    if not sku_json:
        return {}
    try:
        parsed = json.loads(sku_json.replace('""', '"'))
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, AttributeError):
        pass
    return {}


def _parse_azure_ahb_sku_name(sku_json):
    """Extract SKU name from sku JSON string."""
    sku = _parse_azure_ahb_sku_json(sku_json)
    if sku:
        return sku.get('name')
    return sku_json


def _parse_azure_ahb_sku_tier(sku_json):
    """Extract SKU tier from sku JSON string."""
    return _parse_azure_ahb_sku_json(sku_json).get('tier')


def _get_azure_ahb_resource_context(resource):
    """Get related Azure objects for a resource."""
    resource_properties = db.get_one_related(resource, paths.Resource.to_resource_properties)
    resource_group = db.get_one_related(resource, paths.Resource.to_resource_group)
    subscription = db.get_one_related(resource_group, paths.ResourceGroup.to_subscription)
    subscription_properties = db.get_one_related(
        subscription,
        paths.Subscription.to_subscription_properties,
    )
    return resource_properties, resource_group, subscription, subscription_properties


def _compute_azure_ahb_sql_paas_metrics(resource, resource_properties, subscription_properties):
    """Compute AHB metrics for a SQL PaaS resource."""
    offer_type = subscription_properties.offer_type if subscription_properties else None
    sku = resource_properties.sku if resource_properties else None
    kind = resource.kind
    license_type = resource_properties.license_type if resource_properties else None
    sku_name = _parse_azure_ahb_sku_name(sku)
    sku_tier = _parse_azure_ahb_sku_tier(sku)

    additional_info = computations.compute_additional_info(sku_name)
    vcore = computations.compute_vcore(kind, sku, additional_info)
    vcpu = vcore or None

    std_ahb_cores = computations.compute_sql_paas_std_ahb_cores(sku_tier, offer_type, vcpu, additional_info)
    ent_ahb_cores = computations.compute_sql_paas_ent_ahb_cores(sku_tier, offer_type, vcpu, additional_info)

    return {
        'sku_name': sku_name,
        'sku_tier': sku_tier,
        'vcore': vcore,
        'additional_info': additional_info,
        'license_type': license_type,
        'offer_type': offer_type,
        'std_ahb_cores': std_ahb_cores,
        'ent_ahb_cores': ent_ahb_cores,
        'hybrid_benefit': computations.compute_hybrid_benefit_sql(license_type, offer_type),
        'convert_to_std_cores': computations.compute_convert_to_std_cores(std_ahb_cores, ent_ahb_cores),
        'convert_to_ent_cores': computations.compute_convert_to_ent_cores(std_ahb_cores, ent_ahb_cores),
    }


def _build_azure_ahb_row(resource, resource_properties, resource_group, subscription, metrics):
    """Build a report row from resource data and computed metrics."""
    return [
        ReportField('Name', model=resource, value=resource.name),
        ReportField('Offer Type', value=metrics['offer_type']),
        ReportField('Type', value=resource.type),
        ReportField('Subscription Id', value=subscription.subscription_id if subscription else None),
        ReportField('Subscription Name', value=subscription.subscription_name if subscription else None),
        ReportField('Resource Group', value=resource_group.resource_group if resource_group else None),
        ReportField('SKU Name', value=metrics['sku_name']),
        ReportField('SKU Tier', value=metrics['sku_tier']),
        ReportField('vCore', value=metrics['vcore']),
        ReportField('Additional Info', value=metrics['additional_info']),
        ReportField('License Type', value=metrics['license_type']),
        ReportField('STD AHB Cores', value=metrics['std_ahb_cores']),
        ReportField('ENT AHB Cores', value=metrics['ent_ahb_cores']),
        ReportField('Convert to STD Cores', value=metrics['convert_to_std_cores']),
        ReportField('Convert to ENT Cores', value=metrics['convert_to_ent_cores']),
        ReportField('SKU', value=resource_properties.sku if resource_properties else None),
        ReportField('Kind', value=resource.kind),
        ReportField('Properties', value=resource_properties.properties if resource_properties else None),
        ReportField('Hybrid Benefit', value=metrics['hybrid_benefit']),
    ]


def get_azure_ahb_sheet():
    """Generate the Azure AHB sheet data for SQL PaaS resources only.

    Windows Server VMs and SQL VMs are reported in the main Windows/SQL Server sheets
    via the 'Azure Information' ReportGroup, since they are VM-related.
    SQL PaaS services are not related to VMs and are reported in this separate sheet.
    """
    data = []

    for resource in db.all(azure_exports.Resource):
        resource_type = (resource.type or '').lower()

        if 'microsoft.sql' not in resource_type or 'virtualmachine' in resource_type:
            continue

        resource_properties, resource_group, subscription, subscription_properties = _get_azure_ahb_resource_context(
            resource,
        )
        metrics = _compute_azure_ahb_sql_paas_metrics(resource, resource_properties, subscription_properties)
        data.append(_build_azure_ahb_row(resource, resource_properties, resource_group, subscription, metrics))

    return {'data': data, 'header': AZURE_AHB_HEADERS}


# %%
def generate_software_report():
    with ExcelReport('5_microsoft_software_deployment_details.xlsx', use_defaults=True) as report:
        report.add_cover_sheet(show_index=True)
        report.add_styled_nested_data_sheet(
            **MicrosoftSddReport(sheet_name=SheetName.WINDOWS).get_report(),
            show_branding=False,
            index_description='',
        )
        report.add_styled_nested_data_sheet(
            **MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet(),
            show_branding=False,
            index_description='',
        )
        report.add_styled_nested_data_sheet(
            **MicrosoftSddReport(sheet_name=SheetName.SQL_SERVER).get_sql_server_sheet(),
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **get_azure_ahb_sheet(),
            name='Azure SQL PaaS',
            show_branding=False,
            index_description='',
        )
        report.add_styled_data_sheet(
            **get_ms_pricing_sheet(),
            name='Pricing (Hide)',
            show_branding=False,
            index_description='',
        ).hide()


# %%
def run(*args):
    generate_software_report()
    return {'file~5_microsoft_software_deployment_details.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
