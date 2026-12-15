from itertools import groupby
from typing import Any, Protocol

from first import first
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    SddReportUtils,
    get_ad_ou,
    get_count_in_review,
    get_last_successful_discovery,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import get_report_module
from identification.utils import Virtualization, get_applied_tags_for_model
from inventory.utils import get_machine_name_field
from licensing import metric_functions
from licensing.metrics import Metric
from shared import consolidated_paths as paths


def get_count_in_review_for_report(report_module, kvm_machine):
    """Use a report-specific Count in Review helper when one is available."""
    report_get_count_in_review = getattr(report_module, 'get_count_in_review', get_count_in_review)
    return report_get_count_in_review(kvm_machine)


class OracleLinuxKvmReportContext(Protocol):
    """Contract expected from report variants that use Oracle Linux KVM logic."""

    encountered_abstract_machines: set
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_machine_environment_designation(self, *args, **kwargs) -> Any: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_metric_function_data(self, *args, **kwargs) -> dict: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_operating_system(self, *args, **kwargs) -> Any: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...

    def get_full_operating_system_name(self, *args, **kwargs) -> str: ...


class OracleLinuxKvmTechnology:
    """Oracle Linux KVM reporting logic.

    These methods are intended to be called directly as a technology service with
    the report instance passed explicitly.
    """

    @staticmethod
    def get_kvm_machines(machine, select_related):
        """Get the KVM machines from the KVM manager software component."""
        try:
            kvm_manager_software_component = db.get_one_related(
                machine,
                paths.ConsolidatedAbstractMachine.to_software_component,  # TODO: Update to centralized path
                name='linux',
                publisher='oracle',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            )
        except ObjectDoesNotExist:
            return []

        kvm_machines = db.get_related(
            kvm_manager_software_component,
            paths.ConsolidatedSoftwareComponent.to_managed_abstract_machine,
            select_related=select_related,
        )

        return kvm_machines

    @staticmethod
    def has_kvm_configuration(machine):
        """Check if a machine has a related KVM configuration."""
        return bool(first(machine._related.get(paths.ConsolidatedAbstractMachine.to_kvm_config, [])))

    @classmethod
    def mark_host_encountered_if_no_kvm(cls, report: OracleLinuxKvmReportContext, machine):
        """Mark host as encountered only when it has no KVM configuration.

        KVM hosts are marked later while building KVM-specific hierarchy.
        """
        if not cls.has_kvm_configuration(machine):
            report.encountered_abstract_machines.add(machine._id)

    @classmethod
    def extend_physical_line_with_kvm(cls, report: OracleLinuxKvmReportContext, machine, physical_line):
        """Append KVM virtual machine lines to a physical line.

        Returns:
            tuple[dict, bool]: (updated physical line, whether KVM lines were found)
        """
        kvm_machines_lines = cls.get_kvm_machines_lines(report, machine)
        if kvm_machines_lines:
            physical_line['children'].extend(kvm_machines_lines)
            return physical_line, True

        return physical_line, False

    @staticmethod
    def get_olkvm_cluster_tag(machine):
        """Return OLKVM cluster tag for a machine if it is an OLKVM cluster host."""
        tags = db.get_related(
            machine,
            paths.ConsolidatedAbstractMachine.to_tag,
            key='cluster_name',
        )
        if not tags:
            return None

        has_oracle_linux = bool(
            db.get_related(
                machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                name='linux',
                publisher='oracle',
                type=SoftwareComponentType.OPERATING_SYSTEM,
            ),
        )
        if not has_oracle_linux:
            return None

        return tags[0]

    @classmethod
    def get_olkvm_cluster_line_for_machine(cls, report: OracleLinuxKvmReportContext, machine):
        """Get OLKVM cluster line and machines to skip for a cluster host machine.

        Returns:
            tuple[dict | None, list]: cluster line (if applicable), machines to skip.
        """
        tag = cls.get_olkvm_cluster_tag(machine)
        if not tag:
            return None, []

        return cls.get_olkvm_cluster_line(report, tag)

    # SDD Logic

    @classmethod
    def get_kvm_machines_lines(cls, report: OracleLinuxKvmReportContext, machine):
        """Get lines for Oracle Linux KVM machines hosted on the given physical machine.

        Args:
            report: Report context required for report helper methods.
            machine: AbstractMachine acting as the KVM host.

        Returns:
            list: report lines for each KVM guest.

        """
        # Variant difference: SDD and MS SDD use different select_related paths.

        if hasattr(report, 'sheet_type'):
            select_related = [
                paths.ConsolidatedAbstractMachine.to_cpu_for_virtual_config_via_managing_software_component,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
            ]
        else:
            select_related = [
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_hyperv_config,
                paths.ConsolidatedAbstractMachine.to_zone_config,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_lpar_config,
                paths.ConsolidatedAbstractMachine.to_cloud_config,
                paths.ConsolidatedAbstractMachine.to_tag,
            ]

        kvm_machines = cls.get_kvm_machines(machine, select_related=select_related)

        lines = []
        for cpu_affinity, cpu_affinity_grouped_machines in cls.group_by_cpu_affinity(
            kvm_machines,
            machine_type='kvm',
        ):
            cpu_affinity_grouped_machines = list(cpu_affinity_grouped_machines)
            for kvm_machine in cpu_affinity_grouped_machines:
                report.encountered_abstract_machines.add(kvm_machine._id)
                kvm_machine_line = cls.get_kvm_machine_line(report, kvm_machine, cpu_affinity)

                if kvm_machine_line:
                    lines.append(kvm_machine_line)

        return lines

    @classmethod
    def get_kvm_machine_line(
        cls,
        report: OracleLinuxKvmReportContext,
        kvm_machine,
        cpu_affinity,
    ):
        """Get the report line for a single Oracle Linux KVM guest machine.

        Args:
            report: Report context required for report helper methods.
            kvm_machine: AbstractMachine representing the KVM guest.
            cpu_affinity: cpu_affinity value from the KvmConfiguration.

        Returns:
            dict | None: report line dict, or None if the machine should be skipped.

        """
        sheet_related_lines = report.get_sheet_related_lines(kvm_machine)
        report_module = get_report_module(report)

        if hasattr(report, 'sheet_type'):
            if report.sheet_type != 'Complete' and not sheet_related_lines:
                return None

            cpu = first(
                kvm_machine._related[
                    paths.ConsolidatedAbstractMachine.to_cpu_for_virtual_config_via_managing_software_component
                ],
            )
            operating_system = report.get_operating_system(kvm_machine)
            kvm_configuration = first(kvm_machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config])
            tags = get_applied_tags_for_model(kvm_machine)

            return {
                'data': [
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtual Machine L1', kvm_machine, get_machine_name_field(kvm_machine)),
                        ReportField('Virtualization Technology', value=Virtualization.OLKVM),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=report.get_full_operating_system_name(operating_system),
                        ),
                        ReportField('OVM vCPUs', kvm_machine, 'number_of_logical_processors'),
                        ReportField('OVM cpu affinity', value=cpu_affinity),
                    ),
                ],
                'children': [
                    *report.get_linetype_line(
                        LineType.VIRTUAL_SERVER_L1,
                        kvm_machine,
                        ReportGroup(
                            'Hardware License Calculations',
                            ReportField(
                                'Total Cores',
                                **report.get_metric_function_data(
                                    metric_functions.get_kvm_machine_total_cores,
                                    kvm_configuration,
                                    cpu,
                                ),
                            ),
                            ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                            *report.get_oracle_processors_fields(
                                kvm_machine,
                                Metric.ORACLE_LINUX_KVM_SUB_CAPACITY.name,
                            ),
                        ),
                        ReportGroup(
                            'Non System Data',
                            ReportField(
                                'Environment Designation',
                                value=report.get_machine_environment_designation(kvm_machine),
                            ),
                            ReportField(
                                'Tags',
                                value=render_tags_as_string(tags),
                                conflicted=report_module.tags_have_conflicts(tags),
                            ),
                        ),
                        *report.get_metric_columns(
                            kvm_machine._id,
                            kvm_configuration._id if kvm_configuration else None,
                        ),
                        *report.get_software_component_counts(kvm_machine),
                    ),
                    *sheet_related_lines,
                ],
            }

        else:
            if not SddReportUtils.is_windows_sheet(report) and not sheet_related_lines:
                return None

            operating_system = report.get_operating_system(kvm_machine)
            kvm_configuration = first(kvm_machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config])

            return {
                'data': [
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtual Machine L1', kvm_machine, get_machine_name_field(kvm_machine)),
                        ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[kvm_machine]),
                        ReportField(
                            'Operating System',
                            operating_system,
                            'name',
                            value=report.get_full_operating_system_name(operating_system),
                        ),
                    ),
                ],
                'children': [
                    *report.get_linetype_line(
                        LineType.VIRTUAL_SERVER_L1,
                        kvm_machine,
                        ReportGroup(
                            'Machine Scope',
                            ReportField(
                                'Environment Designation',
                                value=report.get_machine_environment_designation(kvm_machine)
                                or (
                                    report_module.environment_designation_virtual_l1_formula
                                    if SddReportUtils.is_sql_server_sheet(report)
                                    else 'Production'
                                ),
                            ),
                        ),
                        *(
                            [
                                ReportGroup(
                                    'Non System Data',
                                    ReportField('Application Supported'),
                                    ReportField('Unique Users Able to Access (for Server/CAL Calculations)'),
                                    ReportField('Licensable'),
                                ),
                            ]
                            if SddReportUtils.is_sql_server_sheet(report)
                            else []
                        ),
                        *report.get_metric_columns(kvm_machine._id),
                        *report.get_metric_columns(kvm_configuration._id) if kvm_configuration else [],
                        ReportGroup(
                            'Inventory Data',
                            ReportField(
                                'Count in Review',
                                value=get_count_in_review_for_report(report_module, kvm_machine),
                            ),
                            ReportField('Last Successful Discovery', value=get_last_successful_discovery(kvm_machine)),
                            ReportField('AD OU', value=get_ad_ou(kvm_machine)),
                        ),
                        *sheet_related_lines,
                    ),
                ],
            }

    @classmethod
    def get_olkvm_cluster_line(cls, report: OracleLinuxKvmReportContext, tag):
        """Get the cluster-level report line for an OLKVM cluster tag.

        Args:
            report: Report context required for report helper methods.
            tag: ConsolidatedTag with key='cluster_name' identifying the cluster.

        Returns:
            tuple[dict, list]: (cluster_line, machines_to_be_skipped)

        """
        machines_to_be_skipped = []

        machines = db.get_related(
            tag,
            paths.ConsolidatedTag.to_abstract_machine,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_ldom_config,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_licensable_unit,
                paths.ConsolidatedAbstractMachine.to_lpar_config,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_ovm_config,
                paths.ConsolidatedAbstractMachine.to_kvm_config,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
                paths.ConsolidatedAbstractMachine.to_vmware_config_from_host,
                paths.ConsolidatedAbstractMachine.to_zone_config,
            ],
        )

        olkvm_cluster_line = {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Cluster', value=tag.value),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CLUSTER,
                    tag,
                ),
            ],
        }

        from identification.reporting_utils.technologies.physical_machine import PhysicalMachineTechnology

        for machine in machines:
            physical_server_line = PhysicalMachineTechnology.get_physical_server_line(report, machine)
            kvm_machines_lines = cls.get_kvm_machines_lines(report, machine)

            physical_server_line['children'].extend(
                [
                    *kvm_machines_lines,
                ],
            )

            olkvm_cluster_line['children'].extend(
                [
                    physical_server_line,
                ],
            )

            machines_to_be_skipped.append(machine)
            virtual_machines = db.get_related(
                machine,
                paths.ConsolidatedSoftwareComponent.to_managed_abstract_machine,
                **{paths.ConsolidatedAbstractMachine.to_kvm_config: True},
            )
            machines_to_be_skipped.extend(virtual_machines)

        return olkvm_cluster_line, machines_to_be_skipped

    @staticmethod
    def group_by_cpu_affinity(machines, machine_type=None):
        """Group abstract machines by OVM/KVM configuration cpu_affinity.

        Args:
            machines: list of abstract machines.
            machine_type: either 'kvm' or 'ovm'.

        Returns:
            groupby object: all abstract machines grouped by cpu_affinity.

        """
        if machine_type not in ['kvm', 'ovm']:
            raise ValueError(f'Unsupported {machine_type=}')

        path = (
            paths.ConsolidatedAbstractMachine.to_kvm_config
            if machine_type == 'kvm'
            else paths.ConsolidatedAbstractMachine.to_ovm_config
        )

        def key_function(machine):
            related = machine._related.get(path, [])
            if not related:
                return ''
            return getattr(first(related), 'cpu_affinity', '') or ''

        return groupby(sorted(machines, key=key_function), key=key_function)
