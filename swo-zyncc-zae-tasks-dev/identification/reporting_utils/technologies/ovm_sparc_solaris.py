"""OVM Sparc (LDOM) and Solaris Zone technology helpers for reporting variants."""

from typing import Protocol

from first import first

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    ReportWarning,
    SddReportUtils,
    group_zone_configurations_by_zone_pool_configuration,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.utils import Virtualization, get_applied_tags_for_model
from licensing import metric_functions
from licensing.metrics import Metric
from shared import consolidated_paths as paths


class OvmSparcSolarisReportContext(Protocol):
    """Contract expected from report variants that use OVM Sparc/Solaris Zone technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class OvmSparcSolarisTechnology:
    """OVM Sparc (LDOM) and Solaris Zone-specific report logic.

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: OvmSparcSolarisReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @staticmethod
    def get_ldom_machines_lines(report: OvmSparcSolarisReportContext, primary_ldom_machine):
        """Get lines for ovm sparc (ldom) machines.

        Args:
            report: Report context required for report helper methods.
            primary_ldom_machine (class): abstract machine object, which is primary ldom machine.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        # Note that this list contains also the primary ldom machine
        # TODO: add filter for not encountered machines
        ldom_machines = db.get_related_iter(
            primary_ldom_machine,
            paths.ConsolidatedAbstractMachine.to_ldom_abstract_machine,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_zone_config,
            ],
        )

        lines = []
        for ldom_machine in ldom_machines:
            # Since zone configuration can also be on the primary ldom machine,
            # add ldom machine to report.encountered_abstract_machines only if there is no zone configuration
            if not ldom_machine._related[paths.ConsolidatedAbstractMachine.to_zone_config]:
                report.encountered_abstract_machines.add(ldom_machine._id)

            has_solaris_zone = bool(ldom_machine._related[paths.ConsolidatedAbstractMachine.to_zone_config])
            ldom_machine_line = OvmSparcSolarisTechnology.get_ldom_machine_line(
                report,
                ldom_machine,
                has_solaris_zone,
            )

            if ldom_machine_line:
                solaris_zone_machine_lines = (
                    OvmSparcSolarisTechnology.get_solaris_zone_machines_lines(report, ldom_machine)
                    if has_solaris_zone
                    else []
                )
                ldom_machine_line['children'].extend(solaris_zone_machine_lines)
                lines.append(ldom_machine_line)

        return lines

    @staticmethod
    def get_ldom_machine_line(report: OvmSparcSolarisReportContext, ldom_machine, has_solaris_zone):
        """Get report line for abstract machine which is ovm sparc (ldom) machine."""
        if OvmSparcSolarisTechnology._is_microsoft_variant(report):
            return OvmSparcSolarisTechnology._get_ldom_machine_line_microsoft(
                report,
                ldom_machine,
                has_solaris_zone,
            )

        sheet_related_lines = report.get_sheet_related_lines(ldom_machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        report_module = get_report_module(report)
        cpu = first(ldom_machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
        ldom_configuration = first(ldom_machine._related[paths.ConsolidatedAbstractMachine.to_ldom_config])
        machine_completeness = ldom_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(ldom_machine)
        tags = get_applied_tags_for_model(ldom_machine)

        primary_capping_warning = bool(
            ldom_configuration.name == 'primary'
            and ldom_configuration.cpu == 'whole-core'
            and ldom_configuration.max_cores,
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', ldom_machine, 'hostname'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    ldom_machine,
                    ReportField(
                        'Internal Warnings',
                        value=ReportWarning.PRIMARY_LDOM_CAPPING if primary_capping_warning else None,
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', value=Virtualization.LDOM),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=BaseTechnology.get_full_operating_system_name(operating_system),
                        ),
                        ReportField('LDOM Max Cores', ldom_configuration, 'max_cores'),
                        ReportField('OVM vCPUs', ldom_machine, 'number_of_logical_processors'),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_ldom_machine_total_cores,
                                ldom_configuration,
                            ),
                        ),
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        *report.get_oracle_processors_fields(ldom_machine, Metric.OVM_SPARC_SUB_CAPACITY.name),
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
                    *report.get_metric_columns(ldom_machine._id, ldom_configuration._id),
                    *(report.get_software_component_counts(ldom_machine) if not has_solaris_zone else []),
                ),
                # To avoid duplicates, do not get db instances on ldoms if there is a solaris zone.
                # The same db instances are already shown on solaris zones in get_solaris_zone_machine_line.
                *(sheet_related_lines if not has_solaris_zone else []),
            ],
        }

    @staticmethod
    def _get_ldom_machine_line_microsoft(report: OvmSparcSolarisReportContext, ldom_machine, has_solaris_zone):
        """Get report line for abstract machine which is ovm sparc (ldom) machine (Microsoft SDD variant)."""
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(ldom_machine)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None

        ldom_configuration = first(ldom_machine._related[paths.ConsolidatedAbstractMachine.to_ldom_config])
        machine_completeness = ldom_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(ldom_machine)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', ldom_machine, 'hostname'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    ldom_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[ldom_machine]),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=BaseTechnology.get_full_operating_system_name(operating_system),
                        ),
                    ),
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=report_module.environment_designation_virtual_l1_formula
                            if SddReportUtils.is_sql_server_sheet(report)
                            else BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                    ),
                    *report.get_metric_columns(ldom_machine._id),
                    *report.get_metric_columns(ldom_configuration._id),
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(ldom_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(ldom_machine),
                        ),
                        ReportField('AD OU', value=report_module.get_ad_ou(ldom_machine)),
                    ),
                ),
                # To avoid duplicates, do not get db instances on ldoms if there is a solaris zone.
                # The same db instances are already shown on solaris zones in get_solaris_zone_machine_line.
                *(sheet_related_lines if not has_solaris_zone else []),
            ],
        }

    @staticmethod
    def get_solaris_zone_machines_lines(report: OvmSparcSolarisReportContext, global_zone_machine):
        """Get lines for solaris zone machines (either with pset / zone pool configuration or without).

        Args:
            report: Report context required for report helper methods.
            global_zone_machine (class): abstract machine object, which is global solaris zone machine.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        # Currently solaris zone infrastructure can be either standalone or part of ldom infrastructure. For the second case
        # the solaris zone machine is considered to be virtual server L2 (second level of virtualization)
        is_virtual_level_two = bool(global_zone_machine._related[paths.ConsolidatedAbstractMachine.to_ldom_config])
        zone_configurations = db.get_related(
            global_zone_machine,
            paths.ConsolidatedAbstractMachine.to_zone_config_via_software_component,
            select_related=[
                paths.ConsolidatedZoneConfiguration.to_zone_pool_configuration,
            ],
        )

        lines = []
        for (
            zone_pool_configuration,
            grouped_zone_configurations,
        ) in group_zone_configurations_by_zone_pool_configuration(zone_configurations):
            if zone_pool_configuration:
                try:
                    pset_configuration = db.get_one_related(
                        zone_pool_configuration,
                        paths.ConsolidatedZonePoolConfiguration.to_pset_configuration,
                    )
                except ObjectDoesNotExist:
                    pset_configuration = None
                zone_pool_configuration_line = OvmSparcSolarisTechnology.get_solaris_zone_pool_configuration_line(
                    report,
                    zone_pool_configuration,
                    pset_configuration,
                )
                lines.append(zone_pool_configuration_line)
            else:
                pset_configuration = None

            zone_machine_line_found = False
            for zone_configuration in grouped_zone_configurations:
                zone_machines = db.get_related_iter(
                    zone_configuration,
                    paths.ConsolidatedZoneConfiguration.to_abstract_machine,
                    _id__notin=tuple(report.encountered_abstract_machines),
                    select_related=[
                        paths.ConsolidatedAbstractMachine.to_cpu,
                        paths.ConsolidatedAbstractMachine.to_db_completeness,
                        paths.ConsolidatedAbstractMachine.to_db_instance,
                        paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                        paths.ConsolidatedAbstractMachine.to_licensable_product,
                        paths.ConsolidatedAbstractMachine.to_licensable_unit,
                        paths.ConsolidatedAbstractMachine.to_software_component,
                        paths.ConsolidatedAbstractMachine.to_machine_completeness,
                        paths.ConsolidatedAbstractMachine.to_tag,
                    ],
                )

                for zone_machine in zone_machines:
                    report.encountered_abstract_machines.add(zone_machine._id)
                    zone_machine_line = OvmSparcSolarisTechnology.get_solaris_zone_machine_line(
                        report,
                        zone_machine,
                        zone_configuration,
                        pset_configuration,
                        is_virtual_level_two,
                    )

                    if zone_machine_line:
                        zone_machine_line_found = True
                        if zone_pool_configuration:
                            zone_pool_configuration_line['children'].append(zone_machine_line)
                        else:
                            lines.append(zone_machine_line)

            # Remove zone pool configuration line if zone machines were not found in this zone pool
            if zone_pool_configuration and not zone_machine_line_found:
                lines.pop()

        return lines

    @staticmethod
    def get_solaris_zone_pool_configuration_line(
        report: OvmSparcSolarisReportContext,
        zone_pool_configuration,
        pset_configuration,
    ):
        """Get report line for solaris zone pool configuration."""
        if OvmSparcSolarisTechnology._is_microsoft_variant(report):
            return OvmSparcSolarisTechnology._get_solaris_zone_pool_configuration_line_microsoft(
                report,
                zone_pool_configuration,
                pset_configuration,
            )

        report_module = get_report_module(report)

        if zone_pool_configuration.pool_name is not None:
            pool_name = zone_pool_configuration.pool_name
        elif pset_configuration and pset_configuration.name is not None:
            pool_name = pset_configuration.name
        else:
            pool_name = None

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('CPU Pool', value=pool_name),
                    ReportField(
                        'Active CPUs in Pool',
                        value=pset_configuration.max
                        if pset_configuration and pset_configuration.max != report_module.MAX_PSET
                        else None,
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL_2,
                    zone_pool_configuration,
                    ReportGroup(
                        'Hardware Inventory Details',
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        *report.get_oracle_processors_fields(
                            first(
                                db.get_related_iter(
                                    zone_pool_configuration,
                                    paths.ConsolidatedZonePoolConfiguration.to_abstract_machine,
                                    select_related=[paths.ConsolidatedAbstractMachine.to_licensable_unit],
                                ),
                            ),
                            Metric.SOLARIS_ZONE_PSET.name,
                        ),
                    ),
                ),
            ],
        }

    @staticmethod
    def _get_solaris_zone_pool_configuration_line_microsoft(
        report: OvmSparcSolarisReportContext,
        zone_pool_configuration,
        pset_configuration,
    ):
        """Get report line for solaris zone pool configuration (Microsoft SDD variant)."""
        if zone_pool_configuration.pool_name is not None:
            pool_name = zone_pool_configuration.pool_name
        elif pset_configuration and pset_configuration.name is not None:
            pool_name = pset_configuration.name
        else:
            pool_name = None

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('CPU Pool', value=pool_name),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CPU_POOL_2,
                    zone_pool_configuration,
                ),
            ],
        }

    @staticmethod
    def get_solaris_zone_machine_line(
        report: OvmSparcSolarisReportContext,
        zone_machine,
        zone_configuration,
        pset_configuration,
        is_virtual_level_two,
    ):
        """Get report line for solaris zone machine."""
        if OvmSparcSolarisTechnology._is_microsoft_variant(report):
            return OvmSparcSolarisTechnology._get_solaris_zone_machine_line_microsoft(
                report,
                zone_machine,
                zone_configuration,
                pset_configuration,
                is_virtual_level_two,
            )

        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(zone_machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        if is_virtual_level_two:
            cpu = first(
                db.get_related_iter(
                    zone_machine,
                    paths.ConsolidatedAbstractMachine.to_cpu_for_zone_via_managing_software_component_and_ldom,
                ),
            )
        else:
            cpu = first(
                db.get_related_iter(
                    zone_machine,
                    paths.ConsolidatedAbstractMachine.to_cpu_for_zone_via_managing_software_component,
                ),
            )
        machine_completeness = zone_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(zone_machine)
        tags = get_applied_tags_for_model(zone_machine)
        machine_type = LineType.VIRTUAL_SERVER_L2 if is_virtual_level_two else LineType.VIRTUAL_SERVER_L1

        if zone_configuration.capped_cpus is not None or zone_configuration.capped_cores is not None:
            total_cores_field = [
                ReportField(
                    'Total Cores',
                    **BaseTechnology.get_metric_function_data(
                        metric_functions.get_solaris_zone_capped_machine_total_cores,
                        zone_configuration,
                        cpu,
                    ),
                ),
            ]
            metric_key = Metric.SOLARIS_CAPPED_ZONE.name

        else:
            total_cores_field = []
            metric_key = None

        global_capping_warning = False
        if zone_configuration.zone_name == 'global' and (
            zone_configuration.capped_cpus
            or (pset_configuration and pset_configuration.max and pset_configuration.max != report_module.MAX_PSET)
        ):
            global_capping_warning = True

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField(machine_type, zone_configuration, 'zone_name'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    machine_type,
                    zone_machine,
                    ReportField(
                        'Internal Warnings',
                        value=ReportWarning.GLOBAL_ZONE_CAPPING if global_capping_warning else None,
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', value=Virtualization.SOLARIS_ZONE),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=BaseTechnology.get_full_operating_system_name(operating_system),
                        ),
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Capped Cpus ncpu', zone_configuration, 'capped_cpus'),
                        ReportField(
                            'Assigned Threads',
                            value=pset_configuration.max
                            if pset_configuration and pset_configuration.max != report_module.MAX_PSET
                            else None,
                        ),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        *total_cores_field,
                        ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                        *report.get_oracle_processors_fields(zone_machine, metric_key),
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
                    *report.get_metric_columns(
                        zone_machine._id,
                        zone_configuration._id,
                        pset_configuration._id if pset_configuration else None,
                    ),
                    *report.get_software_component_counts(zone_machine),
                ),
                *sheet_related_lines,
            ],
        }

    @staticmethod
    def _get_solaris_zone_machine_line_microsoft(
        report: OvmSparcSolarisReportContext,
        zone_machine,
        zone_configuration,
        pset_configuration,
        is_virtual_level_two,
    ):
        """Get report line for solaris zone machine (Microsoft SDD variant)."""
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(zone_machine)
        if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
            return None

        if is_virtual_level_two:
            cpu = first(
                db.get_related_iter(
                    zone_machine,
                    paths.ConsolidatedAbstractMachine.to_cpu_for_zone_via_managing_software_component_and_ldom,
                ),
            )
        else:
            cpu = first(
                db.get_related_iter(
                    zone_machine,
                    paths.ConsolidatedAbstractMachine.to_cpu_for_zone_via_managing_software_component,
                ),
            )
        machine_completeness = zone_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(zone_machine)
        machine_type = LineType.VIRTUAL_SERVER_L2 if is_virtual_level_two else LineType.VIRTUAL_SERVER_L1

        if zone_configuration.capped_cpus is None:
            total_cores_field = [
                ReportField(
                    'Total Cores',
                    **BaseTechnology.get_metric_function_data(
                        metric_functions.get_solaris_zone_pset_machine_total_cores,
                        pset_configuration,
                        cpu,
                    ),
                ),
                ReportField(
                    'Minimum number of licensable physical cores',
                    **report_module.get_minimum_number_of_licensable_physical_cores(
                        **BaseTechnology.get_metric_function_data(
                            metric_functions.get_solaris_zone_pset_machine_total_cores,
                            pset_configuration,
                            cpu,
                        ),
                        sheet_name=report.sheet_name,
                        number_of_cpus=getattr(zone_machine, 'number_of_cpus', None),
                        product_type=report_module.get_product_type(operating_system, zone_machine, report.sheet_name),
                    ),
                ),
            ]

        else:
            # zone_configuration.capped_cpus is not None
            total_cores_field = [
                ReportField(
                    'Total Cores',
                    **BaseTechnology.get_metric_function_data(
                        metric_functions.get_solaris_zone_capped_machine_total_cores,
                        zone_configuration,
                        cpu,
                    ),
                ),
                ReportField(
                    'Minimum number of licensable physical cores',
                    **report_module.get_minimum_number_of_licensable_physical_cores(
                        **BaseTechnology.get_metric_function_data(
                            metric_functions.get_solaris_zone_capped_machine_total_cores,
                            zone_configuration,
                            cpu,
                        ),
                        sheet_name=report.sheet_name,
                        number_of_cpus=getattr(zone_machine, 'number_of_cpus', None),
                        product_type=report_module.get_product_type(operating_system, zone_machine, report.sheet_name),
                    ),
                ),
            ]

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField(machine_type, zone_configuration, 'zone_name'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    machine_type,
                    zone_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[zone_machine]),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=BaseTechnology.get_full_operating_system_name(operating_system),
                        ),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        *total_cores_field,
                    ),
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=report_module.environment_designation_virtual_l1_formula
                            if SddReportUtils.is_sql_server_sheet(report)
                            else BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                    ),
                    *report.get_metric_columns(zone_machine._id),
                    *report.get_metric_columns(zone_configuration._id),
                    *report.get_metric_columns(pset_configuration._id) if pset_configuration else [],
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(zone_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(zone_machine),
                        ),
                        ReportField('AD OU', value=report_module.get_ad_ou(zone_machine)),
                    ),
                ),
                *sheet_related_lines,
            ],
        }
