from collections import defaultdict
from functools import partial
from itertools import groupby
from operator import attrgetter

from first import first
from xlsxwriter.utility import xl_col_to_name
from zae_data_models import (
    infrastructure,
    licensing,
    products,
    provided,
    tag,
)
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    ReportWarning,
    SddReportUtils,
    get_full_physical_machine_model_name,
    group_by_virtual_configuration,
    key_attribute,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology
from identification.reporting_utils.technologies.cloud import CloudTechnology
from identification.reporting_utils.technologies.generic import GenericMachineTechnology
from identification.reporting_utils.technologies.ibm_lpar import IbmLparTechnology
from identification.reporting_utils.technologies.oracle_linux_kvm import OracleLinuxKvmTechnology
from identification.reporting_utils.technologies.ovm_sparc_solaris import OvmSparcSolarisTechnology
from identification.reporting_utils.technologies.ovm_x86 import OvmX86Technology
from identification.reporting_utils.technologies.physical_machine import PhysicalMachineTechnology
from identification.reporting_utils.technologies.unclassified import UnclassifiedMachineTechnology
from identification.reporting_utils.technologies.vmware_vsphere_vcloud import VmwareVsphereVcloudTechnology
from identification.utils import Virtualization, get_applied_tags_for_model, get_java_products
from inventory.licenses import License
from inventory.products import ProductName
from inventory.utils import get_machine_name_field
from licensing import exceptions, metric_functions
from licensing.conditionally_licensed_products import (
    CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS,
    get_product_conditional_yes,
)
from licensing.metrics import DEFAULT_METRIC_CATEGORY, METRICS, Metric, MetricCategory
from licensing.quantifiers import get_quantifier
from licensing.reports import violations
from shared import consolidated_paths as paths
from shared.business_units import join_business_units
from shared.report_formulas import Formula

# %%
INPUT = ['identification']
OUTPUT = ['file~5_software_deployment_details.xlsx']

MAX_PSET = 65_536


# %%
def get_column_index_for_product(product, column_indexes, metric_category=DEFAULT_METRIC_CATEGORY.value):
    """Get the column index of a product in the SDD.

    Args:
        product (products.SoftwareProduct): Instance of the product.
        column_indexes (dict): Mapping of column_keys to column indexes for the SDD sheet.
        metric_category (MetricCategory): Metric category of the product's column. Defaults to PROC.

    Returns:
        int: column index of the product in the SDD.

    """
    product_name = get_name_for_product(product)

    if not product_name:
        raise ValueError('No name for product found.')

    product_column = f'{product_name} Used'.title()

    if metric_category == MetricCategory.PROC.value:
        column_index = column_indexes[(product_column, 'Required # PROC')]
    elif metric_category == MetricCategory.NUP.value:
        column_index = column_indexes[(product_column, 'Min # NUP Required')]
    else:
        raise NotImplementedError(f'Unsupported metric category: {metric_category}')

    return column_index


# %%
def get_quantity_formula(sdd_sheet, product, column_indexes, metric_category, business_unit=None):
    """Get the excel formula for the quantity of a product from the SDD, optionally filtered by business unit.

    Args:
        sdd_sheet (CustomWorksheet): A CustomWorksheet instance for the SDD sheet to be referenced.
        product (products.SoftwareProduct): Instance of the product.
        column_indexes (dict): Mapping of column_keys to column indexes for the SDD sheet.
        metric_category (str): Metric category of the product's column.
        business_unit (str): Business unit to get the subtotal for.

    Returns:
        str: formula string for the quantity of the product.

    """
    start_row = sdd_sheet._start_row
    end_row = sdd_sheet._end_row
    column_offset = sdd_sheet._column_offset

    # Find the product's column reference
    column = xl_col_to_name(column_offset + get_column_index_for_product(product, column_indexes, metric_category))

    if business_unit:
        linetype_column_index = xl_col_to_name(column_offset + column_indexes[('Line Type',)])
        business_unit_column_index = xl_col_to_name(column_offset + column_indexes[('Business Unit',)])

        linetype_column_range = f'{linetype_column_index}{start_row}:{linetype_column_index}{end_row}'
        business_unit_column_range = f'{business_unit_column_index}{start_row}:{business_unit_column_index}{end_row}'

        # Find the Subtotal line row index of the matching business_unit
        row_index = f"""MIN(
            FILTER(
                ROW('{sdd_sheet.name}'!{linetype_column_range}),
                (
                    '{sdd_sheet.name}'!{linetype_column_range}="Subtotal"
                )*(
                    '{sdd_sheet.name}'!{business_unit_column_range}="{business_unit}"
                )
            )
        )"""

        return f"=INDEX('{sdd_sheet.name}'!{column}1:{column}{end_row},{row_index})"
    else:
        return f"='{sdd_sheet.name}'!{column}{start_row - 1}"


# %%
def get_oracle_products():
    """Get oracle products in desired order.

    Returns:
        list: list of oracle product names (strings) in desired order.

    """
    # First these specific packs...
    oracle_packs_in_order = [
        ProductName.ORACLE_EM_PACK_DIAGNOSTICS,
        ProductName.ORACLE_EM_PACK_TUNING,
        ProductName.ORACLE_EM_PACK_LIFECYCLE_MANAGEMENT,
        ProductName.ORACLE_EM_PACK_CONFIG_MANAGEMENT,
        ProductName.ORACLE_EM_PACK_CHANGE_MANAGEMENT,
        ProductName.ORACLE_EM_PACK_PROVISIONING,
        ProductName.ORACLE_EM_PACK_DATA_MASKING_SUBSETTING,
        ProductName.ORACLE_EM_PACK_TEST_DATA_MANAGEMENT,
        ProductName.ORACLE_EM_PACK_CLOUD_MANAGEMENT,
    ]
    # Then the other packs...
    oracle_packs_in_order.extend(
        [
            product
            for product in ProductName
            if product.name.startswith('ORACLE_EM_PACK') and product not in oracle_packs_in_order
        ],
    )

    return [
        *oracle_packs_in_order,
        # Finally all other Oracle products
        *[
            product
            for product in ProductName
            if (
                product.name.startswith('ORACLE_')
                and product not in oracle_packs_in_order
                and product not in [ProductName.ORACLE_SOLARIS, ProductName.ORACLE_VM_MANAGER]
            )
        ],
    ]


ORACLE_PRODUCTS = get_oracle_products()
DATABASE_EDITION_MAPPING = {
    'enterprise': License.DB_EE,
    'standard': License.DB_SE,
    'standard 1': License.DB_SE1,
    'standard 2': License.DB_SE2,
    'personal': License.DB_PE,
    'express': License.DB_XE,
}

# Products to exclude from middleware license lines.
# This can be extended if more need to be excluded for a project,
# remember to undo those changes if they should not always be excluded.
EXCLUDED_MIDDLEWARE_PRODUCTS = {
    ProductName.WAREHOUSE_BUILDER.value,
}

ORACLE_DATABASE_LICENSES = list(DATABASE_EDITION_MAPPING.values())
OTHER_LICENSES = [license for license in License if license not in ORACLE_DATABASE_LICENSES]


def get_full_cpu_model_name(cpu):
    """Get full cpu 'name' using manufacturer, family, and model fields.

    Args:
        cpu (class): cpu object.

    Returns:
        str: full model name.

    """
    if cpu:
        return ' '.join(
            attribute
            for attribute in [
                cpu.manufacturer,
                cpu.family,
                cpu.model,
            ]
            if attribute
        )


get_full_operating_system_name = BaseTechnology.get_full_operating_system_name
get_operating_system = BaseTechnology.get_operating_system


# Helper functions


def tags_have_conflicts(tags):
    """Return True if any Tags have the same key but different (conflicting) values.

    Args:
        tags (list[Tag]): Tag records to be checked for conflicts.

    Returns:
        bool: Value representing whether or not any tags have the same keys but different values.

    """
    return any(len({tag.value for tag in grouped_tags}) > 1 for _, grouped_tags in groupby(tags, key=attrgetter('key')))


def get_column_name_for_product(product):
    """Get report's column header for a given product.

    Args:
        product (class): SoftwareProduct, RequiredLicense, License, or ProductName object.

    Returns:
        str: header name for a given product.

    """
    product_name = get_name_for_product(product)
    if product_name is None:
        return None

    return f'{product_name} Used'.title()


def get_name_for_product(product):
    """Get name of the product.

    Args:
        product (class): SoftwareProduct, RequiredLicense, License, or ProductName object.

    Raises:
        RuntimeError: raised when unknown product type is given.

    Returns:
        str | None: name of the product, or None if a non-Oracle ProductName is given.

    """
    if isinstance(product, ProductName):
        if product not in ORACLE_PRODUCTS:
            return None
        name = product.value
    elif isinstance(product, License):
        if product in DATABASE_EDITION_MAPPING.values():
            return product.edition
        name = product.name
    elif isinstance(product, products.SoftwareProduct | licensing.RequiredLicense):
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


def is_default_used(licensable_unit, metric):
    """Check if metric was calculated using default values.

    Args:
        licensable_unit (class): licensable unit object.
        metric (str): metric name.

    Returns:
        bool: True if 'Default' is found in metric errors indicating default values were used. Otherwise return False.

    """
    return getattr(licensable_unit, f'{metric}_default_used', False)


