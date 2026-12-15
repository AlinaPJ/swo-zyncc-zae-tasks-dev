"""Unclassified and hostless virtual-technology machine helpers for reporting variants."""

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
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.reports.microsoft_sdd_report_utils import formulas
from identification.utils import Virtualization, get_applied_tags_for_model
from inventory.utils import get_machine_name_field
from licensing.metrics import Metric
from shared import consolidated_paths as paths

_UNCLASSIFIED_SELECT_RELATED = [
    paths.ConsolidatedAbstractMachine.to_db_completeness,
    paths.ConsolidatedAbstractMachine.to_db_instance,
    paths.ConsolidatedAbstractMachine.to_fmw_completeness,
    paths.ConsolidatedAbstractMachine.to_licensable_product,
    paths.ConsolidatedAbstractMachine.to_licensable_unit,
    paths.ConsolidatedAbstractMachine.to_machine_completeness,
    paths.ConsolidatedAbstractMachine.to_software_component,
    paths.ConsolidatedAbstractMachine.to_tag,
]

_VIRTUAL_TECHNOLOGY_SELECT_RELATED = [
    *_UNCLASSIFIED_SELECT_RELATED,
    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_hyperv_config,
]

_MICROSOFT_SELECT_RELATED = [
    *_UNCLASSIFIED_SELECT_RELATED,
    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_hyperv_config,
    paths.ConsolidatedAbstractMachine.to_kvm_config,
    paths.ConsolidatedAbstractMachine.to_zone_config,
    paths.ConsolidatedAbstractMachine.to_ldom_config,
    paths.ConsolidatedAbstractMachine.to_lpar_config,
    paths.ConsolidatedAbstractMachine.to_cloud_config,
]


