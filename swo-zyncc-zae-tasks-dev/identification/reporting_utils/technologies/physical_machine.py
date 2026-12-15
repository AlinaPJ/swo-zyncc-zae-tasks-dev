"""Physical machine technology helpers for reporting variants."""

from typing import Protocol

from first import first
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    MicrosoftReportWarning,
    ReportWarning,
    SddReportUtils,
    get_full_physical_machine_model_name,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.reporting_utils.technologies.oracle_linux_kvm import OracleLinuxKvmTechnology
from identification.reports.microsoft_sdd_report_utils import formulas
from identification.utils import get_applied_tags_for_model
from licensing import metric_functions
from licensing.metrics import Metric
from shared import consolidated_paths as paths


class PhysicalMachineReportContext(Protocol):
    """Contract expected from report variants that use physical machine technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_machine_environment_designation(self, *args, **kwargs) -> object: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class PhysicalMachineTechnology:
    """Physical machine-specific report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.

    The Microsoft report class has no get_physical_server_line instance method of its own, so
    callers must branch on report.is_microsoft_variant and use get_physical_machine_line instead;
    get_physical_server_line is therefore never invoked with a Microsoft report context.
    """

    @classmethod
    def get_physical_server_line(cls, report: PhysicalMachineReportContext, machine, virtual_configuration=None):
        """Get report line for physical server (which is not lpar physical server).

        Args:
            report: Report context required for report helper methods.
            machine (class): abstract machine object.
            virtual_configuration (class): virtual_configuration object.

        Returns:
            dict: dictionary with ReportFields.

        """
        report_module = get_report_module(report)

        ldom_configuration = first(machine._related[paths.ConsolidatedAbstractMachine.to_ldom_config])
        ovm_configuration = first(machine._related[paths.ConsolidatedAbstractMachine.to_ovm_config])
        zone_configuration = first(machine._related[paths.ConsolidatedAbstractMachine.to_zone_config])
        sheet_related_lines = (
            report.get_sheet_related_lines(machine) if not ldom_configuration and not zone_configuration else []
        )

        # Add machine to report.encountered_abstract_machines only if there is no ldom, ovm, kvm or zone configuration on it
        # If there is, it is added later on in corresponding functions
        if (
            not ldom_configuration
            and not ovm_configuration
            and not OracleLinuxKvmTechnology.has_kvm_configuration(machine)
            and not zone_configuration
        ):
            report.encountered_abstract_machines.add(machine._id)

        component_counts = (
            report.get_software_component_counts(machine) if not ldom_configuration and not zone_configuration else []
        )

        cpu = first(machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
        ldom_manager_component = first(
            db.get_related_iter(
                machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                name='ldom manager',
            ),
        )
        operating_system = report_module.get_operating_system(machine)
        physical_machine = machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
        tags = get_applied_tags_for_model(machine)

        cpu_configurations = db.get_related_iter(cpu, paths.ConsolidatedCpu.to_cpu_configuration) if cpu else []
        ovs_agent_log = db.get_related_iter(machine, paths.ConsolidatedAbstractMachine.to_ovs_agent_log)

        internal_warning = ' '.join(
            warning
            for warning, show in (
                (ReportWarning.COD, cpu_configurations),
                (ReportWarning.OVS_AGENT_LOG, ovs_agent_log),
                (ReportWarning.LDOM, ldom_configuration),
                (ReportWarning.TRUSTED_PARTITION, physical_machine.manufacturer == 'oracle'),
            )
            if show
        )

        # In case of generic virtual machine hosts with Soft Partitioning the metrics must be shown at Cluster Level
        # If the machine is not part of a cluster then the metric will be shown at Physical Machine level
        if (
            virtual_configuration
            and not virtual_configuration.cluster_name
            and first(
                db.get_related_iter(
                    virtual_configuration,
                    paths.ConsolidatedVirtualConfiguration.to_generic_virtual_configuration,
                    oracle_classification=infrastructure.OracleClassification.SOFT,
                ),
            )
        ):
            metric_column = report.get_metric_columns(physical_machine._id, machine._id, virtual_configuration._id)
        else:
            metric_column = report.get_metric_columns(physical_machine._id, machine._id)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Physical Machine', machine, 'hostname'),
                    ReportField(
                        'Machine Model',
                        physical_machine,
                        'manufacturer',
                        value=get_full_physical_machine_model_name(physical_machine),
                    ),
                    ReportField('Number of Sockets', physical_machine, 'number_of_sockets'),
                    ReportField('Number of Processors', physical_machine, 'number_of_cpus'),
                    ReportField('CPU Model', cpu, 'model', value=report_module.get_full_cpu_model_name(cpu)),
                    ReportField('CPU Speed', cpu, 'speed'),
                    ReportField('Cores per CPU', cpu, 'number_of_cores'),
                    ReportField('Threads per Core', cpu, 'threads_per_core'),
                    ReportField('Serial Number', physical_machine, 'serial_number'),
                    ReportField('Server Manufacturer', physical_machine, 'manufacturer'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.PHYSICAL_SERVER,
                    machine,
                    ReportField('Internal Warnings', value=internal_warning),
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
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        # For physical server it does not matter which technology is used (ovm sprarc, solaris zone or ovm x86).
                        # Always use directly related LU and physical_machine_host metric. This is equivalent to
                        # to e.g. ovm_x86_standalone_host metric in ovm x86 standalone host scenario)
                        *report.get_oracle_processors_fields(machine, Metric.PHYSICAL_MACHINE_HOST.name),
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=BaseTechnology.get_full_operating_system_name(operating_system),
                        ),
                        ReportField('LDOM Manager Version', ldom_manager_component, 'version'),
                        ReportField('LDOM Max Cores', ldom_configuration, 'max_cores'),
                        ReportField('Assigned Threads', machine, 'number_of_logical_processors'),
                    ),
                    ReportGroup(
                        'Non System Data',
                        ReportField(
                            'Environment Designation',
                            value=report.get_machine_environment_designation(machine),
                        ),
                        ReportField(
                            'Tags',
                            value=render_tags_as_string(tags),
                            conflicted=report_module.tags_have_conflicts(tags),
                        ),
                    ),
                    *metric_column,
                    *component_counts,
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def get_physical_machine_line(
        cls,
        report: PhysicalMachineReportContext,
        machine,
        include_without_sheet_lines=False,
    ):
        """Get report line for physical machine (which is not lpar physical machine).

        Args:
            report: Report context required for report helper methods.
            machine (class): abstract machine object
            include_without_sheet_lines (bool): when True, build the line on the SQL Server and
                Windows Client sheets even if the machine has no sheet-related lines of its own.
                Used for generic-virtualization hosts, which are the structural parent of their VMs.

        Returns:
            dict: dictionary with ReportFields, or None when the machine is excluded.

        """
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        OracleLinuxKvmTechnology.mark_host_encountered_if_no_kvm(report, machine)

        cpu = first(machine._related[paths.ConsolidatedAbstractMachine.to_cpu])

        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(machine)
        physical_machine = machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
        if (
            SddReportUtils.is_windows_sheet(report)
            and report_module.get_product_type(operating_system, machine, report.sheet_name) == 'WIN_CLIENT'
        ):
            return None
        if (
            (SddReportUtils.is_sql_server_sheet(report) or SddReportUtils.is_windows_client_sheet(report))
            and not sheet_related_lines
            and not include_without_sheet_lines
        ):
            return None

        warning = (
            ' | '.join(
                filter(
                    None,
                    [
                        MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                        if SddReportUtils.shows_missing_windows_edition_warning(report)
                        and report_module.is_windows_edition_missing(operating_system)
                        else None,
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        report_module.get_physical_hardware_details_warning(physical_machine, cpu),
                    ],
                ),
            )
            or None
        )

        windows_sheet_lines = formulas.physical_windows_groups() if SddReportUtils.is_windows_sheet(report) else []
        sql_server_sheet_lines = (
            formulas.physical_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(report) else []
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', machine, 'hostname'),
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
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=BaseTechnology.get_full_operating_system_name(operating_system),
                    ),
                ),
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=report_module.get_count_in_review(physical_machine)),
                    ReportField(
                        'Last Successful Discovery',
                        value=report_module.get_last_successful_discovery(physical_machine),
                    ),
                    ReportField('AD OU', value=report_module.get_ad_ou(physical_machine)),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.PHYSICAL_MACHINE,
                    machine,
                    ReportField(
                        'Warnings',
                        value=warning,
                    ),
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=BaseTechnology.join_model_field_values(machine_completeness, 'env')
                            or (
                                report_module.environment_designation_physical_unknown_formula
                                if SddReportUtils.is_sql_server_sheet(report)
                                else 'Production'
                            ),
                        ),
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[machine]),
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
                            **report_module.get_minimum_number_of_licensable_physical_cores(
                                **BaseTechnology.get_metric_function_data(
                                    metric_functions.get_physical_machine_total_cores,
                                    physical_machine,
                                    cpu,
                                ),
                                sheet_name=report.sheet_name,
                                number_of_cpus=getattr(physical_machine, 'number_of_cpus', None),
                                product_type=report_module.get_product_type(
                                    operating_system,
                                    physical_machine,
                                    report.sheet_name,
                                ),
                            ),
                        ),
                    ),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *report.get_metric_columns(physical_machine._id),
                    *report.get_metric_columns(machine._id),
                    *sheet_related_lines,
                ),
            ],
        }

    @classmethod
    def get_standalone_physical_machine_line(cls, report: PhysicalMachineReportContext, machine):
        """Get report line for standalone physical machine (no KVM lines found on it).

        Args:
            report: Report context required for report helper methods.
            machine (class): abstract machine object

        Returns:
            dict: dictionary with ReportFields

        """
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        cpu = first(machine._related[paths.ConsolidatedAbstractMachine.to_cpu])

        operating_system = report_module.get_operating_system(machine)
        physical_machine = machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
        if (
            SddReportUtils.is_windows_sheet(report)
            and report_module.get_product_type(operating_system, machine, report.sheet_name) == 'WIN_CLIENT'
        ):
            return None
        if (
            SddReportUtils.is_sql_server_sheet(report) or SddReportUtils.is_windows_client_sheet(report)
        ) and not sheet_related_lines:
            return None

        any_unknown_sql_edition = report_module.has_unknown_sql_edition(machine)

        warning = (
            ' | '.join(
                filter(
                    None,
                    [
                        MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                        if SddReportUtils.shows_missing_windows_edition_warning(report)
                        and report_module.is_windows_edition_missing(operating_system)
                        else None,
                        MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                        if any_unknown_sql_edition and SddReportUtils.is_sql_server_sheet(report)
                        else None,
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        report_module.get_physical_hardware_details_warning(physical_machine, cpu),
                    ],
                ),
            )
            or None
        )

        windows_sheet_lines = formulas.physical_windows_groups() if SddReportUtils.is_windows_sheet(report) else []
        sql_server_sheet_lines = (
            formulas.physical_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(report) else []
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', machine, 'hostname'),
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
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=BaseTechnology.get_full_operating_system_name(operating_system),
                    ),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[machine]),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField(
                        'Environment Designation',
                        value=report_module.environment_designation_physical_unknown_formula
                        if SddReportUtils.is_sql_server_sheet(report)
                        else report.get_machine_environment_designation(machine) or 'Production',
                    ),
                ),
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=report_module.get_count_in_review(physical_machine)),
                    ReportField(
                        'Last Successful Discovery',
                        value=report_module.get_last_successful_discovery(physical_machine),
                    ),
                    ReportField('AD OU', value=report_module.get_ad_ou(physical_machine)),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.PHYSICAL_MACHINE,
                    machine,
                    ReportField(
                        'Warnings',
                        value=warning,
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
                            **report_module.get_minimum_number_of_licensable_physical_cores(
                                **BaseTechnology.get_metric_function_data(
                                    metric_functions.get_physical_machine_total_cores,
                                    physical_machine,
                                    cpu,
                                ),
                                sheet_name=report.sheet_name,
                                number_of_cpus=getattr(physical_machine, 'number_of_cpus', None),
                                product_type=report_module.get_product_type(
                                    operating_system,
                                    physical_machine,
                                    report.sheet_name,
                                ),
                            ),
                        ),
                    ),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *report.get_metric_columns(physical_machine._id),
                    *report.get_metric_columns(machine._id),
                    *sheet_related_lines,
                ),
            ],
        }