def get_core_factor_for_report(cpu):
    """Get core factor with additional information about fields conflicts and defaults used to calculate core factor.

    Args:
        cpu (class): cpu object.

    Returns:
        dict: dictionary with core factor value, information if any fields used to calculate core factor are in conflict
            and if any default values were used in core factor calculations.

    """
    if not cpu:
        return {'value': None, 'conflicted': False, 'default': False}

    try:
        core_factor, errors = metric_functions.get_oracle_cpu_core_factor(cpu)
    except exceptions.MissingDataError as error:
        return {'value': None, 'conflicted': error.conflict, 'default': False}

    return {'value': core_factor, 'conflicted': False, 'default': any('Default' in str(error) for error in errors)}


def get_unique_metric_columns(metrics_by_product):
    """Generate unique metric columns via the metric quantities provided in a dict generated within get_metric_columns.

    This mainly covers issues that might arise when trying to write to the same column twice, such as

    Args:
        metrics_by_product (dict): dictionary used to store the required licenses metric quantities and
        metric category name for a product used.

    Returns:
        list: list that contains the ReportGroups and nested ReportFields for each product_used
            with each element representing a different line in the SDD report.

    """
    lines = []
    report_field_mapping = {
        MetricCategory.NUP: 'Min # NUP Required',
        MetricCategory.PROC: 'Required # PROC',
    }

    for product_used, values in metrics_by_product.items():
        all_metric_quantities = {
            MetricCategory.NUP: set(),
            MetricCategory.PROC: set(),
        }
        metric_quantity_lines = []

        for metric_quantity in values['metric_quantities']:
            metric_quantity_lines.append(
                ReportField(report_field_mapping[metric_quantity['category']], value=metric_quantity['quantity']),
            )
            all_metric_quantities[metric_quantity['category']].add(metric_quantity['quantity'])

        for metric_category, metric_quantities in all_metric_quantities.items():
            if len(metric_quantities) > 1:
                raise ValueError(
                    f"Product '{product_used}' has conflicting metric quantities for {metric_category.value}",
                )

        lines.append(
            ReportGroup(
                product_used,
                *set(metric_quantity_lines),
                ReportField('Metric', value=values['chosen_metric']),
            ),
        )

    return lines