class UnclassifiedMachineReportContext(Protocol):
    """Contract expected from report variants that use unclassified machine technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class UnclassifiedMachineTechnology:
    """Unclassified and hostless virtual-technology machine report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: UnclassifiedMachineReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    # Unclassified machines with virtual technology on them
    @classmethod
    def get_unclassified_virtual_technology_machines_lines(cls, report: UnclassifiedMachineReportContext):
        """Get lines for unclassified machines with virtual technology on them.

        Unclassified machines are those which are not a part of any known infrastructure.
        """
        if cls._is_microsoft_variant(report):
            select_related = _MICROSOFT_SELECT_RELATED
        else:
            select_related = _VIRTUAL_TECHNOLOGY_SELECT_RELATED

        lines = []
        machines = db.filter_iter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__notin=tuple(report.encountered_abstract_machines),
            **{paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual: True},
            select_related=select_related,
        )

        for machine in machines:
            report.encountered_abstract_machines.add(machine._id)
            line = cls.get_unclassified_virtual_technology_machine_line(report, machine)
            if line:
                lines.append(line)

        return lines

    @classmethod
    def get_unclassified_virtual_technology_machine_line(cls, report: UnclassifiedMachineReportContext, machine):
        """Get report line for unclassified machine with virtual technology on it."""
        if cls._is_microsoft_variant(report):
            return cls._get_unclassified_virtual_technology_machine_line_microsoft(report, machine)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        report_module = get_report_module(report)
        is_oakcli_on_machine = False
        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = BaseTechnology.get_operating_system(machine)
        virtual_configuration = first(
            machine._related[paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual],
        )
        tags = get_applied_tags_for_model(machine)

        if machine._related[paths.ConsolidatedAbstractMachine.to_hyperv_config]:
            virtualization = Virtualization.HYPER_V
        elif db.get_related_iter(virtual_configuration, paths.ConsolidatedVirtualConfiguration.to_hvm_configuration):
            virtualization = Virtualization.HVM
            is_oakcli_on_machine = bool(
                db.get_related_iter(machine, paths.ConsolidatedAbstractMachine.to_oakcli_validate),
            )
        elif db.get_related_iter(virtual_configuration, paths.ConsolidatedVirtualConfiguration.to_vmware_configuration):
            virtualization = Virtualization.VMWARE
        elif db.get_related_iter(virtual_configuration, paths.ConsolidatedVirtualConfiguration.to_ovm_configuration):
            virtualization = Virtualization.OVM_X86
        else:
            virtualization = Virtualization.UNKNOWN

        if virtualization in [Virtualization.HVM, Virtualization.OVM_X86, Virtualization.UNKNOWN]:
            number_of_logical_processors = machine.number_of_logical_processors
        else:
            number_of_logical_processors = None

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', machine, get_machine_name_field(machine)),
                    ReportField('Virtualization Technology', value=virtualization),
                    ReportField('OVM vCPUs', value=number_of_logical_processors),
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
                    ReportField('Warnings', value=ReportWarning.ODA_SETUP if is_oakcli_on_machine else None),
                    ReportGroup(
                        'Hardware License Calculations',
                        *report.get_oracle_processors_fields(machine, Metric.FLOATING_MACHINE_HOST.name),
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
                    *report.get_metric_columns(machine._id, virtual_configuration._id),
                    *report.get_software_component_counts(machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def _get_unclassified_virtual_technology_machine_line_microsoft(cls, report, machine):
        """Get report line for unclassified virtual-technology machine (Microsoft SDD variant)."""
        report_module = get_report_module(report)

        operating_system = report_module.get_operating_system(machine)
        product_type = report_module.get_product_type(operating_system, machine, report.sheet_name)
        sheet_related_lines = report.get_sheet_related_lines(machine, operating_system)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None
        if SddReportUtils.is_windows_sheet(report) and product_type == 'WIN_CLIENT':
            return None

        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        virtual_configuration = first(
            machine._related[paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual],
        )

        any_unknown_sql_edition = report_module.has_unknown_sql_edition(machine)

        windows_sheet_lines = formulas.vm_windows_groups() if SddReportUtils.is_windows_sheet(report) else []
        sql_server_sheet_lines = (
            formulas.vm_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(report) else []
        )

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
                        MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                        if any_unknown_sql_edition and SddReportUtils.is_sql_server_sheet(report)
                        else None,
                        MicrosoftReportWarning.MISSING_HARDWARE_DETAILS,
                        MicrosoftReportWarning.DC_ON_VM
                        if report_module.get_product_type(operating_system, machine, report.sheet_name) == 'WIN_SVR_DC'
                        else None,
                    ],
                ),
            )
            or None
        )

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
                    ReportField('vCPUs', value=machine.number_of_logical_processors),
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
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=report_module.get_count_in_review(machine)),
                    ReportField(
                        'Last Successful Discovery',
                        value=report_module.get_last_successful_discovery(machine),
                    ),
                    ReportField('AD OU', value=report_module.get_ad_ou(machine)),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    machine,
                    ReportField('Warnings', value=warning),
                    ReportGroup(
                        'Hardware License Calculations',
                    ),
                    *report.get_metric_columns(machine._id),
                    *report.get_metric_columns(virtual_configuration._id),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *sheet_related_lines,
                ),
            ],
        }

    # Unclassified machines (no known infrastructure at all)
    @classmethod
    def get_unclassified_machines_lines(cls, report: UnclassifiedMachineReportContext):
        """Get lines for unclassified machines (machines which are not part of any known infrastructure)."""
        if cls._is_microsoft_variant(report):
            select_related = _MICROSOFT_SELECT_RELATED
        else:
            select_related = _UNCLASSIFIED_SELECT_RELATED

        lines = []
        machines = db.filter_iter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__notin=tuple(report.encountered_abstract_machines),
            select_related=select_related,
        )

        for machine in machines:
            line = cls.get_unclassified_machine_line(report, machine)
            if line:
                lines.append(line)

        return lines

    @classmethod
    def get_unclassified_machine_line(cls, report: UnclassifiedMachineReportContext, machine):
        """Get report line for unclassified machine (machine which is not part of any known infrastructure)."""
        if cls._is_microsoft_variant(report):
            return cls._get_unclassified_machine_line_microsoft(report, machine)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        if (report.sheet_type != 'Complete' or report.report == 'licensing') and not sheet_related_lines:
            return None

        report_module = get_report_module(report)
        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = BaseTechnology.get_operating_system(machine)
        tags = get_applied_tags_for_model(machine)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Physical Machine', machine, 'hostname'),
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
                    LineType.UNCLASSIFIED,
                    machine,
                    ReportGroup(
                        'Hardware License Calculations',
                        *report.get_oracle_processors_fields(machine, Metric.FLOATING_MACHINE_HOST.name),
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
                    *report.get_metric_columns(machine._id),
                    *report.get_software_component_counts(machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def _get_unclassified_machine_line_microsoft(cls, report, machine):
        """Get report line for unclassified machine (Microsoft SDD variant)."""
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

        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]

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
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                        if any_unknown_sql_edition and SddReportUtils.is_sql_server_sheet(report)
                        else None,
                        MicrosoftReportWarning.MISSING_HARDWARE_DETAILS,
                    ],
                ),
            )
            or None
        )

        windows_sheet_lines = formulas.vm_windows_groups() if SddReportUtils.is_windows_sheet(report) else []
        sql_server_sheet_lines = (
            formulas.vm_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(report) else []
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', machine, 'hostname'),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[machine]),
                    ReportField('vCPUs', value=machine.number_of_logical_processors),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField(
                        'Environment Designation',
                        value=report_module.environment_designation_physical_unknown_formula
                        if SddReportUtils.is_sql_server_sheet(report)
                        else BaseTechnology.join_model_field_values(machine_completeness, 'env') or 'Production',
                    ),
                ),
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=report_module.get_count_in_review(machine)),
                    ReportField(
                        'Last Successful Discovery',
                        value=report_module.get_last_successful_discovery(machine),
                    ),
                    ReportField('AD OU', value=report_module.get_ad_ou(machine)),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.UNCLASSIFIED,
                    machine,
                    ReportField('Warnings', value=warning),
                    ReportGroup(
                        'Hardware License Calculations',
                    ),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *report.get_metric_columns(machine._id),
                    *sheet_related_lines,
                ),
            ],
        }
