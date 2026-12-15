"""IBM LPAR technology helpers for reporting variants."""

from typing import Protocol

from first import first

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    SddReportUtils,
    get_full_physical_machine_model_name,
    group_by_related,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.utils import Virtualization, get_applied_tags_for_model
from licensing import metric_functions
from licensing.metrics import Metric
from shared import consolidated_paths as paths


class IbmLparReportContext(Protocol):
    """Contract expected from report variants that use IBM LPAR technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class IbmLparTechnology:
    """IBM LPAR-specific report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: IbmLparReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @staticmethod
    def group_by_cpu_pool_configuration(machines):
        """Group abstract machines by cpu pool configuration object.

        Args:
            machines (list): list of abstract machine objects.

        Returns:
            groupby object: all abstract machines grouped by cpu pool configuration object.

        """
        return group_by_related(machines, paths.ConsolidatedAbstractMachine.to_lpar_cpu_pool_configuration)

    @staticmethod
    def group_by_physical_machine(machines):
        """Group abstract machines by physical machine object which has (indirect) relation to lpar cpu pool configuration.

        Args:
            machines (list): list of abstract machine objects.

        Returns:
            groupby object: all abstract machines grouped by lpar cpu pool physical machine object.

        """
        return group_by_related(machines, paths.ConsolidatedAbstractMachine.to_lpar_physical_machine)

    @classmethod
    def get_lpar_physical_machine_line(
        cls,
        report: IbmLparReportContext,
        lpar_physical_machine,
        lpar_grouped_machines,
        cpu,
    ):
        """Get report line for lpar cpu pool physical machine.

        Args:
            report: Report context required for report helper methods.
            lpar_physical_machine (class): physical machine object.
            lpar_grouped_machines (list): List of grouped LPAR machines.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        if cls._is_microsoft_variant(report):
            return cls._get_lpar_physical_machine_line_microsoft(
                report,
                lpar_physical_machine,
                lpar_grouped_machines,
                cpu,
            )

        report_module = get_report_module(report)

        is_errpt_on_machine = bool(
            db.get_related_iter(lpar_physical_machine, paths.ConsolidatedPhysicalMachine.to_errpt),
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Physical Machine', lpar_physical_machine, 'serial_number'),
                    ReportField(
                        'Machine Model',
                        lpar_physical_machine,
                        'manufacturer',
                        value=get_full_physical_machine_model_name(lpar_physical_machine),
                    ),
                    ReportField('Number of Sockets', lpar_physical_machine, 'number_of_sockets'),
                    ReportField('Number of Processors', lpar_physical_machine, 'number_of_cpus'),
                    ReportField('CPU Model', cpu, 'model', value=report_module.get_full_cpu_model_name(cpu)),
                    ReportField('CPU Speed', cpu, 'speed'),
                    ReportField('Cores per CPU', cpu, 'number_of_cores'),
                    ReportField('Threads per Core', cpu, 'threads_per_core'),
                    ReportField('Server Manufacturer', lpar_physical_machine, 'manufacturer'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.PHYSICAL_SERVER,
                    lpar_physical_machine,
                    ReportField('Warnings', value='IBM LPM is used on this machine.' if is_errpt_on_machine else None),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_physical_machine_total_cores,
                                lpar_physical_machine,
                                cpu,
                            ),
                        ),
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        # lpar machine is a physical host, therefore directly related LU and physical_machine_host metric can be used
                        # (for lpar infrastructure this is equivalent to using ibm_lpar_host)
                        *report.get_oracle_processors_fields(
                            first(lpar_grouped_machines),
                            Metric.PHYSICAL_MACHINE_HOST.name,
                        ),
                    ),
                    *report.get_metric_columns(lpar_physical_machine._id),
                ),
            ],
        }

    @classmethod
    def _get_lpar_physical_machine_line_microsoft(
        cls,
        report: IbmLparReportContext,
        lpar_physical_machine,
        _lpar_grouped_machines,
        cpu,
    ):
        """Get report line for lpar cpu pool physical machine (Microsoft SDD variant).

        Args:
            report: Report context required for report helper methods.
            lpar_physical_machine (class): physical machine object.
            lpar_grouped_machines (list): List of grouped LPAR machines.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        report_module = get_report_module(report)

        is_errpt_on_machine = bool(
            db.get_related_iter(lpar_physical_machine, paths.ConsolidatedPhysicalMachine.to_errpt),
        )
        operating_system = report_module.get_operating_system(lpar_physical_machine)
        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', lpar_physical_machine, 'serial_number'),
                    ReportField(
                        'Machine Model',
                        lpar_physical_machine,
                        'manufacturer',
                        value=get_full_physical_machine_model_name(lpar_physical_machine),
                    ),
                    ReportField('Number of Processors', lpar_physical_machine, 'number_of_cpus'),
                    ReportField('Cores per CPU', cpu, 'number_of_cores'),
                    ReportField(
                        'Total Physical Cores',
                        **BaseTechnology.get_metric_function_data(
                            metric_functions.get_physical_machine_total_cores,
                            lpar_physical_machine,
                            cpu,
                        ),
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.PHYSICAL_MACHINE,
                    lpar_physical_machine,
                    ReportField('Warnings', value='IBM LPM is used on this machine.' if is_errpt_on_machine else None),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_physical_machine_total_cores,
                                lpar_physical_machine,
                                cpu,
                            ),
                        ),
                        ReportField(
                            'Minimum number of licensable physical cores',
                            **report_module.get_minimum_number_of_licensable_physical_cores(
                                **BaseTechnology.get_metric_function_data(
                                    metric_functions.get_physical_machine_total_cores,
                                    lpar_physical_machine,
                                    cpu,
                                ),
                                sheet_name=report.sheet_name,
                                number_of_cpus=getattr(lpar_physical_machine, 'number_of_cpus', None),
                                product_type=report_module.get_product_type(
                                    operating_system,
                                    lpar_physical_machine,
                                    report.sheet_name,
                                ),
                            ),
                        ),
                    ),
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(lpar_physical_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(lpar_physical_machine),
                        ),
                        ReportField('AD OU', value=report_module.get_ad_ou(lpar_physical_machine)),
                    ),
                    *report.get_metric_columns(lpar_physical_machine._id),
                ),
            ],
        }

    @classmethod
    def get_lpar_cpu_pool_configuration_line(
        cls,
        report: IbmLparReportContext,
        cpu_pool_configuration,
        cpu_pool_configuration_grouped_machines,
        cpu,
    ):
        """Get report line for lpar cpu pool configuration.

        Args:
            report: Report context required for report helper methods.
            cpu_pool_configuration (class): cpu pool configuration object.
            cpu_pool_configuration_grouped_machines (list): Group of machines.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        if cls._is_microsoft_variant(report):
            return cls._get_lpar_cpu_pool_configuration_line_microsoft(
                report,
                cpu_pool_configuration,
                cpu_pool_configuration_grouped_machines,
                cpu,
            )

        report_module = get_report_module(report)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('CPU Pool', cpu_pool_configuration, 'id'),
                    ReportField('Active CPUs in Pool', cpu_pool_configuration, 'active_cpus'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL_1,
                    cpu_pool_configuration,
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_lpar_cpu_pool_machine_total_cores,
                                cpu_pool_configuration,
                            ),
                        ),
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        # all cpu_pool_configuration_grouped_machines have the same ibm_lpar_cpu_pool metric values
                        *report.get_oracle_processors_fields(
                            first(cpu_pool_configuration_grouped_machines),
                            Metric.IBM_LPAR_CPU_POOL.name,
                        ),
                    ),
                    *report.get_metric_columns(cpu_pool_configuration._id),
                ),
            ],
        }

    @classmethod
    def _get_lpar_cpu_pool_configuration_line_microsoft(
        cls,
        report: IbmLparReportContext,
        cpu_pool_configuration,
        _cpu_pool_configuration_grouped_machines,
        _cpu,
    ):
        """Get report line for lpar cpu pool configuration (Microsoft SDD variant).

        Args:
            report: Report context required for report helper methods.
            cpu_pool_configuration (class): cpu pool configuration object.
            cpu_pool_configuration_grouped_machines (list): Group of machines.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        return {
            'data': [],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL_1,
                    cpu_pool_configuration,
                    *report.get_metric_columns(cpu_pool_configuration._id),
                ),
            ],
        }

    @classmethod
    def get_lpar_machine_line(cls, report: IbmLparReportContext, lpar_machine, cpu):
        """Get report line for abstract machine with lpar configuration.

        Args:
            report: Report context required for report helper methods.
            lpar_machine (class): abstract machine object, which is lpar machine.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        if cls._is_microsoft_variant(report):
            return cls._get_lpar_machine_line_microsoft(report, lpar_machine, cpu)

        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(lpar_machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        lpar_configuration = lpar_machine._related[paths.ConsolidatedAbstractMachine.to_lpar_config][0]
        machine_completeness = lpar_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = BaseTechnology.get_operating_system(lpar_machine)
        tags = get_applied_tags_for_model(lpar_machine)

        online_virtual_cpus = None
        if hasattr(lpar_configuration, 'online_virtual_cpus') and lpar_configuration.online_virtual_cpus != 100_000:
            online_virtual_cpus = lpar_configuration.online_virtual_cpus

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', lpar_machine, 'hostname'),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                    ReportField(
                        'Online Virtual CPUs',
                        value=online_virtual_cpus,
                        conflicted='online_virtual_cpus' in getattr(lpar_configuration, '_conflicts', []),
                    ),
                    ReportField(
                        'Entitled Capacity',
                        value=lpar_configuration.entitled_capacity
                        if getattr(lpar_configuration, 'entitled_capacity', None)
                        and getattr(lpar_configuration, 'entitled_capacity', None) != 100_000
                        else None,
                    ),
                    ReportField('LPAR Type', lpar_configuration, 'type'),
                    ReportField('LPAR Mode', lpar_configuration, 'mode'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    lpar_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', value=Virtualization.LPAR),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_lpar_metric_factor,
                                lpar_configuration,
                            ),
                        ),
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        *report.get_oracle_processors_fields(lpar_machine, Metric.IBM_LPAR.name),
                    ),
                    ReportGroup(
                        'Non System Data',
                        ReportField(
                            'Environment Designation',
                            value=BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                        ReportField(
                            'Tags',
                            value=render_tags_as_string(tags),
                            conflicted=report_module.tags_have_conflicts(tags),
                        ),
                    ),
                    *report.get_metric_columns(lpar_machine._id, lpar_configuration._id),
                    *report.get_software_component_counts(lpar_machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def _get_lpar_machine_line_microsoft(cls, report: IbmLparReportContext, lpar_machine, _cpu):
        """Get report line for abstract machine with lpar configuration (Microsoft SDD variant).

        Args:
            report: Report context required for report helper methods.
            lpar_machine (class): abstract machine object, which is lpar machine.
            cpu (class): cpu object.

        Returns:
            dict: dictionary with ReportFields.

        """
        report_module = get_report_module(report)

        operating_system = report_module.get_operating_system(lpar_machine)
        sheet_related_lines = report.get_sheet_related_lines(lpar_machine, operating_system)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None

        lpar_configuration = lpar_machine._related[paths.ConsolidatedAbstractMachine.to_lpar_config][0]
        machine_completeness = lpar_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', lpar_machine, 'hostname'),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    lpar_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[lpar_machine]),
                    ),
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=report_module.environment_designation_virtual_l1_formula
                            if SddReportUtils.is_sql_server_sheet(report)
                            else BaseTechnology.join_model_field_values(machine_completeness, 'env') or 'Production',
                        ),
                    ),
                    *report.get_metric_columns(lpar_machine._id),
                    *report.get_metric_columns(lpar_configuration._id),
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(lpar_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(lpar_machine),
                        ),
                        ReportField('AD OU', value=report_module.get_ad_ou(lpar_machine)),
                    ),
                    *sheet_related_lines,
                ),
            ],
        }

    @classmethod
    def get_lpar_machines_lines(cls, report: IbmLparReportContext, machines):
        """Get lines for all LPAR machines grouped by physical machine and CPU pool.

        Builds a hierarchy: Physical Machine → CPU Pool → LPAR Machine.

        Args:
            report: Report context required for report helper methods.
            machines (list): list of abstract machine objects that have an LPAR physical machine relation.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        lines = []
        cpu = first(machines[0]._related[paths.ConsolidatedAbstractMachine.to_cpu])

        lpar_physical_machine_line = cls.get_lpar_physical_machine_line(
            report,
            # The physical machine is the same for all machines in this group — get it from the first one
            first(machines[0]._related[paths.ConsolidatedAbstractMachine.to_lpar_physical_machine]),
            machines,
            cpu,
        )

        for (
            cpu_pool_configuration,
            cpu_pool_configuration_grouped_machines,
        ) in cls.group_by_cpu_pool_configuration(machines):
            cpu_pool_configuration_grouped_machines = list(cpu_pool_configuration_grouped_machines)
            if cpu_pool_configuration:
                lpar_cpu_pool_configuration_line = cls.get_lpar_cpu_pool_configuration_line(
                    report,
                    cpu_pool_configuration,
                    cpu_pool_configuration_grouped_machines,
                    cpu,
                )
                lpar_physical_machine_line['children'].append(lpar_cpu_pool_configuration_line)

            lpar_machine_line_found = False
            for machine in cpu_pool_configuration_grouped_machines:
                report.encountered_abstract_machines.add(machine._id)
                lpar_machine_line = cls.get_lpar_machine_line(report, machine, cpu)

                if lpar_machine_line:
                    lpar_machine_line_found = True
                    if cpu_pool_configuration:
                        lpar_cpu_pool_configuration_line['children'].append(lpar_machine_line)
                    else:
                        lpar_physical_machine_line['children'].append(lpar_machine_line)

            # Remove cpu pool configuration line if lpar machine lines were not found in this cpu pool config
            if cpu_pool_configuration and not lpar_machine_line_found:
                lpar_physical_machine_line['children'].pop()

        # Add lpar line only if lines with lpar machines were added to lpar physical machine line
        if len(lpar_physical_machine_line['children']) > 1:
            lines.append(lpar_physical_machine_line)

        return lines