# %%
class SddReport(BaseTechnology, SddReportUtils):
    is_microsoft_variant = False
    """Create a comprehensive and hierarchical overview of all infrastructure and products."""

    def __init__(self, sheet_type, level=None, report=None):
        """Create an SDD report.

        Args:
            sheet_type: Indicate which of the three possible sheets to generate.
                The Complete sheet includes both middleware and database product lines,
                and the Database and Middleware sheets include only those specific products.
            level: When provided this should be one of the QuantificationLevel members.
                If RequiredLicenses are stored in the database those of the relevant level
                will be retrieved and shown at the used quantities.
            report: Indicate what type of ZAE report is requested, in case of 'infrastructure_overview'
                no database and middleware lines are included, in case of 'licensing' any unclassified
                machines without any products are excluded from the report.

        """
        self.report = report
        self.level = level
        self.sheet_type = sheet_type

        if self.report not in [None, 'licensing', 'infrastructure_overview']:
            raise NotImplementedError('The provided value for report is not supported')
        if self.sheet_type not in ['Complete', 'Database', 'Middleware']:
            raise ValueError('Unsupported value for sheet name')

        self.encountered_abstract_machines = set()
        self.quantifications_by_key = defaultdict(dict)
        self.include_business_unit = True
        self.business_units_getter = self.get_business_units
        self.business_unit_excluded_linetypes = {LineType.DATABASE_INSTANCE}

    def get_sheet_related_lines(self, machine, esxi_machine=None):
        """Get lines relevant for sheet.

        First check what is the sheet_type and if the machine
        has any software component of the type relevant for the requested sheet. If that is
        the case, then return relevant lines - database, middleware or both. If not, then return an
        empty list.

        Args:
            machine (class): abstract machine object.
            esxi_machine (class, optional): abstract machine object for the ESXi host this VM runs on.

        Returns:
            list: list of lines relevant for the sheet.

        """
        # The vcenter server machine does not have objects in _related
        try:
            fmw_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_fmw_completeness]
            licensable_products = machine._related[paths.ConsolidatedAbstractMachine.to_licensable_product]
            software_components = machine._related[paths.ConsolidatedAbstractMachine.to_software_component]
        except KeyError:
            fmw_completeness = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_fmw_completeness)
            licensable_products = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_licensable_product)
            software_components = db.get_related(machine, paths.ConsolidatedAbstractMachine.to_software_component)

        if self.sheet_type == 'Complete' and self.report != 'infrastructure_overview':
            db_instance_lines = self.get_db_instances_lines(machine, esxi_machine=esxi_machine)
            middleware_lines = self.get_middleware_products_lines(licensable_products, fmw_completeness)

            return [*db_instance_lines, *middleware_lines]

        elif self.sheet_type == 'Database' and any(
            software_component.type == SoftwareComponentType.DATABASE for software_component in software_components
        ):
            return self.get_db_instances_lines(machine, esxi_machine=esxi_machine)

        elif self.sheet_type == 'Middleware' and any(
            software_component.type
            not in [
                SoftwareComponentType.DATABASE,
                SoftwareComponentType.OPERATING_SYSTEM,
            ]
            for software_component in software_components
        ):
            return self.get_middleware_products_lines(licensable_products, fmw_completeness)
        else:
            return []

    def check_if_same_grouper_with_same_counts(self, product_required_licenses, required_license):
        return bool(
            any(
                [
                    product_required_licenses.edition != required_license.edition,
                    product_required_licenses.grouper != required_license.grouper,
                    product_required_licenses.level != required_license.level,
                    product_required_licenses.name != required_license.name,
                    product_required_licenses.publisher != required_license.publisher,
                    product_required_licenses.quantifier != required_license.quantifier,
                    product_required_licenses.quantity != required_license.quantity,
                ],
            ),
        )

    def prepare_quantifications(self):
        """Fill the quantifications_by_key attribute with RequiredLicenses for the given level.

        Separate RequiredLicenses are stored for quantifications at different levels, depending on
        which SDD report variant is being generated the correct RequiredLicenses need to be retrieved.

        The PROC and NUP quantities are also stored on separate RequiredLicenses for the same products,
        because the Licensable Unit Type where they apply can be different between the two types.

        All retrieved RequiredLicenses are grouped based on their grouper, for each grouper a dictionary
        with all used products is filled with the RequiredLicense for PROC and/or NUP.

        """
        if self.report != 'licensing':
            return None
        elif self.level is None:
            raise ValueError('Expected a level to be set for the licensing SddReport')

        required_licenses = db.filter_iter(licensing.RequiredLicense, level=self.level)
        for required_license in required_licenses:
            if not db.get_related_iter(
                required_license,
                paths.ConsolidatedRequiredLicense.to_consumption,
            ) and not db.get_related_iter(
                required_license,
                paths.ConsolidatedRequiredLicense.to_counterpart_consumption,
            ):
                continue

            product_used = get_column_name_for_product(required_license)
            if product_used:
                product_required_licenses = self.quantifications_by_key[required_license.grouper].setdefault(
                    product_used,
                    {
                        MetricCategory.NUP: None,
                        MetricCategory.PROC: None,
                    },
                )

                required_license_type = get_quantifier(required_license.quantifier).category

                if product_required_licenses[required_license_type] is not None:
                    if self.check_if_same_grouper_with_same_counts(
                        product_required_licenses[required_license_type],
                        required_license,
                    ):
                        continue
                    else:
                        raise ValueError(f'{product_used} {required_license_type.value} value is already assigned.')

                product_required_licenses[required_license_type] = required_license

    def get_report(self):
        """Main function which generates all relevant lines for the Software Deployment Details report.

        Returns:
            dict: dictionary with data, header and column groups required to generate the report.

        """
        self.prepare_quantifications()

        # Calculate these lines first, so their abstract_machines are added to self.encountered_abstract_machines
        defined_machines_infrastructures_lines = self.get_machines_with_defined_infrastructure_lines()

        lines = [
            *self.get_client_line(),
            *self.get_cloud_machine_lines(),
            *UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machines_lines(self),
            *defined_machines_infrastructures_lines,
            *UnclassifiedMachineTechnology.get_unclassified_machines_lines(self),
        ]

        # Show on every line the business units of the lines below it, so the subtotals can be calculated on them
        business_units_in_report = set()
        self.roll_up_business_units(lines, business_units_in_report)

        # Add subtotal lines after getting other lines
        # Only add subtotals if there is anything to show
        if lines and self.report != 'infrastructure_overview':
            lines = [
                *self.get_subtotal_lines(business_units_in_report),
                *lines,
            ]

        formulas = {
            'count_linetype': '=COUNTIFS(B{{start_row}}:B{{end_row}}, "{linetype}")',
            'sum_proc': '=SUMIFS({start}:{end}, OFFSET({start}:{end}, 0, 2), "=PROC")',
            'sum_nup': '=SUMIFS({start}:{end}, OFFSET({start}:{end}, 0, 1), "=NUP")',
        }

        # Keep only license columns for licenses for which there are known required licenses
        license_columns_to_keep = {
            product
            for quantifications_by_product in self.quantifications_by_key.values()
            for product in quantifications_by_product
        }

        header = [
            ReportField('Line Type', comment='Type of the infrastructure layer found on each line.'),
            ReportField('Business Unit', formula=Formula.COUNT_UNIQUE_NON_BLANK, auto_hide=True),
            ReportField('Warnings'),
            ReportField('Internal Warnings'),
            ReportField('Source', comment='Source files used as input for the analysis.'),
            ReportGroup(
                'Hardware Inventory Details',
                ReportField(
                    'All vCenters',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.ALL_VCENTERS),
                    comment='This column indicates if a line is part of the VMware environment or not.',
                ),
                ReportField(
                    'vCenter',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.VCENTER),
                    comment='Name of the vCenters found in the environment.',
                ),
                ReportField('vCenter Version', auto_hide=True),
                ReportField(
                    'Datacenter',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.DATACENTER),
                    comment='Name of the Datacenters found in the environment.',
                ),
                ReportField(
                    'Cluster',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.CLUSTER),
                    comment='Name of the Clusters found in the environment.',
                ),
                ReportField(
                    'Physical Machine',
                    formula=formulas['count_linetype'].format(linetype=LineType.PHYSICAL_SERVER),
                    comment='Name of the Physical servers/hosts found in the environment.',
                ),
                ReportField(
                    'Machine Model',
                    auto_hide=True,
                    comment=(
                        'Name of the manufacturer and the model for physical servers/hosts or the instance '
                        'type for cloud machines.'
                    ),
                ),
                ReportField(
                    'Number of Sockets',
                    auto_hide=True,
                    comment='Maximum number of processor slots (empty or occupied) available on a server.',
                ),
                ReportField(
                    'Number of Processors',
                    auto_hide=True,
                    comment='Number of processors installed on the server.',
                ),
                ReportField(
                    'CPU Model',
                    auto_hide=True,
                    comment='Name of the manufacturer and model of the CPU.',
                ),
                ReportField(
                    'CPU Speed',
                    auto_hide=True,
                    comment='Clock speed of the CPU (in MHz).',
                ),
                ReportField(
                    'Cores per CPU',
                    auto_hide=True,
                    comment='Number of physical cores available on a CPU.',
                ),
                ReportField(
                    'Threads per Core',
                    auto_hide=True,
                    comment='Number of logical cores available for a physical core on the CPU.',
                ),
                ReportField(
                    'CPU Pool',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=f'{LineType.CPU_POOL}*'),
                    comment='Name of the resource pool set on the physical machine.',
                ),
                ReportField(
                    'Active CPUs in Pool',
                    auto_hide=True,
                    comment=(
                        'Number of cores configured on a resource pool. The number of cores in the pool is the '
                        'maximum value that the virtual machines hosted there can use.'
                    ),
                ),
                ReportField(
                    'Virtual Machine L1',
                    formula=formulas['count_linetype'].format(linetype=LineType.VIRTUAL_SERVER_L1),
                    comment='Virtual machine name.',
                ),
                ReportField(
                    'Virtual Machine L2',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.VIRTUAL_SERVER_L2),
                    comment='Name of the virtual machine hosted on the Virtual Machine L1.',
                ),
                ReportField('Virtualization Technology', auto_hide=True),
                ReportField('Operating System', auto_hide=True),
                ReportField(
                    'Online Virtual CPUs',
                    auto_hide=True,
                    comment=(
                        'An online vCPU is a virtual CPU that is currently active and '
                        'available for the logical partition to execute workloads.'
                    ),
                ),
                ReportField(
                    'Entitled Capacity',
                    auto_hide=True,
                    comment=(
                        'Entitled Capacity is a term used in virtualization environments, '
                        'particularly in the context of IBM Power Systems and their Logical '
                        'Partitions (LPARs). It refers to the guaranteed minimum amount of processing '
                        'power allocated to a specific LPAR, measured in processing units or CPU cycles.'
                    ),
                ),
                ReportField(
                    'LPAR Type',
                    auto_hide=True,
                    comment=(
                        'LPAR Type refers to the specific classification or configuration of a Logical '
                        'Partition (LPAR) within a virtualization environment, particularly on IBM Power Systems. '
                        'The LPAR type determines how the partition will operate and what kind of resources and '
                        'capabilities it will have. Different LPAR types are designed to meet various workload '
                        'requirements and provide different levels of resource sharing, isolation, and management '
                        'capabilities.'
                    ),
                ),
                ReportField(
                    'LPAR Mode',
                    auto_hide=True,
                    comment=(
                        'LPAR Mode refers to the operational configuration or state of a Logical Partition (LPAR) '
                        'within a virtualized environment on IBM Power Systems. It defines how the LPAR interacts '
                        'with the underlying hardware and other partitions.'
                    ),
                ),
                ReportField(
                    'Assigned Threads',
                    auto_hide=True,
                    comment=(
                        'Assigned Threads refer to the number of hardware threads allocated to a Logical Partition '
                        '(LPAR) in a virtualized environment, particularly on IBM Power Systems. Each thread '
                        'represents a unit of execution within a CPU core, allowing for parallel processing.'
                    ),
                ),
                ReportField(
                    'Serial Number',
                    auto_hide=True,
                    comment=(
                        'The serial number of the directly associated Physical Machine. Please note that this is '
                        'only relevant for actual physical machines itself.'
                    ),
                ),  # ignore
                ReportField(
                    'Capped Cpus ncpu',
                    auto_hide=True,
                    comment=(
                        'Capped CPUs (nCPU) refer to the configuration where a logical domain (LDom) is restricted '
                        'to using a specific number of virtual CPUs (vCPUs), ensuring that it does not exceed this '
                        'limit even if additional CPU resources are available on the physical server.'
                    ),
                ),
                ReportField(
                    'LDOM Manager Version',
                    auto_hide=True,
                    comment=(
                        'LDOM Manager Version refers to the specific release or version of the Logical Domains (LDoms) '
                        'management software used in Oracle VM Server for SPARC. This software is responsible for '
                        'creating, managing, and monitoring logical domains on SPARC servers.'
                    ),
                ),
                ReportField(
                    'LDOM Max Cores',
                    auto_hide=True,
                    comment=(
                        'LDOM Max Cores refers to the maximum number of physical CPU cores that can be allocated to a '
                        'single Logical Domain (LDom) in Oracle VM Server for SPARC.'
                    ),
                ),
                ReportField(
                    'OVM vCPUs',
                    auto_hide=True,
                    comment=(
                        'OVM vCPUs (Oracle VM Virtual CPUs) refer to the virtual processors assigned to a virtual '
                        'machine (VM) in Oracle VM, a virtualization platform by Oracle.'
                    ),
                ),
                ReportField(
                    'OVM cpu affinity',
                    auto_hide=True,
                    comment=(
                        'OVM CPU affinity refers to a feature in Oracle VM that allows administrators to control '
                        'and manage the association between virtual CPUs (vCPUs) of virtual machines (VMs) and '
                        'physical CPU cores or threads on the host server.'
                    ),
                ),
                ReportField(
                    'HP vpar CPUs',
                    auto_hide=True,
                    comment=(
                        'HP vPar CPUs refer to the virtual processors allocated to a Virtual Partition (vPar) on '
                        'HP Integrity servers running HP-UX.'
                    ),
                ),
                ReportField(
                    'HP npar active',
                    auto_hide=True,
                    comment=(
                        'HP nPar CPUs refer to the physical CPU resources allocated to a hard partition (nPar) '
                        'on HP Integrity servers. nPars provide strict isolation of resources between partitions, '
                        'ensuring that each nPar operates independently of others on the same physical server.'
                    ),
                ),
                ReportField(
                    'Cloud vCPUs',
                    auto_hide=True,
                    comment=(
                        'Cloud vCPUs refer to virtual Central Processing Units (CPUs) that are allocated to virtual '
                        'machines (VMs) or instances within a cloud computing environment.'
                    ),
                ),
                ReportField(
                    'Server Manufacturer',
                    auto_hide=True,
                    comment='Hardware manufacturer of the physical server.',
                ),
            ),
            ReportGroup(
                'Hardware License Calculations',
                ReportField(
                    'Total Cores',
                    auto_hide=True,
                    comment='Total number of licensable cores for each line type.',
                ),
                ReportField(
                    'Core Factor',
                    auto_hide=True,
                    comment=(
                        'The Oracle core factor is a specific multiplier used by Oracle Corporation to adjust the '
                        'count of physical CPU cores in a server when calculating software licensing costs for '
                        'certain Oracle products.'
                    ),
                ),
                ReportField(
                    'Oracle Processors',
                    comment=(
                        'Oracle processors refer to the physical CPUs in a server that are used to run Oracle '
                        'software products.'
                    ),
                ),
                ReportField(
                    'Oracle Standard Edition Processors',
                    comment=(
                        'Oracle Standard Edition Processors refer to the sockets used for licensing Oracle '
                        'Database Standard Edition (SE).'
                    ),
                ),
            ),
            ReportGroup(
                'Oracle Software Components',
                ReportField('Database'),
                ReportField('Middleware'),
                ReportField('DB and MW'),
                ReportField('Java'),
                excluded=self.report in [None, 'licensing'],
            ),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField('Product Type', comment='Name of the Oracle Software installed.'),
                ReportField(
                    'Component',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.COMPONENT),
                    excluded=self.sheet_type == 'Database',
                    comment='Name of the Component found in use that triggers usage.',
                ),
                ReportField(
                    'Instance Name',
                    auto_hide=True,
                    formula=formulas['count_linetype'].format(linetype=LineType.DATABASE_INSTANCE),
                    comment='Name of the database instance found installed on the infrastructure.',
                ),
                ReportField(
                    'Version',
                    auto_hide=True,
                    comment='Version of the Oracle software installed on the infrastructure.',
                ),
                ReportField('Instance Reliability', auto_hide=True),
                ReportField(
                    '# DB Users',
                    auto_hide=True,
                    excluded=self.sheet_type == 'Middleware',
                    comment='Number of the users found in the collected data of the database instance.',
                ),
                ReportField(
                    'Restricted Use',
                    auto_hide=True,
                    comment=(
                        'A restricted use database instance is an Oracle database instance that is limited to '
                        'specific functions or applications as defined by the licensing agreement.'
                    ),
                ),
                ReportField(
                    'DR Related Instances',
                    auto_hide=True,
                    comment='Instances that are related through DR.',
                    excluded=self.sheet_type == 'Middleware',
                ),
                ReportField(
                    'RAC Related Instances',
                    auto_hide=True,
                    comment='Instances that are related through RAC.',
                    excluded=self.sheet_type == 'Middleware',
                ),
                ReportField(
                    'Oem Repository',
                    auto_hide=True,
                    comment='Instances that were found as possible OEM Repository.',
                ),
                *[
                    ReportField(
                        get_column_name_for_product(product),
                        auto_hide=True,
                        formula=Formula.COUNT_YES,
                        excluded=self.sheet_type == 'Middleware',
                    )
                    for product in ORACLE_PRODUCTS
                ],
                excluded=self.report == 'infrastructure_overview',
            ),
            ReportGroup(
                'Non System Data',
                ReportField(
                    'Application',
                    auto_hide=True,
                    excluded=self.report == 'infrastructure_overview',
                    comment='Name of the application making use of the Oracle program.',
                ),
                ReportField(
                    'Metric',
                    auto_hide=True,
                    excluded=self.report == 'infrastructure_overview',
                    comment='Metric used to measure the product.',
                ),
                ReportField(
                    'Environment Designation',
                    excluded=self.report == 'infrastructure_overview',
                    comment='Purpose of the Oracle program (prod/test/dev/DR).',
                ),
                ReportField(
                    'Tags',
                    auto_hide=True,
                    comment=(
                        'This column categorizes and organizes data by associating it with specific '
                        'business units, cost centers, or other relevant structures within the company.'
                    ),
                ),
            ),
            *[
                ReportGroup(
                    get_column_name_for_product(product),
                    ReportField('Required # PROC', formula=formulas['sum_proc']),
                    ReportField('Min # NUP Required', formula=formulas['sum_nup']),
                    ReportField('Metric'),
                    excluded=self.should_exclude_product_columns(product, license_columns_to_keep),
                )
                for product in [
                    *ORACLE_DATABASE_LICENSES,
                    *ORACLE_PRODUCTS,
                    *OTHER_LICENSES,
                ]
            ],
        ]

        column_groups = [
            (('Source',), ('Source',)),
            (('Hardware Inventory Details', 'Online Virtual CPUs'), ('Hardware Inventory Details', 'Cloud vCPUs')),
        ]
        if self.report != 'infrastructure_overview':
            license_columns = [
                get_column_name_for_product(product)
                for product in [
                    *ORACLE_DATABASE_LICENSES,
                    *ORACLE_PRODUCTS,
                    *OTHER_LICENSES,
                ]
                if not self.should_exclude_product_columns(product, license_columns_to_keep)
            ]
            if license_columns:
                column_groups.append(
                    (
                        (license_columns[0], 'Required # PROC'),
                        (license_columns[-1], 'Metric'),
                    ),
                )

        return {
            'data': lines,
            'header': header,
            'column_groups': column_groups,
        }

    def should_exclude_product_columns(self, product, license_columns_to_keep):
        return (
            self.report == 'infrastructure_overview'
            or (self.sheet_type == 'Database' and product in OTHER_LICENSES)
            or (self.sheet_type == 'Middleware' and product not in OTHER_LICENSES)
            or get_column_name_for_product(product) not in license_columns_to_keep
        )

    def get_subtotal_lines(self, business_units_in_report=()):
        """Get subtotal lines for the report.

        Args:
            business_units_in_report: Business unit texts shown on the lines of the report, these can combine
                multiple business units (e.g. 'A, B') and get their own subtotal.

        Returns:
            list: list of lines (dictionaries with ReportFields)

        """
        # TODO: Get only relevant business units in the report.
        business_units_tags = db.filter_iter(tag.ConsolidatedTag, key='business_unit')
        business_units = {tag.value for tag in business_units_tags} | set(business_units_in_report)

        # No need for subtotal lines if there are none
        if not business_units:
            return []

        # Subtotals for data without a business unit
        business_units.add('')

        return [{'data': self.get_subtotal_line(business_unit)} for business_unit in business_units]

    def get_subtotal_line(self, business_unit: str) -> list[ReportGroup | ReportField]:
        """Get subtotal line for the report for a given business_unit.

        Args:
            business_unit: Business unit for which to calculate subtotals.

        Returns:
            A single row with formulas in various columns to calculate subtotals for the specified business unit.

        """
        formulas = {
            'count_linetype_bu': (
                '=COUNTIFS(B{{start_row}}:B{{end_row}}, "{linetype}", C{{start_row}}:C{{end_row}}, "{business_unit}")'
            ),
            'sum_proc_bu': (
                '=SUMIFS({{start}}:{{end}}, OFFSET({{start}}:{{end}}, 0, 2), "=PROC", C{{start_row}}:C{{end_row}}, '
                '"{business_unit}")'
            ),
            'sum_nup_bu': (
                '=SUMIFS({{start}}:{{end}}, OFFSET({{start}}:{{end}}, 0, 1), "=NUP", C{{start_row}}:C{{end_row}}, '
                '"{business_unit}")'
            ),
            # The following formula counts values in the column the formulas itself is written in
            # To prevent circular references the rows with formulas (i.e. with Line Type value Subtotal) are excluded
            'count_yes_bu': (
                '=COUNTIFS(B{{start_row}}:B{{end_row}}, "<>Subtotal",{{start}}:{{end}}, "Yes", '
                'C{{start_row}}:C{{end_row}}, "{business_unit}")'
            ),
        }
        line = [
            ReportField('Line Type', value=LineType.SUBTOTAL),
            ReportField('Business Unit', value=business_unit),
            ReportGroup(
                'Hardware Inventory Details',
                ReportField(
                    'All vCenters',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.ALL_VCENTERS,
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'vCenter',
                    value=formulas['count_linetype_bu'].format(linetype=LineType.VCENTER, business_unit=business_unit),
                ),
                ReportField(
                    'Datacenter',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.DATACENTER,
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'Cluster',
                    value=formulas['count_linetype_bu'].format(linetype=LineType.CLUSTER, business_unit=business_unit),
                ),
                ReportField(
                    'Physical Machine',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.PHYSICAL_SERVER,
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'CPU Pool',
                    value=formulas['count_linetype_bu'].format(
                        linetype=f'{LineType.CPU_POOL}*',
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'Virtual Machine L1',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.VIRTUAL_SERVER_L1,
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'Virtual Machine L2',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.VIRTUAL_SERVER_L2,
                        business_unit=business_unit,
                    ),
                ),
            ),
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField(
                    'Component',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.COMPONENT,
                        business_unit=business_unit,
                    ),
                ),
                ReportField(
                    'Instance Name',
                    value=formulas['count_linetype_bu'].format(
                        linetype=LineType.DATABASE_INSTANCE,
                        business_unit=business_unit,
                    ),
                ),
                *[
                    ReportField(
                        get_column_name_for_product(product),
                        value=formulas['count_yes_bu'].format(business_unit=business_unit),
                        excluded=self.sheet_type == 'Middleware',
                    )
                    for product in ORACLE_PRODUCTS
                ],
                excluded=self.report == 'infrastructure_overview',
            ),
            *[
                ReportGroup(
                    get_column_name_for_product(product),
                    ReportField('Required # PROC', value=formulas['sum_proc_bu'].format(business_unit=business_unit)),
                    ReportField(
                        'Min # NUP Required',
                        value=formulas['sum_nup_bu'].format(business_unit=business_unit),
                    ),
                )
                for product in [
                    *ORACLE_DATABASE_LICENSES,
                    *ORACLE_PRODUCTS,
                    *OTHER_LICENSES,
                ]
            ],
        ]
        return line

    def get_machines_with_defined_infrastructure_lines(self):
        """Get lines for machines with known/defined infrastructure.

        This includes vmware with or without vcenter, physical machine related infrastructure, etc.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        physical_abstract_machines = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            **{paths.ConsolidatedAbstractMachine.to_physical_machine: True},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cloud_config,
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_generic_config,
                paths.ConsolidatedAbstractMachine.to_generic_config_from_host,
                paths.ConsolidatedAbstractMachine.to_hyperv_config,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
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
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component,
                paths.ConsolidatedAbstractMachine.to_zone_config,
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
        all_vcenters_lines = []
        vcenter_lines = []

        any_licensable_products_on_vcenter = False

        for machine_type, machine_type_grouped_machines in VmwareVsphereVcloudTechnology.group_by_machine_type(
            self,
            machines,
        ):
            machine_type_grouped_machines = list(machine_type_grouped_machines)
            if machine_type == 'non vcenter machine':
                non_vcenter_lines, _ = self.get_machines_lines(machine_type_grouped_machines, machine_type)
                continue
            elif machine_type == 'all vcenters machine':
                all_vcenter_line = VmwareVsphereVcloudTechnology.get_all_vcenters_line(
                    self,
                    machine_type_grouped_machines,
                )
                all_vcenters_lines.append(all_vcenter_line)

            for (
                vcenter_server_machine,
                vcenter_server_machine_grouped_machines,
            ) in VmwareVsphereVcloudTechnology.group_by_vcenter_machine(
                self,
                machine_type_grouped_machines,
            ):
                self.encountered_abstract_machines.add(vcenter_server_machine._id)
                vcenter_server_machine_grouped_machines = list(vcenter_server_machine_grouped_machines)
                machines_lines, licensable_products_found = self.get_machines_lines(
                    vcenter_server_machine_grouped_machines,
                    machine_type,
                )

                if licensable_products_found:
                    any_licensable_products_on_vcenter = True

                vcenter_line = VmwareVsphereVcloudTechnology.get_vcenter_line(
                    self,
                    vcenter_server_machine,
                    vcenter_server_machine_grouped_machines,
                )
                vcenter_line['children'].extend(machines_lines)

                if machine_type == 'all vcenters machine':
                    all_vcenter_line['children'].append(vcenter_line)
                elif machine_type == 'vcenter machine' and vcenter_line:
                    vcenter_lines.append(vcenter_line)

        # all vcenter line/vcenter_lines has to be removed if all_vcenter_lines/vcenter_lines entry does
        # not contain children with databases/products
        if self.sheet_type != 'Complete' and not any_licensable_products_on_vcenter:
            if all_vcenters_lines:
                all_vcenters_lines.pop()
            elif vcenter_lines:
                vcenter_lines = []

        return [
            *vcenter_lines,
            *non_vcenter_lines,
            *all_vcenters_lines,
        ]

    def get_client_line(self):
        """Get line for client.

        Returns:
            list: list of line (dictionary with ReportFields).

        """
        metric_columns = self.get_metric_columns('client')
        if not metric_columns:
            return []

        return [
            {
                'data': [
                    ReportField('Line Type', value=LineType.CLIENT),
                    *metric_columns,
                ],
            },
        ]

    def get_machines_lines(self, type_grouped_machines, machine_type):
        """Get lines for machines which can be in datacenter, in cluster, physical or virtual.

        Args:
            type_grouped_machines (iterable): iterable with abstract machine objects.
            machine_type (string): string definition of machine type for group.

        Returns:
            list: list of lines (dictionaries with ReportFields).
            bool: whether licensable software was found

        """
        lines = []
        licensable_products_found = False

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
                    has_licensable_product,
                    cluster_name,
                ) = VmwareVsphereVcloudTechnology._append_vmware_hierarchy_lines_software(
                    self,
                    type_grouped_machines,
                    virtual_configuration,
                    virtual_configuration_grouped_machines,
                    machine_type,
                    datacenter_lines,
                    lines,
                )

                if has_licensable_product:
                    licensable_products_found = True

                hyper_v_machines_and_hosts_lines = self.get_hyper_v_machines_and_hosts_lines(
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

        return lines, licensable_products_found

    # Hyper-V
    def get_hyper_v_machines_and_hosts_lines(self, virtual_configuration, hyper_v_host_machines):
        """Get lines for Hyper-V host machines and Hyper-V machines.

        Args:
            virtual_configuration (class): virtual configuration object.
            hyper_v_host_machines (iterable): iterable with Hyper-V host machines.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        hyper_v_host_machines = [
            machine
            for machine in hyper_v_host_machines
            if len(db.get_related(machine, paths.ConsolidatedAbstractMachine.to_hyperv_config_from_host)) > 0
        ]

        hyper_v_machines = db.get_related_iter(
            virtual_configuration,
            paths.ConsolidatedVirtualConfiguration.to_abstract_machine,
            **{paths.ConsolidatedAbstractMachine.to_hyperv_config: True},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
            ],
        )

        hyper_v_machine_lines = []
        for hyper_v_machine in hyper_v_machines:
            self.encountered_abstract_machines.add(hyper_v_machine._id)
            hyper_v_machine_line = self.get_hyper_v_machine_line(hyper_v_machine)

            if hyper_v_machine_line:
                hyper_v_machine_lines.append(hyper_v_machine_line)

        hyper_v_host_machine_lines = []
        for hyper_v_host_machine in hyper_v_host_machines:
            self.encountered_abstract_machines.add(hyper_v_host_machine._id)
            hyper_v_host_machine_line = self.get_hyper_v_host_machine_line(hyper_v_host_machine)

            # if Hyper-V machine lines were found for this Hyper-V infrastructure or if the host alone has
            # database or middleware on it
            if self.sheet_type == 'Complete' or hyper_v_machine_lines or len(hyper_v_host_machine_line['children']) > 1:
                hyper_v_host_machine_lines.append(hyper_v_host_machine_line)

        self.add_hosted_business_units(hyper_v_host_machine_lines, hyper_v_machine_lines)

        return [*hyper_v_host_machine_lines, *hyper_v_machine_lines]

    def get_hyper_v_host_machine_line(self, hyper_v_machine):
        """Get report line for Hyper-V host machine.

        Args:
            hyper_v_machine (class): abstract machine object which is Hyper-V host machine.

        Returns:
            dict: dictionary with ReportFields.

        """
        sheet_related_lines = self.get_sheet_related_lines(hyper_v_machine)
        is_oakcli_on_machine = bool(
            db.get_related_iter(hyper_v_machine, paths.ConsolidatedAbstractMachine.to_oakcli_validate),
        )
        machine_completeness = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        fmw_completeness = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_fmw_completeness]
        operating_system = BaseTechnology.get_operating_system(hyper_v_machine)
        tags = get_applied_tags_for_model(hyper_v_machine)

        cpu = first(hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
        physical_machine = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
        cpu_configurations = db.get_related_iter(cpu, paths.ConsolidatedCpu.to_cpu_configuration) if cpu else []

        internal_warning = f'{ReportWarning.ODA_SETUP if is_oakcli_on_machine else ""} {ReportWarning.COD if cpu_configurations else ""}'.strip()

        return {
            'data': [
                ReportField('Internal Warnings', value=internal_warning),
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Physical Machine', hyper_v_machine, 'hostname'),
                    ReportField(
                        'Machine Model',
                        physical_machine,
                        'manufacturer',
                        value=get_full_physical_machine_model_name(physical_machine),
                    ),
                    ReportField('Number of Sockets', physical_machine, 'number_of_sockets'),
                    ReportField('Number of Processors', physical_machine, 'number_of_cpus'),
                    ReportField('CPU Model', cpu, 'model', value=get_full_cpu_model_name(cpu)),
                    ReportField('CPU Speed', cpu, 'speed'),
                    ReportField('Cores per CPU', cpu, 'number_of_cores'),
                    ReportField('Threads per Core', cpu, 'threads_per_core'),
                    ReportField('Serial Number', physical_machine, 'serial_number'),
                    ReportField('Server Manufacturer', physical_machine, 'manufacturer'),
                ),
            ],
            'children': [
                *self.get_linetype_line(
                    LineType.PHYSICAL_SERVER,
                    hyper_v_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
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
                        ReportField('Core Factor', **get_core_factor_for_report(cpu)),
                        # esxi machine is a physical host, therefore directly related LU and physical_machine_host metric can be used
                        # (for standalone vmware infrastructure this is equivalent to standalone_vmware_host metric calculated on vmware machine)
                        *self.get_oracle_processors_fields(hyper_v_machine, Metric.PHYSICAL_MACHINE_HOST.name),
                    ),
                    ReportGroup(
                        'Non System Data',
                        ReportField(
                            'Environment Designation',
                            value=BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                        ReportField(
                            'Metric',
                            value=BaseTechnology.join_model_field_values(fmw_completeness, 'license_metric_applied'),
                        ),
                        ReportField(
                            'Tags',
                            value=render_tags_as_string(tags),
                            conflicted=tags_have_conflicts(tags),
                        ),
                    ),
                    *self.get_metric_columns(physical_machine._id),
                ),
                *sheet_related_lines,
            ],
        }

    def get_hyper_v_machine_line(self, hyper_v_machine):
        """Get report line for Hyper-V machine.

        Args:
            hyper_v_machine (class): abstract_machine object which is Hyper-V machine.

        Returns:
            dict: dictionary with ReportFields.

        """
        sheet_related_lines = self.get_sheet_related_lines(hyper_v_machine)
        if self.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        machine_completeness = hyper_v_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = BaseTechnology.get_operating_system(hyper_v_machine)
        tags = get_applied_tags_for_model(hyper_v_machine)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', hyper_v_machine, get_machine_name_field(hyper_v_machine)),
                    ReportField('Virtualization Technology', value=Virtualization.HYPER_V),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=get_full_operating_system_name(operating_system),
                    ),
                ),
            ],
            'children': [
                *self.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    hyper_v_machine,
                    ReportGroup(
                        'Non System Data',
                        ReportField(
                            'Environment Designation',
                            value=BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                        ReportField('Tags', value=render_tags_as_string(tags), conflicted=tags_have_conflicts(tags)),
                    ),
                    *self.get_metric_columns(hyper_v_machine._id),
                    *self.get_software_component_counts(hyper_v_machine),
                ),
                *sheet_related_lines,
            ],
        }

    # Other machines
    def get_partitioning_technologies_lines(self, machines):
        """Get lines for partitioning technologies such as lpar, ovm sparc (ldom), solaris zones, kvm and ovm x86.

        Args:
            machines (iterable): iterable with abstract machine objects.

        Returns:
            list: list of dictionaries with data and children keys with ReportFields and ReportGroups.

        """
        lines = []
        for lpar_physical_machine, lpar_grouped_machines in IbmLparTechnology.group_by_physical_machine(machines):
            lpar_grouped_machines = list(lpar_grouped_machines)

            if lpar_physical_machine:
                lines.extend(IbmLparTechnology.get_lpar_machines_lines(self, lpar_grouped_machines))

            else:
                machines_to_skip = []
                for machine in lpar_grouped_machines:
                    if machine in machines_to_skip:
                        continue

                    ldom_configuration = first(machine._related[paths.ConsolidatedAbstractMachine.to_ldom_config])
                    if ldom_configuration and ldom_configuration.name != 'primary':
                        # We're not interested in adding physical server lines that have an Ldom Configuration on them unless they are
                        # the primary LDOM.
                        # TODO: Note that this logic is left as it was before refactoring. However, it does not do what the comment above
                        # states. The physical server line will also be added if the ldom configuration does not exist - therefore ovm
                        # lines will also have physical machine line - it needs to be checked if that is actually desired.
                        continue

                    olkvm_cluster_line, machines_to_be_skipped = (
                        OracleLinuxKvmTechnology.get_olkvm_cluster_line_for_machine(
                            self,
                            machine,
                        )
                    )
                    if olkvm_cluster_line:
                        machines_to_skip.extend(machines_to_be_skipped)
                        # extend cluster line with physicals+virtuals
                        lines.append(olkvm_cluster_line)
                        continue

                    physical_server_line = PhysicalMachineTechnology.get_physical_server_line(self, machine)
                    ldom_machines_lines = OvmSparcSolarisTechnology.get_ldom_machines_lines(self, machine)
                    ovm_machines_lines = OvmX86Technology.get_ovm_machines_lines(self, machine)
                    kvm_machines_lines = OracleLinuxKvmTechnology.get_kvm_machines_lines(self, machine)
                    solaris_zone_machines_lines = OvmSparcSolarisTechnology.get_solaris_zone_machines_lines(
                        self,
                        machine,
                    )

                    if ldom_machines_lines or ovm_machines_lines or kvm_machines_lines or solaris_zone_machines_lines:
                        physical_server_line['children'].extend(
                            [
                                *ldom_machines_lines,
                                *ovm_machines_lines,
                                *kvm_machines_lines,
                                *solaris_zone_machines_lines,
                            ],
                        )

                    # For Database and Middleware add physical server line only if it either has sheet related lines
                    # or other machine lines. This is to avoid having only physical server line in those sheets.
                    if self.sheet_type == 'Complete' or (
                        self.sheet_type in ['Database', 'Middleware'] and len(physical_server_line['children']) > 1
                    ):
                        lines.append(physical_server_line)

        return lines

    def get_cloud_machine_lines(self):
        """Get lines for cloud machines.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        return CloudTechnology.get_cloud_machine_lines(self)

    def get_cloud_machine_line(self, machine):
        """Get report line for cloud machine (abstract machine with cloud configuration).

        Args:
            machine (class): abstract machine object.

        Returns:
            dict: dictionary with ReportFields.

        """
        return CloudTechnology.get_cloud_machine_line(self, machine)

    # Database instances
    def get_db_instances_lines(self, machine, esxi_machine=None):
        """Get lines for db instances.

        Args:
            machine (class): Machine with path to db instance.
            esxi_machine (class, optional): abstract machine object for the ESXi host this VM runs on.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        lines = []
        db_instances = machine._related[paths.ConsolidatedAbstractMachine.to_db_instance]
        for db_instance in db_instances:
            database_software_component_product_line = self.get_database_software_component_product_line(
                db_instance,
                machine,
            )
            database_software_component_product_line['children'] = []

            try:
                database = db.get_one_related(
                    db_instance,
                    paths.ConsolidatedDbInstance.to_database,
                    select_related=[
                        paths.ConsolidatedDatabase.to_pluggable_database,
                    ],
                )
                pluggable_databases = database._related[paths.ConsolidatedDatabase.to_pluggable_database]
            except ObjectDoesNotExist:
                database = None
                pluggable_databases = None

            if pluggable_databases:
                for pluggable_database in pluggable_databases:
                    if pluggable_database.name == 'pdb$seed':
                        continue

                    db_instance_line = self.get_db_instance_line(
                        pluggable_database,
                        db_instance,
                        machine,
                        is_pluggable=True,
                        esxi_machine=esxi_machine,
                    )
                    database_software_component_product_line['children'].extend(db_instance_line)

            else:
                db_instance_line = self.get_db_instance_line(database, db_instance, machine, esxi_machine=esxi_machine)
                database_software_component_product_line['children'].extend(db_instance_line)

            lines.append(database_software_component_product_line)

        return lines

    def get_database_software_component_product_line(self, db_instance, machine):
        """Get report line for for database software component product.

        Args:
            db_instance (class): db instance object.
            machine (class): abstract machine class.

        Returns:
            dict: dictionary with ReportFields.

        """
        database_software_component = db.get_one_related(
            db_instance,
            paths.ConsolidatedDbInstance.to_software_component,
            type=SoftwareComponentType.DATABASE,
        )
        software_product = first(
            db.get_related_iter(database_software_component, paths.ConsolidatedSoftwareComponent.to_product),
        )

        # Handle reporting when products are not yet available.
        if software_product:
            return {
                'data': [
                    ReportGroup(
                        'Software Deployment & Usage Details',
                        ReportField(
                            'Product Type',
                            software_product,
                            'edition',
                            value=getattr(DATABASE_EDITION_MAPPING.get(software_product.edition), 'name', None),
                        ),
                        ReportField('Version', database_software_component, 'version'),
                    ),
                ],
            }
        else:
            return {
                'data': [
                    ReportGroup(
                        'Software Deployment & Usage Details',
                        ReportField('Product Type', value=None),
                        ReportField('Version', database_software_component, 'version'),
                    ),
                ],
            }

    def get_db_instance_line(self, database, db_instance, machine, is_pluggable=False, esxi_machine=None):
        """Get report line for database (pluggable or not).

        Args:
            database (class): database object.
            db_instance (class): db instance object.
            machine (class): abstract machine object.
            is_pluggable (bool, optional): if True, database is pluggable. Defaults to False.
            esxi_machine (class, optional): ESXi host machine, if this DB instance is on a VMware VM.

        Returns:
            list: list with one dictionary with ReportFields.

        """
        rac_instances = db.get_related_iter(
            db_instance,
            paths.ConsolidatedDbInstance.to_rac_instances,
            _id__ne=db_instance._id,
            select_related=[
                paths.ConsolidatedDbInstance.to_gv_instances,
            ],
        )
        related_instances = set()
        for rac_instance in rac_instances:
            gv_instances = rac_instance._related[paths.ConsolidatedDbInstance.to_gv_instances]
            for gv_instance in gv_instances:
                # check if the gv_instance proving other RAC nodes also is proven by v_instance so we know it should have usage information
                if gv_instance.status and db.get_related_iter(gv_instance, paths.OracleDbGvInstance.to_v_instance):
                    related_instances.add(gv_instance.host_name + '/' + gv_instance.instance_name)

        software_products = self.get_software_products_from_database_infrastructure(
            database,
            db_instance,
            pluggable=is_pluggable,
        )
        db_completeness = db.get_related(db_instance, paths.ConsolidatedAbstractMachine.to_db_completeness)
        tags = get_applied_tags_for_model(db_instance)
        business_units = self.get_business_units(db_instance) or self.get_business_units(machine)
        business_unit_field = ReportField(
            'Business Unit',
            value=join_business_units(business_units) or None,
            required=False,
        )
        try:
            if database:
                database_completeness = db.get(
                    provided.DatabaseCompleteness,
                    **{paths.DatabaseCompleteness.to_db_instance_id: db_instance._id},
                    **{paths.DatabaseCompleteness.to_database_id: database._id},
                )
            else:
                database_completeness = db.get(
                    provided.DatabaseCompleteness,
                    **{paths.DatabaseCompleteness.to_db_instance_id: db_instance._id},
                )
        except ObjectDoesNotExist:
            database_completeness = None
        except MultipleObjectsReturned:
            database_completeness = None

        dr_related_instances_value = None
        if database_completeness and database_completeness.disaster_recovery_machine:
            dr_related_instances_value = database_completeness.disaster_recovery_machine
            dr_container = database_completeness.disaster_recovery_container
            dr_instance = database_completeness.disaster_recovery_instance
            if dr_container and dr_instance:
                dr_related_instances_value += f'/{dr_container}~{dr_instance}'
            elif dr_instance:
                dr_related_instances_value += f'/{dr_instance}'

        rows = self.get_linetype_line(
            LineType.DATABASE_INSTANCE,
            database or db_instance,
            business_unit_field,
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField(
                    'Instance Name',
                    db_instance,
                    'name',
                    value=f'{db_instance.name}~{database.name.replace("$", "_")}' if is_pluggable else db_instance.name,
                ),
                ReportField('Instance Reliability', db_instance, '_reliability'),
                *self.get_used_product_columns(software_products),
                ReportField(
                    'DR Related Instances',
                    value=dr_related_instances_value,
                ),
                ReportField('RAC Related Instances', value=''.join(related_instances) if related_instances else None),
            ),
            ReportGroup(
                'Non System Data',
                ReportField(
                    'Application',
                    value=BaseTechnology.join_model_field_values(db_completeness, 'application'),
                ),
                ReportField(
                    'Metric',
                    value=BaseTechnology.join_model_field_values(db_completeness, 'license_metric_applied'),
                ),
                ReportField(
                    'Environment Designation',
                    value=BaseTechnology.join_model_field_values(db_completeness, 'env'),
                ),
                ReportField('Tags', value=render_tags_as_string(tags), conflicted=tags_have_conflicts(tags)),
            ),
            *self.get_product_warnings(software_products, db_instance, database),
        )

        # The database instance line has its own business unit cell, so mark it for the roll up
        for row in rows:
            row['business_units'] = business_units
            row['business_unit_field'] = business_unit_field

        return rows

    def get_software_products_from_database_infrastructure(self, database, db_instance, pluggable=False):
        """Get software products which are related to database infrastructure.

        Args:
            database (class): database object.
            db_instance (class): db instance object.
            pluggable (bool, optional): if True, creates a path to software product object with respect
                to pluggable database. Defaults to False.

        Returns:
            list: list of software products.

        """
        if database is None:
            # DbInstance is not connected to any Database, show data for OemFeatures for the DbInstance
            return db.get_related(db_instance, paths.ConsolidatedDbInstance.to_software_product_via_oem_feature)
        else:
            return [
                *db.get_related(database, paths.ConsolidatedDatabase.to_software_product_via_db_feature),
                *db.get_related(
                    database,
                    paths.ConsolidatedDatabase.to_software_product_via_pluggable_db_and_oem_feature
                    if pluggable
                    else paths.ConsolidatedDatabase.to_software_product_via_oem_feature,
                ),
                *db.get_related(
                    database,
                    paths.ConsolidatedDatabase.to_software_product_via_recovery_instance_and_db_feature,
                ),
                *db.get_related(
                    database,
                    paths.ConsolidatedDatabase.to_software_product_via_recovery_instance_and_oem_feature,
                ),
            ]

    def get_used_product_columns(self, software_products):
        """Get list of ReportFields with 'Yes' as value for the product which is used.

        For products that can be in an unlicensable state while being used, also show 'Yes*' as a value.

        Args:
            software_products (list): list of software product objects.

        Returns:
            list: list of ReportFields.

        """
        conditional_products = [
            product for product in software_products if product.name in CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS
        ]
        standard_products = [
            product for product in software_products if product.name not in CONDITIONALLY_LICENSED_PRODUCT_VALIDATORS
        ]

        conditional_product_columns = [
            ReportField(f'{product_name} Used', value=value)
            for product_name, value in self.get_unique_conditional_product_columns(conditional_products).items()
        ]

        standard_product_columns = [
            ReportField(product_column, value='Yes')
            for product_column in self.get_unique_product_column_names(standard_products)
            if product_column in self.get_unique_product_column_names(ORACLE_PRODUCTS)
        ]

        return [*conditional_product_columns, *standard_product_columns]

    def get_unique_conditional_product_columns(self, products):
        """Ensure only one of each product column is in the list for conditional products.

        Also, ensure that the associated value is set to 'Yes' if there is one licensable product among the same product.
        This is under the assumption that if one product is licensable, the line in the report should be considered licensable.

        """
        unique_conditional_product_columns = {}
        for product in products:
            product_name = product.name.title()
            column_value = get_product_conditional_yes(product)

            if product_name in unique_conditional_product_columns:
                if column_value != 'Yes' and unique_conditional_product_columns[product_name] != column_value:
                    unique_conditional_product_columns[product_name] = 'Yes'
            else:
                unique_conditional_product_columns[product_name] = column_value

        return unique_conditional_product_columns

    def get_unique_product_column_names(self, products):
        """Ensure only one of each product column name is in the list.

        Otherwise, a cell might be written to multiple times, which is not allowed.

        """
        return {get_column_name_for_product(product) for product in products if get_column_name_for_product(product)}

    def get_product_warnings(self, software_products, db_instance, database=None):
        """Get all warnings for a product, which violates the licensing rules.

        Args:
            software_products (list): list of software product objects.
            db_instance (class): db instance object.
            database (class): database object (container or PDB). If provided, checks will be performed on this database.

        Returns:
            class: ReportField object with all warnings for a product.

        """
        warnings = set()
        internal_warnings = set()

        if db_instance.status in [infrastructure.DbInstanceStatus.STARTED, infrastructure.DbInstanceStatus.MOUNTED]:
            warnings.add(f'Database instance is started. The status is {db_instance.status}.')

        # Helper function to check for customized objects
        def check_customized_objects(dba_objects):
            object_types = [('EUL', 'EUL Objects'), ('FLOW', 'FLOW Objects'), ('HRMLDB', 'HRMLDB Objects')]
            return {
                'XX Objects'
                if dba_object.object_name.startswith('XX')
                else return_statement
                if search_string in dba_object.object_name
                else None
                for dba_object in dba_objects
                for search_string, return_statement in object_types
            }

        # Helper function to check EBS usage and add warnings
        def check_ebs_and_sap_warnings(source_object, path_to_ebs, path_to_sap, warning_set):
            if db.get_related(source_object, path_to_ebs, name='e-business suite'):
                warning_set.add(
                    'Oracle Database potentially used for E-Business Suite. Please check if oraproducts.csv shows traces of EBS usage and run ad-hoc script to clean false-positives.',
                )

                dba_objects = db.get_related(source_object, paths.ConsolidatedDbInstance.to_dba_objects)
                found_types = check_customized_objects(dba_objects)
                found_types.discard(None)

                if found_types:
                    warning_set.add(f'Customized partitioned objects found: ({", ".join(found_types)})')

            if db.get_related(source_object, path_to_sap, name='r3'):
                warning_set.add(
                    'SAPSR3 user present. Verify if database instance is restricted use under SAP application',
                )

        # First try to handle it if it is a PDB
        if database is not None:
            # Path from database to EBS usage (without IsConnected since we start from the database)
            check_ebs_and_sap_warnings(
                database,
                paths.ConsolidatedDatabase.to_ebs,
                paths.ConsolidatedDatabase.to_software_component,
                internal_warnings,
            )

        # Otherwise, use the original logic with db_instance
        else:
            check_ebs_and_sap_warnings(
                db_instance,
                paths.ConsolidatedDbInstance.to_ebs,
                paths.ConsolidatedDbInstance.to_software_component_via_database,
                internal_warnings,
            )

        product_warnings = [
            (
                violations.get_oracle_databases_violating_sockets('standard', 4),
                'Standard Edition on server with more than 4 sockets',
            ),
            (
                violations.get_oracle_databases_violating_sockets('standard 1', 2),
                'Standard Edition 1 on server with more than 2 sockets',
            ),
            (
                violations.get_oracle_databases_violating_sockets('standard 2', 2),
                'Standard Edition 2 on server with more than 2 sockets',
            ),
            (
                violations.get_oracle_databases_violating_vmware_sockets('standard', 4),
                'Standard Edition on ESX host with more than 4 sockets',
            ),
            (
                violations.get_oracle_databases_violating_vmware_sockets('standard 1', 2),
                'Standard Edition 1 on ESX host with more than 2 sockets',
            ),
            (
                violations.get_oracle_databases_violating_vmware_sockets('standard 2', 2),
                'Standard Edition 2 on ESX host with more than 2 sockets',
            ),
            (
                violations.get_oracle_databases_violating_threads('standard 2', 16),
                'Standard Edition 2 using more than 16 threads',
            ),
            (
                violations.get_rac_violating_sockets('standard', 4),
                'RAC on Standard Edition using more than 4 sockets',
            ),
            (
                violations.get_rac_violating_sockets('standard 2', 2),
                'RAC on Standard Edition 2 using more than 2 sockets',
            ),
            (
                violations.get_db_features_violating_standard_edition(),
                'Enterprise Edition options/packs used on Standard Edition (2)',
            ),
            (
                violations.get_oem_features_violating_standard_edition(),
                'Enterprise Edition options/packs used on Standard Edition (2)',
            ),
        ]

        software_products = set(software_products)

        for violating_products, warning in product_warnings:
            if software_products.intersection(violating_products):
                warnings.add(warning)

        if db.get_related_iter(
            db_instance,
            paths.ConsolidatedDbInstance.to_in_mem_feature_non_mt,
            name='Oracle In-Memory Column Store',
            _conflicts__ne=[],
        ) or db.get_related_iter(
            db_instance,
            paths.ConsolidatedDbInstance.to_in_mem_feature_mt,
            name='Oracle In-Memory Column Store',
            _conflicts__ne=[],
        ):
            internal_warnings.add(
                'Conflict detected for Oracle In-Memory Column Store. '
                'Check the Database Configuration tab for details.',
            )

        return [
            ReportField('Warnings', value='; '.join(sorted(warnings))),
            ReportField('Internal Warnings', value='; '.join(sorted(internal_warnings))),
        ]

    # Middleware
    def get_middleware_products_lines(self, licensable_products, fmw_completeness):
        """Get lines for middleware products.

        Args:
            licensable_products (list): list of software product objects, which cover other software product objects.
            fmw_completeness (class or None): fmw completeness object or None.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        lines = []
        get_name = partial(key_attribute, field='name')
        for licensable_product in sorted(licensable_products, key=get_name_for_product):
            products = db.get_related(licensable_product, paths.SoftwareProduct.to_product)
            licensable_product_line = self.get_licensable_product_line(licensable_product)
            licensable_product_line['children'] = []

            products_encountered = set()
            for product in sorted(products, key=get_name):
                if product.name in EXCLUDED_MIDDLEWARE_PRODUCTS:
                    continue
                # take the first software component with a version for now (that's covered by the covered product!)
                software_component = first(
                    db.get_related_iter(product, paths.SoftwareProduct.to_software_component, version__ne=None),
                )
                if (
                    product.name,
                    software_component.version if software_component else None,
                ) not in products_encountered:
                    licensable_product_component_line = self.get_licensable_product_component_line(
                        licensable_product,
                        product,
                        software_component,
                        fmw_completeness,
                    )
                    licensable_product_line['children'].extend(licensable_product_component_line)

                products_encountered.add((product.name, software_component.version if software_component else None))

            if licensable_product_line['children']:
                lines.append(licensable_product_line)
        return lines

    def get_licensable_product_line(self, licensable_product):
        """Get report line for licensable product.

        Args:
            licensable_product (class): software product object which covers other software product objects.

        Returns:
            dict: dictionary with ReportFields.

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

    def get_licensable_product_component_line(self, licensable_product, product, software_component, fmw_completeness):
        """Get report line for product which is covered by a licensable product.

        Args:
            licensable_product (class): software product object which covers other software product objects.
            product (class): software product object which is covered by other software product object.
            software_component (class): software component object, which is covered by the product.
            fmw_completeness (class or None): fmw completeness object or None.

        Returns:
            list: list with one dictionary with ReportFields.

        """
        tags = get_applied_tags_for_model(software_component) if software_component else []

        return self.get_linetype_line(
            LineType.COMPONENT,
            software_component or licensable_product,
            ReportGroup(
                'Software Deployment & Usage Details',
                ReportField('Component', product, 'name'),
                ReportField('Version', software_component, 'version'),
            ),
            ReportGroup(
                'Non System Data',
                ReportField(
                    'Application',
                    value=BaseTechnology.join_model_field_values(fmw_completeness, 'application'),
                ),
                ReportField(
                    'Metric',
                    value=BaseTechnology.join_model_field_values(fmw_completeness, 'license_metric_applied'),
                ),
                ReportField(
                    'Environment Designation',
                    value=BaseTechnology.join_model_field_values(fmw_completeness, 'env'),
                ),
                ReportField('Tags', value=render_tags_as_string(tags), conflicted=tags_have_conflicts(tags)),
            ),
        )

    # Metrics
    def get_metric_columns(self, *keys):
        """Get metric columns for given keys (which is a grouper).

        Args:
            keys (list): keys (str) to find quantification.

        Returns:
            list: list of ReportGroup objects, which contain metric columns.

        """
        metrics_by_product = {}

        for key in keys:
            if not key:
                continue
            for product_used, product in self.quantifications_by_key[key].items():
                # Default to PROC for the chosen metric (also if there are no consumptions at all)
                chosen_metric = DEFAULT_METRIC_CATEGORY.name

                consumptions = []
                metric_quantities = []

                # Choose the chosen metric based off the required license that has a consumption allocated to it.
                # Between the NUP and PROC required licenses assigned to a product, only one should have a consumption.
                for metric_category, required_license in product.items():
                    if required_license:
                        if db.get_related_iter(required_license, paths.ConsolidatedRequiredLicense.to_consumption):
                            consumptions.append(
                                {'metric_category': metric_category, 'required_license': required_license},
                            )

                        metric_quantities.append({'category': metric_category, 'quantity': required_license.quantity})

                if len(consumptions) > 1:
                    raise ValueError(
                        f'Consumptions exist for NUP and PROC for {required_license.name} when only one should exist.',
                    )

                if consumptions:
                    chosen_metric = consumptions[0]['metric_category'].name

                metrics_by_product.setdefault(product_used, {})
                metrics_by_product[product_used] = {
                    'metric_quantities': metric_quantities,
                    'chosen_metric': chosen_metric,
                }

        return get_unique_metric_columns(metrics_by_product)

    def get_oracle_processors_fields(self, abstract_machine, metric_key):
        """Get oracle processors fields.

        Args:
            abstract_machine (class): abstract machine object.
            metric_key (str): metric key as defined in metrics catalog.

        Returns:
            list: list of Report Field objects.

        """
        # temporary solution used in solaris capped / pset machines
        if metric_key is None:
            return []

        if metric_key not in [metric['key'] for metric in METRICS]:
            raise ValueError(f'{metric_key} metric key is not used in metrics calculations.')

        if abstract_machine is None:
            # TODO: Check if an error should be raised
            return []

        licensable_unit = first(abstract_machine._related[paths.ConsolidatedAbstractMachine.to_licensable_unit])
        se_metric_key = f'{metric_key}_SE'

        return [
            ReportField(
                'Oracle Processors',
                licensable_unit,
                metric_key,
                default=is_default_used(licensable_unit, metric_key),
            ),
            ReportField(
                'Oracle Standard Edition Processors',
                licensable_unit,
                se_metric_key,
                default=is_default_used(licensable_unit, se_metric_key),
            ),
        ]

    def get_software_component_counts(self, abstract_machine):
        """Get columns with Oracle software component counts.

        Args:
            abstract_machine (class): abstract machine object.

        Returns:
            list: list of Report Group object with Report Fields for component count.

        """
        if self.report != 'infrastructure_overview':
            return []

        java_products = get_java_products(abstract_machine, get_related_software=True)

        oracle_software_components = db.get_related(
            abstract_machine,
            paths.ConsolidatedAbstractMachine.to_software_component,
            publisher='oracle',
            name__ne='open java development kit',
        )

        oracle_products = [
            product
            for component in oracle_software_components
            for product in db.get_related(
                component,
                paths.ConsolidatedSoftwareComponent.to_product,
                select_related=[paths.SoftwareProduct.to_software_component],
            )
        ]

        counts = {
            'Database': 0,
            'Middleware': 0,
            'DB and MW': 0,
            'Java': len(java_products),
        }

        for product in oracle_products:
            if (
                all(
                    component.type == SoftwareComponentType.MIDDLEWARE
                    for component in product._related[paths.SoftwareProduct.to_software_component]
                )
                and product not in java_products
            ):
                counts['Middleware'] += 1
                counts['DB and MW'] += 1
            elif all(
                component.type == SoftwareComponentType.DATABASE
                for component in product._related[paths.SoftwareProduct.to_software_component]
                if component.edition != 'express'
            ):
                counts['Database'] += 1
                counts['DB and MW'] += 1

        return [
            ReportGroup(
                'Oracle Software Components',
                *[ReportField(component_type, value=count) for component_type, count in counts.items() if count],
            ),
        ]


# %%
def generate_software_report():
    with ExcelReport('5_software_deployment_details.xlsx', use_defaults=True) as report:
        for sheet_type in ['Complete', 'Database', 'Middleware']:
            report.add_styled_nested_data_sheet(
                **SddReport(sheet_type=sheet_type).get_report(),
                name=sheet_type,
            )


# %%
def run(*args):
    generate_software_report()
    return {'file~5_software_deployment_details.xlsx': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
