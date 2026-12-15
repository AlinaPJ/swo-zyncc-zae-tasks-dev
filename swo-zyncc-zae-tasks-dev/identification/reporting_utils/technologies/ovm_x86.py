"""OVM x86 (Oracle VM Manager) technology helpers for reporting variants."""

from typing import Protocol

from first import first

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    ReportWarning,
    SddReportUtils,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.reporting_utils.technologies.oracle_linux_kvm import OracleLinuxKvmTechnology
from identification.utils import Virtualization, get_applied_tags_for_model
from inventory.utils import get_machine_name_field
from licensing import metric_functions
from licensing.metrics import Metric
from shared import consolidated_paths as paths


class OvmX86ReportContext(Protocol):
    """Contract expected from report variants that use OVM x86 technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class OvmX86Technology:
    """OVM x86 (Oracle VM Manager)-specific report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: OvmX86ReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @classmethod
    def get_ovm_machines_lines(cls, report: OvmX86ReportContext, machine):
        """Get lines for OVM machines.

        Args:
            report: Report context required for report helper methods.
            machine (class): abstract machine object.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        lines = []
        try:
            ovm_manager_software_component = db.get_one_related(
                machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                name='oracle vm manager',
            )
        except ObjectDoesNotExist:
            return []

        ovm_machines = db.get_related(
            ovm_manager_software_component,
            paths.ConsolidatedSoftwareComponent.to_managed_abstract_machine,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_cpu_for_virtual_config_via_managing_software_component,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_ovm_config,
            ],
        )

        for cpu_affinity, cpu_affinity_grouped_machines in OracleLinuxKvmTechnology.group_by_cpu_affinity(
            ovm_machines,
            machine_type='ovm',
        ):
            cpu_affinity_grouped_machines = list(cpu_affinity_grouped_machines)
            cpu_pool_line = cls.get_cpu_pool_line(report, cpu_affinity, cpu_affinity_grouped_machines)

            ovm_machine_line_found = False
            for ovm_machine in cpu_affinity_grouped_machines:
                report.encountered_abstract_machines.add(ovm_machine._id)
                ovm_machine_line = cls.get_ovm_machine_line(report, ovm_machine, cpu_affinity)

                if ovm_machine_line:
                    ovm_machine_line_found = True
                    cpu_pool_line['children'].append(ovm_machine_line)

            if ovm_machine_line_found:
                lines.append(cpu_pool_line)

        return lines

    @classmethod
    def get_ovm_machine_line(cls, report: OvmX86ReportContext, ovm_machine, cpu_affinity):
        """Get report line for ovm machine."""
        if cls._is_microsoft_variant(report):
            return cls._get_ovm_machine_line_microsoft(report, ovm_machine, cpu_affinity)

        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(ovm_machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        is_oakcli_on_machine = bool(
            db.get_related_iter(ovm_machine, paths.ConsolidatedAbstractMachine.to_oakcli_validate),
        )
        cpu = first(
            ovm_machine._related[
                paths.ConsolidatedAbstractMachine.to_cpu_for_virtual_config_via_managing_software_component
            ],
        )
        machine_completeness = ovm_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(ovm_machine)
        ovm_configuration = first(ovm_machine._related[paths.ConsolidatedAbstractMachine.to_ovm_config])
        tags = get_applied_tags_for_model(ovm_machine)
        cpu_configurations = db.get_related_iter(cpu, paths.ConsolidatedCpu.to_cpu_configuration) if cpu else []

        internal_warning = f'{ReportWarning.ODA_SETUP if is_oakcli_on_machine else ""} {ReportWarning.COD if cpu_configurations else ""}'.strip()

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', ovm_machine, get_machine_name_field(ovm_machine)),
                    ReportField(
                        'Virtualization Technology',
                        value=Virtualization.OVM_X86,
                    ),  # TODO: Make it either children or data throughout the code
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=BaseTechnology.get_full_operating_system_name(operating_system),
                    ),  # TODO: Make it either children or data throughout the code
                    ReportField('OVM vCPUs', ovm_machine, 'number_of_logical_processors'),
                    ReportField('OVM cpu affinity', value=cpu_affinity),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    ovm_machine,
                    ReportField('Internal Warnings', value=internal_warning),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_ovm_machine_total_cores,
                                ovm_configuration,
                                cpu,
                            ),
                        ),
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        *report.get_oracle_processors_fields(ovm_machine, Metric.OVM_X86_SUB_CAPACITY.name),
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
                    *report.get_metric_columns(ovm_machine._id, ovm_configuration._id if ovm_configuration else None),
                    *report.get_software_component_counts(ovm_machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def _get_ovm_machine_line_microsoft(cls, report: OvmX86ReportContext, ovm_machine, _cpu_affinity):
        """Get report line for ovm machine (Microsoft SDD variant)."""
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(ovm_machine)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None

        machine_completeness = ovm_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(ovm_machine)
        ovm_configuration = first(ovm_machine._related[paths.ConsolidatedAbstractMachine.to_ovm_config])

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', ovm_machine, get_machine_name_field(ovm_machine)),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[ovm_machine]),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=BaseTechnology.get_full_operating_system_name(operating_system),
                    ),  # TODO: Make it either children or data throughout the code
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    ovm_machine,
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=report_module.environment_designation_virtual_l1_formula
                            if SddReportUtils.is_sql_server_sheet(report)
                            else BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                    ),
                    *report.get_metric_columns(ovm_machine._id),
                    *report.get_metric_columns(ovm_configuration._id) if ovm_configuration else [],
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(ovm_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(ovm_machine),
                        ),
                        ReportField('AD OU', value=report_module.get_ad_ou(ovm_machine)),
                    ),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def get_cpu_pool_line(cls, report: OvmX86ReportContext, cpu_affinity, cpu_affinity_grouped_machines):
        """Get report line for cpu pool."""
        if cls._is_microsoft_variant(report):
            return cls._get_cpu_pool_line_microsoft(report, cpu_affinity, cpu_affinity_grouped_machines)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('CPU Pool', value=cpu_affinity),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL,
                    cpu_affinity,
                    ReportGroup(
                        'Hardware License Calculations',
                        # all cpu_affinity_grouped_machines have the same ovm_x86_pool metric values
                        *report.get_oracle_processors_fields(
                            first(cpu_affinity_grouped_machines),
                            Metric.OVM_X86_POOL.name,
                        ),
                    ),
                ),
            ],
        }

    @classmethod
    def _get_cpu_pool_line_microsoft(cls, report: OvmX86ReportContext, cpu_affinity, _cpu_affinity_grouped_machines):
        """Get report line for cpu pool (Microsoft SDD variant)."""
        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('CPU Pool', value=cpu_affinity),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL,
                    cpu_affinity,
                    ReportGroup(
                        'Hardware License Calculations',
                    ),
                ),
            ],
        }
