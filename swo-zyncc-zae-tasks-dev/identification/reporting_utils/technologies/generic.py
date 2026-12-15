"""Generic virtualization technology helpers for reporting variants."""

from typing import Protocol

from first import first
from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import LineType, MicrosoftReportWarning, SddReportUtils
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.utils import Virtualization
from licensing import metric_functions
from licensing.metrics import get_metric
from shared import consolidated_paths as paths


class GenericMachineReportContext(Protocol):
    """Contract expected from report variants that use generic virtualization technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_physical_machine_line(self, *args, **kwargs) -> dict: ...

    def get_physical_server_line(self, *args, **kwargs) -> dict: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class GenericMachineTechnology:
    """Generic (unclassified) virtualization technology-specific report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: GenericMachineReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @staticmethod
    def get_generic_virtualization_machines_lines(report: GenericMachineReportContext, machines, virtual_configuration):
        """Get generic virtual-machine lines grouped under their physical hosts."""
        if not db.get_related_iter(
            virtual_configuration,
            paths.ConsolidatedVirtualConfiguration.to_generic_virtual_configuration,
        ):
            return []

        from identification.reporting_utils.technologies.physical_machine import PhysicalMachineTechnology

        lines = []
        for machine in machines:
            generic_virtualization_machines = db.get_related_iter(
                machine,
                paths.ConsolidatedAbstractMachine.to_generic_virtualization_machine,
                select_related=[
                    paths.ConsolidatedAbstractMachine.to_cpu,
                    paths.ConsolidatedAbstractMachine.to_db_instance,
                    paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                    paths.ConsolidatedAbstractMachine.to_generic_config,
                    paths.ConsolidatedAbstractMachine.to_licensable_product,
                    paths.ConsolidatedAbstractMachine.to_licensable_unit,
                    paths.ConsolidatedAbstractMachine.to_machine_completeness,
                    paths.ConsolidatedAbstractMachine.to_software_component,
                    paths.ConsolidatedAbstractMachine.to_tag,
                    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                ],
            )
            if GenericMachineTechnology._is_microsoft_variant(report):
                physical_server_line = PhysicalMachineTechnology.get_physical_machine_line(
                    report,
                    machine,
                    include_without_sheet_lines=True,
                )
            else:
                physical_server_line = PhysicalMachineTechnology.get_physical_server_line(
                    report,
                    machine,
                    virtual_configuration,
                )
            report.encountered_abstract_machines.add(machine._id)

            generic_virtualization_machine_lines = []
            for generic_virtualization_machine in generic_virtualization_machines:
                generic_virtualization_machine_line = GenericMachineTechnology.get_generic_virtualization_machine_line(
                    report,
                    generic_virtualization_machine,
                )
                if generic_virtualization_machine_line:
                    report.encountered_abstract_machines.add(generic_virtualization_machine._id)
                    generic_virtualization_machine_lines.append(generic_virtualization_machine_line)

            if physical_server_line is not None and generic_virtualization_machine_lines:
                physical_server_line['children'].extend(generic_virtualization_machine_lines)
            if physical_server_line is not None:
                lines.append(physical_server_line)

        return lines

    @classmethod
    def get_generic_virtualization_machine_line(cls, report: GenericMachineReportContext, machine):
        """Get report line for generic virtual machine and apply oracle classification partitioning metrics."""
        if cls._is_microsoft_variant(report):
            return cls._get_generic_virtualization_machine_line_microsoft(report, machine)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        generic_virtual_configuration = first(machine._related[paths.ConsolidatedAbstractMachine.to_generic_config])

        oracle_classification = (
            generic_virtual_configuration.oracle_classification or infrastructure.OracleClassification.SOFT
        )
        operating_system = BaseTechnology.get_operating_system(machine)
        metric_key = get_metric(f'{oracle_classification}_PARTITIONED_VM', raise_error=True).name
        oracle_processors_fields = []
        if oracle_classification == infrastructure.OracleClassification.HARD:
            oracle_processors_fields = report.get_oracle_processors_fields(machine, metric_key)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', machine, 'hostname'),
                    ReportField('Virtualization Technology', value=Virtualization.UNKNOWN),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=BaseTechnology.get_full_operating_system_name(operating_system),
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    machine,
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_generic_virtualization_machine_total_cores,
                                generic_virtual_configuration,
                            ),
                        ),
                        *oracle_processors_fields,
                    ),
                    *report.get_metric_columns(machine._id),
                    *report.get_software_component_counts(machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def _get_generic_virtualization_machine_line_microsoft(cls, report: GenericMachineReportContext, machine):
        """Get report line for generic virtual machine (Microsoft SDD variant)."""
        report_module = get_report_module(report)

        operating_system = report_module.get_operating_system(machine)
        sheet_related_lines = report.get_sheet_related_lines(machine, operating_system)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None
        if (
            SddReportUtils.is_windows_sheet(report)
            and report_module.get_product_type(operating_system, machine, report.sheet_name) == 'WIN_CLIENT'
        ):
            return None

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', machine, 'hostname'),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[machine]),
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
                    machine,
                    ReportField(
                        'Warnings',
                        value=MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                    ),
                    *report.get_metric_columns(machine._id),
                    *sheet_related_lines,
                ),
            ],
        }
