"""VMware vSphere/vCloud technology helpers for reporting variants."""

from functools import partial
from itertools import groupby
from typing import Any, Protocol

from first import first

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    MicrosoftReportWarning,
    ReportWarning,
    SddReportUtils,
    group_by_related,
)
from identification.reporting_utils.technologies.base import get_report_module
from identification.reports.microsoft_sdd_report_utils import formulas
from licensing.metrics import Metric
from shared import consolidated_paths as paths
from shared.business_units import join_business_units
from transformations.lookup_tables.vmware.versions import ALL_VCENTERS_LICENSING, CLUSTER_LICENSING, VCENTER_LICENSING


class VMwareVsphereVcloudReportContext(Protocol):
    """Contract expected from report variants that use VMware technology logic."""

    encountered_abstract_machines: set
    is_microsoft_variant: bool
    report: str | None
    sheet_name: str
    sheet_type: str

    def get_business_units(self, *args, **kwargs) -> Any: ...

    def add_hosted_business_units(self, *args, **kwargs) -> None: ...

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...

    def join_warnings(self, *args, **kwargs) -> str | None: ...


class VmwareVsphereVcloudTechnology:
    """VMware vSphere/vCloud-specific report logic.

    Despite the historical ``Mixin`` suffix, this class is intended to be called
    directly as a technology service with the report instance passed explicitly.
    """

    LINE_TYPE_ALL_VCENTERS = 'All vCenters'
    LINE_TYPE_VCENTER = 'vCenter'
    LINE_TYPE_DATACENTER = 'Datacenter'

    @staticmethod
    def _is_windows_sheet(report):
        return SddReportUtils.is_windows_sheet(report)

    @staticmethod
    def _is_windows_client_sheet(report):
        return SddReportUtils.is_windows_client_sheet(report)

    @staticmethod
    def _is_sql_server_sheet(report):
        return SddReportUtils.is_sql_server_sheet(report)

    @classmethod
    def get_datacenter_line(
        cls,
        report: VMwareVsphereVcloudReportContext,
        _machines_in_datacenter,
        virtual_configuration,
    ):
        """Get report line for datacenter.

        Args:
            report: Report context required for line rendering helpers.
            _machines_in_datacenter: Unused, kept for API compatibility with caller paths.
            virtual_configuration: Datacenter-level virtual configuration object.
        """
        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Datacenter', virtual_configuration, 'datacenter_name'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    cls.LINE_TYPE_DATACENTER,
                    virtual_configuration,
                    *(
                        [
                            ReportGroup(
                                'Machine Scope',
                                ReportField('In/out of Scope', value='Out of Scope'),
                            ),
                        ]
                        if report.is_microsoft_variant
                        else []
                    ),
                ),
            ],
        }

    @classmethod
    def get_all_vcenters_line(cls, report: VMwareVsphereVcloudReportContext, all_vcenters_machines):
        """Get line for all vcenters machine.

        Args:
            report: Report context required for report helper methods.
            all_vcenters_machines (list): abstract machine objects, which are in all vcenters.

        Returns:
            dict: dictionary with ReportFields.

        """
        show_oracle_processor_fields = hasattr(report, 'get_oracle_processors_fields')
        vmware_machine = None

        if show_oracle_processor_fields:
            vmware_machine = first(
                first(
                    db.get_related_iter(
                        all_vcenters_machine,
                        paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_host,
                        select_related=[paths.ConsolidatedAbstractMachine.to_licensable_unit],
                    ),
                )
                for all_vcenters_machine in all_vcenters_machines
            )

        vmware_machines = [
            vmware_machine
            for all_vcenters_machine in all_vcenters_machines
            for vmware_machine in db.get_related_iter(
                all_vcenters_machine,
                paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_host,
                select_related=[paths.ConsolidatedAbstractMachine.to_tag],
            )
        ]
        business_units = report.get_business_units(vmware_machines)

        business_unit_field = ReportField('Business Unit', value=join_business_units(business_units) or None)
        all_vcenters_row = {
            'data': [
                ReportField('Line Type', value=cls.LINE_TYPE_ALL_VCENTERS),
                business_unit_field,
                ReportGroup(
                    'Hardware License Calculations',
                    # All vmware machines in all vCenters have the same vmware_all_vcenters metric value.
                    *(
                        report.get_oracle_processors_fields(vmware_machine, Metric.VMWARE_ALL_VCENTERS.name)
                        if show_oracle_processor_fields
                        else []
                    ),
                ),
                *report.get_metric_columns('all vCenters'),
            ],
            'business_units': business_units,
            'business_unit_field': business_unit_field,
        }

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('All vCenters', value='all vCenters'),
                ),
            ],
            'children': [all_vcenters_row],
        }

    @classmethod
    def get_vcenter_line(
        cls,
        report: VMwareVsphereVcloudReportContext,
        vcenter_server_machine,
        _vcenter_managed_machines,
    ):
        """Get report line for vcenter machine.

        Args:
            report: Report context required for report helper methods.
            vcenter_server_machine (class): abstract machine object, which is vcenter server.
            _vcenter_managed_machines (iterable): Unused, kept for API compatibility with caller paths.

        Returns:
            dict: dictionary with ReportFields.

        """
        vcenter_server_component = db.get_one_related(
            vcenter_server_machine,
            paths.ConsolidatedAbstractMachine.to_software_component,
            name='vcenter server',
        )
        vmware_machines = list(
            db.get_related_iter(
                vcenter_server_machine,
                paths.ConsolidatedAbstractMachine.to_managed_abstract_machines_from_host,
                select_related=[
                    paths.ConsolidatedAbstractMachine.to_licensable_unit,
                    paths.ConsolidatedAbstractMachine.to_tag,
                ],
            ),
        )

        show_oracle_processor_fields = hasattr(report, 'get_oracle_processors_fields')
        show_software_component_counts = hasattr(report, 'get_software_component_counts')

        # TODO: Add Business Unit field once it is defined where it should be coming from
        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('vCenter', vcenter_server_machine, 'hostname'),
                    ReportField('vCenter Version', vcenter_server_component, 'version'),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    cls.LINE_TYPE_VCENTER,
                    vcenter_server_machine,
                    ReportGroup(
                        'Hardware License Calculations',
                        # All vmware_machines in the same vCenter have the same vmware_vcenter metric values.
                        *(
                            report.get_oracle_processors_fields(
                                first(vmware_machines),
                                Metric.VMWARE_VCENTER.name,
                            )
                            if show_oracle_processor_fields
                            else []
                        ),
                    ),
                    *report.get_metric_columns(vcenter_server_machine.hostname),
                    *report.get_metric_columns(vcenter_server_machine._id),
                    *(
                        report.get_software_component_counts(vcenter_server_machine)
                        if show_software_component_counts
                        else []
                    ),
                ),
            ],
        }

    @staticmethod
    def _is_microsoft_variant(report: VMwareVsphereVcloudReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @staticmethod
    def get_versions(mapped_versions):
        return {mapped_version['version'] for mapped_version in mapped_versions.values()}

    @classmethod
    def get_machine_type(cls, _report: VMwareVsphereVcloudReportContext, machine):
        """Return machine type based on vCenter server software component version."""
        try:
            vcenter_server_software_component = db.get_one_related(
                machine,
                paths.ConsolidatedAbstractMachine.to_managing_software_component_from_host,
                name='vcenter server',
            )
        except ObjectDoesNotExist:
            return 'non vcenter machine'

        if vcenter_server_software_component.version in cls.get_versions(ALL_VCENTERS_LICENSING):
            return 'all vcenters machine'
        if vcenter_server_software_component.version in cls.get_versions({**CLUSTER_LICENSING, **VCENTER_LICENSING}):
            return 'vcenter machine'

        # Assume vCenter server version 6+ when version mapping is unknown.
        return 'all vcenters machine'

    @classmethod
    def group_by_machine_type(cls, report: VMwareVsphereVcloudReportContext, machines):
        key = partial(cls.get_machine_type, report)
        return groupby(sorted(machines, key=key), key=key)

    @classmethod
    def group_by_vcenter_machine(cls, _report: VMwareVsphereVcloudReportContext, machines):
        return group_by_related(
            machines,
            paths.ConsolidatedAbstractMachine.to_managing_host_from_host,
            sort_field='hostname',
        )

    @staticmethod
    def is_dynamically_provisioned(vmotion_setting, virtual_configuration):
        return bool(
            vmotion_setting
            and (
                virtual_configuration.distributed_resource_scheduler_enabled
                or virtual_configuration.high_availability_enabled
            ),
        )

    @staticmethod
    def _filter_vmware_hosts_with_virtual_configuration(vmware_host_machines):
        return [
            machine
            for machine in vmware_host_machines
            if len(
                db.get_related(
                    machine,
                    paths.ConsolidatedAbstractMachine.to_vmware_virtual_configuration_from_host,
                ),
            )
            > 0
        ]

    @staticmethod
    def _is_vmware_virtual_host(esxi_machine):
        try:
            db.get_one_related(esxi_machine, paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual)
        except MultipleObjectsReturned:
            return True
        except ObjectDoesNotExist:
            return False
        else:
            return True

    @classmethod
    def get_vmware_machines_and_hosts_lines(
        cls,
        report: VMwareVsphereVcloudReportContext,
        virtual_configuration,
        vmware_host_machines,
        machine_type=None,
    ):
        """Get lines for vmware host machines (which are esxi machines) and vmware machines."""
        if cls._is_microsoft_variant(report):
            return cls._get_vmware_machines_and_hosts_lines_microsoft(
                report,
                virtual_configuration,
                vmware_host_machines,
            )

        licensable_products_found = False
        vmware_host_machines = cls._filter_vmware_hosts_with_virtual_configuration(vmware_host_machines)

        vmware_machines = db.get_related_iter(
            virtual_configuration,
            paths.ConsolidatedVirtualConfiguration.to_abstract_machine,
            **{paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual: True},
            select_related=[
                paths.ConsolidatedAbstractMachine.to_db_completeness,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_fmw_completeness,
                paths.ConsolidatedAbstractMachine.to_licensable_product,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_software_component,
                paths.ConsolidatedAbstractMachine.to_tag,
                paths.ConsolidatedAbstractMachine.to_esxi_host_via_vmware_config,
            ],
        )

        vmware_machine_lines = []
        for vmware_machine in vmware_machines:
            report.encountered_abstract_machines.add(vmware_machine._id)
            esxi_machines = {
                machine._id: machine
                for machine in vmware_machine._related[paths.ConsolidatedAbstractMachine.to_esxi_host_via_vmware_config]
            }
            vmware_machine_line = cls.get_vmware_machine_line(
                report,
                vmware_machine,
                first(esxi_machines.values()) if len(esxi_machines) == 1 else None,
                esxi_machine_conflicted=len(esxi_machines) > 1,
            )

            if vmware_machine_line:
                vmware_machine_lines.append(vmware_machine_line)
                licensable_products_found = True

        vmware_host_machine_lines = []
        for esxi_machine in vmware_host_machines:
            report.encountered_abstract_machines.add(esxi_machine._id)
            esxi_machine_line = cls.get_vmware_host_machine_line(report, esxi_machine)

            if machine_type in ['vcenter machine', 'all vcenters machine']:
                vmware_host_machine_lines.append(esxi_machine_line)
            elif machine_type == 'non vcenter machine' and (
                report.sheet_type == 'Complete' or vmware_machine_lines or len(esxi_machine_line['children']) > 1
            ):
                vmware_host_machine_lines.append(esxi_machine_line)

        report.add_hosted_business_units(vmware_host_machine_lines, vmware_machine_lines)

        return [*vmware_host_machine_lines, *vmware_machine_lines], licensable_products_found

    @classmethod
    def get_vmware_host_machine_line(
        cls,
        report: VMwareVsphereVcloudReportContext,
        esxi_machine,
        cluster_cores_data=None,
        number_of_hosts_in_cluster=None,
    ):
        """Get report line for vmware host machine (which is esxi machine)."""
        if cls._is_microsoft_variant(report):
            return cls._get_vmware_host_machine_line_microsoft(
                report,
                esxi_machine,
                cluster_cores_data,
                number_of_hosts_in_cluster,
            )

        report_module = get_report_module(report)
        is_esxi_machine_vmware_virtual = cls._is_vmware_virtual_host(esxi_machine)

        sheet_related_lines = report.get_sheet_related_lines(esxi_machine)
        is_oakcli_on_machine = bool(
            db.get_related_iter(esxi_machine, paths.ConsolidatedAbstractMachine.to_oakcli_validate),
        )
        machine_completeness = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        fmw_completeness = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_fmw_completeness]
        operating_system = report_module.get_operating_system(esxi_machine)
        tags = report_module.get_applied_tags_for_model(esxi_machine)
        cloud_configuration = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_cloud_config]

        if is_esxi_machine_vmware_virtual:
            return {
                'data': [
                    ReportField('Internal Warnings', value=ReportWarning.ODA_SETUP if is_oakcli_on_machine else None),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Physical Machine', esxi_machine, 'hostname'),
                        ReportField('Machine Model', value='vmware virtual platform'),
                        ReportField('Number of Sockets', value=0),
                        ReportField('Number of Processors', value=0),
                        ReportField('Cores per CPU', value=0),
                        ReportField('Threads per Core', value=0),
                    ),
                ],
                'children': [
                    *report.get_linetype_line(
                        report_module.LineType.PHYSICAL_SERVER,
                        esxi_machine,
                        ReportGroup(
                            'Hardware Inventory Details',
                            ReportField(
                                'Operating System',
                                operating_system,
                                'name',
                                value=report_module.get_full_operating_system_name(operating_system),
                            ),
                        ),
                        ReportGroup(
                            'Non System Data',
                            ReportField(
                                'Environment Designation',
                                value=report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                            ),
                            ReportField(
                                'Metric',
                                value=report_module.BaseTechnology.join_model_field_values(
                                    fmw_completeness,
                                    'license_metric_applied',
                                ),
                            ),
                            ReportField(
                                'Tags',
                                value=report_module.render_tags_as_string(tags),
                                conflicted=report_module.tags_have_conflicts(tags),
                            ),
                        ),
                        *report.get_metric_columns(esxi_machine._id),
                        *report.get_software_component_counts(esxi_machine),
                    ),
                    *sheet_related_lines,
                ],
            }
        elif cloud_configuration:
            from identification.reporting_utils.technologies.cloud import CloudTechnology

            return CloudTechnology.get_cloud_esxi_host_line(
                report,
                esxi_machine,
                cloud_configuration,
                machine_completeness,
                operating_system,
                tags,
                sheet_related_lines,
            )
        else:
            cpu = first(esxi_machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
            physical_machine = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
            cpu_configurations = db.get_related_iter(cpu, paths.ConsolidatedCpu.to_cpu_configuration) if cpu else []

            internal_warning = (
                f'{ReportWarning.ODA_SETUP if is_oakcli_on_machine else ""} {ReportWarning.COD if cpu_configurations else ""}'
            ).strip()

            return {
                'data': [
                    ReportField('Internal Warnings', value=internal_warning),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Physical Machine', esxi_machine, 'hostname'),
                        ReportField(
                            'Machine Model',
                            physical_machine,
                            'manufacturer',
                            value=report_module.get_full_physical_machine_model_name(physical_machine),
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
                        report_module.LineType.PHYSICAL_SERVER,
                        esxi_machine,
                        ReportGroup(
                            'Hardware Inventory Details',
                            ReportField(
                                'Operating System',
                                operating_system,
                                'name',
                                value=report_module.get_full_operating_system_name(operating_system),
                            ),
                        ),
                        ReportGroup(
                            'Hardware License Calculations',
                            ReportField(
                                'Total Cores',
                                **report_module.BaseTechnology.get_metric_function_data(
                                    report_module.metric_functions.get_physical_machine_total_cores,
                                    physical_machine,
                                    cpu,
                                ),
                            ),
                            ReportField('Core Factor', **report_module.get_core_factor_for_report(cpu)),
                            *report.get_oracle_processors_fields(esxi_machine, Metric.PHYSICAL_MACHINE_HOST.name),
                        ),
                        ReportGroup(
                            'Non System Data',
                            ReportField(
                                'Environment Designation',
                                value=report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                            ),
                            ReportField(
                                'Metric',
                                value=report_module.BaseTechnology.join_model_field_values(
                                    fmw_completeness,
                                    'license_metric_applied',
                                ),
                            ),
                            ReportField(
                                'Tags',
                                value=report_module.render_tags_as_string(tags),
                                conflicted=report_module.tags_have_conflicts(tags),
                            ),
                        ),
                        *report.get_metric_columns(esxi_machine._id),
                    ),
                    *sheet_related_lines,
                ],
            }

    @classmethod
    def get_vmware_machine_line(
        cls,
        report: VMwareVsphereVcloudReportContext,
        vmware_machine,
        esxi_machine=None,
        esxi_machine_conflicted=False,
    ):
        """Get report line for vmware machine."""
        if cls._is_microsoft_variant(report):
            return cls._get_vmware_machine_line_microsoft(report, vmware_machine)

        report_module = get_report_module(report)
        sheet_related_lines = report.get_sheet_related_lines(vmware_machine, esxi_machine=esxi_machine)
        if (report.sheet_type != 'Complete' or report.report == 'licensing') and not sheet_related_lines:
            return None

        machine_completeness = vmware_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(vmware_machine)
        tags = report_module.get_applied_tags_for_model(vmware_machine)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', vmware_machine, 'hostname'),
                    ReportField('Virtualization Technology', value=report_module.Virtualization.VMWARE),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                    ReportField(
                        'Physical Machine',
                        esxi_machine,
                        report_module.get_machine_name_field(esxi_machine) if esxi_machine else 'hostname',
                        conflicted=esxi_machine_conflicted,
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    vmware_machine,
                    ReportGroup(
                        'Non System Data',
                        ReportField(
                            'Environment Designation',
                            value=report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env'),
                        ),
                        ReportField(
                            'Tags',
                            value=report_module.render_tags_as_string(tags),
                            conflicted=report_module.tags_have_conflicts(tags),
                        ),
                    ),
                    *report.get_metric_columns(vmware_machine._id),
                    *report.get_software_component_counts(vmware_machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def get_cluster_line(
        cls,
        report: VMwareVsphereVcloudReportContext,
        cluster_name,
        machines_in_cluster,
        virtual_configuration,
    ):
        """Get report line for cluster machine."""
        if cls._is_microsoft_variant(report):
            return cls._get_cluster_line_microsoft(report, cluster_name, machines_in_cluster, virtual_configuration)

        # report_module = get_report_module(report)
        cluster_machine = first(
            first(
                db.get_related_iter(
                    machine_in_cluster,
                    paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_host,
                    select_related=[
                        paths.ConsolidatedAbstractMachine.to_licensable_unit,
                        paths.ConsolidatedAbstractMachine.to_tag,
                    ],
                ),
            )
            for machine_in_cluster in machines_in_cluster
        )

        if cluster_machine and db.get_related(
            cluster_machine,
            paths.ConsolidatedAbstractMachine.to_generic_config,
        ):
            oracle_processors_fields_metric = Metric.SOFT_PARTITIONED_VM.name
        else:
            oracle_processors_fields_metric = Metric.VMWARE_CLUSTER.name

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Cluster', value=cluster_name),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CLUSTER,
                    virtual_configuration,
                    ReportGroup(
                        'Hardware License Calculations',
                        *report.get_oracle_processors_fields(cluster_machine, oracle_processors_fields_metric),
                    ),
                    *report.get_metric_columns(virtual_configuration._id),
                ),
            ],
        }

    @staticmethod
    def _get_machines_for_datacenter(type_grouped_machines, datacenter_name):
        return [
            machine
            for machine in type_grouped_machines
            if (
                getattr(
                    first(
                        machine._related[paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component],
                    ),
                    'datacenter_name',
                    None,
                )
                == datacenter_name
            )
        ]

    @classmethod
    def _append_vmware_hierarchy_lines_core(
        cls,
        _report: VMwareVsphereVcloudReportContext,
        vmware_machines_and_hosts_lines,
        type_grouped_machines,
        virtual_configuration,
        virtual_configuration_grouped_machines,
        datacenter_lines,
        lines,
    ):
        datacenter_name = virtual_configuration.datacenter_name
        standalone_host = virtual_configuration.standalone_host
        cluster_name = virtual_configuration.cluster_name

        # Store datacenter line once to avoid repeating it for each cluster in the same datacenter.
        if vmware_machines_and_hosts_lines and standalone_host:
            if datacenter_name and datacenter_name not in datacenter_lines:
                machines_in_datacenter = cls._get_machines_for_datacenter(
                    type_grouped_machines,
                    datacenter_name,
                )
                datacenter_lines[datacenter_name] = cls.get_datacenter_line(
                    _report,
                    machines_in_datacenter,
                    virtual_configuration,
                )
                datacenter_lines[datacenter_name]['children'].extend(vmware_machines_and_hosts_lines)
                lines.append(datacenter_lines[datacenter_name])
            elif datacenter_name and datacenter_name in datacenter_lines:
                datacenter_lines[datacenter_name]['children'].extend(vmware_machines_and_hosts_lines)

        elif vmware_machines_and_hosts_lines and datacenter_name and datacenter_name not in datacenter_lines:
            machines_in_datacenter = cls._get_machines_for_datacenter(
                type_grouped_machines,
                datacenter_name,
            )
            datacenter_lines[datacenter_name] = cls.get_datacenter_line(
                _report,
                machines_in_datacenter,
                virtual_configuration,
            )
            lines.append(datacenter_lines[datacenter_name])
        elif (
            vmware_machines_and_hosts_lines
            and not standalone_host
            and not datacenter_name
            and virtual_configuration._id not in datacenter_lines
        ):
            machines_in_datacenter = cls._get_machines_for_datacenter(
                type_grouped_machines,
                datacenter_name,
            )
            datacenter_lines[virtual_configuration._id] = cls.get_datacenter_line(
                _report,
                machines_in_datacenter,
                virtual_configuration,
            )
            lines.append(datacenter_lines[virtual_configuration._id])

        if vmware_machines_and_hosts_lines and datacenter_name and cluster_name:
            cluster_line = cls.get_cluster_line(
                _report,
                cluster_name,
                virtual_configuration_grouped_machines,
                virtual_configuration,
            )
            cluster_line['children'].extend(vmware_machines_and_hosts_lines)
            datacenter_lines[datacenter_name]['children'].append(cluster_line)

        elif vmware_machines_and_hosts_lines and datacenter_name and not cluster_name and not standalone_host:
            # virtual_configuration_grouped_machines is already the set of hosts sharing this
            # virtual_configuration; no need to re-derive it by rescanning type_grouped_machines.
            if len(virtual_configuration_grouped_machines) > 1:
                cluster_line = cls.get_cluster_line(
                    _report,
                    cluster_name,
                    virtual_configuration_grouped_machines,
                    virtual_configuration,
                )
                cluster_line['children'].extend(vmware_machines_and_hosts_lines)
                datacenter_lines[datacenter_name]['children'].append(cluster_line)
            else:
                datacenter_lines[datacenter_name]['children'].extend(vmware_machines_and_hosts_lines)

        elif vmware_machines_and_hosts_lines and not datacenter_name and cluster_name:
            cluster_line = cls.get_cluster_line(
                _report,
                cluster_name,
                virtual_configuration_grouped_machines,
                virtual_configuration,
            )
            cluster_line['children'].extend(vmware_machines_and_hosts_lines)
            lines.append(cluster_line)

        elif vmware_machines_and_hosts_lines and not datacenter_name and not cluster_name:
            if not standalone_host:
                if len(virtual_configuration_grouped_machines) > 1:
                    cluster_line = cls.get_cluster_line(
                        _report,
                        cluster_name,
                        virtual_configuration_grouped_machines,
                        virtual_configuration,
                    )
                    cluster_line['children'].extend(vmware_machines_and_hosts_lines)
                    datacenter_lines[virtual_configuration._id]['children'].append(cluster_line)
                else:
                    lines.extend(vmware_machines_and_hosts_lines)
            else:
                lines.extend(vmware_machines_and_hosts_lines)

        return cluster_name

    @classmethod
    def _append_vmware_hierarchy_lines_software(
        cls,
        report: VMwareVsphereVcloudReportContext,
        type_grouped_machines,
        virtual_configuration,
        virtual_configuration_grouped_machines,
        machine_type,
        datacenter_lines,
        lines,
    ):
        """Append VMware hierarchy lines for software variant and return context for caller branches."""
        vmware_machines_and_hosts_lines, has_licensable_product = cls.get_vmware_machines_and_hosts_lines(
            report,
            virtual_configuration,
            virtual_configuration_grouped_machines,
            machine_type,
        )
        cluster_name = cls._append_vmware_hierarchy_lines_core(
            report,
            vmware_machines_and_hosts_lines,
            type_grouped_machines,
            virtual_configuration,
            virtual_configuration_grouped_machines,
            datacenter_lines,
            lines,
        )
        return vmware_machines_and_hosts_lines, has_licensable_product, cluster_name

    @classmethod
    def _append_vmware_hierarchy_lines_microsoft(
        cls,
        report: VMwareVsphereVcloudReportContext,
        type_grouped_machines,
        virtual_configuration,
        virtual_configuration_grouped_machines,
        datacenter_lines,
        lines,
    ):
        """Append VMware hierarchy lines for microsoft variant and return context for caller branches."""
        vmware_machines_and_hosts_lines, has_sql_server_content = cls.get_vmware_machines_and_hosts_lines(
            report,
            virtual_configuration,
            virtual_configuration_grouped_machines,
        )
        cluster_name = cls._append_vmware_hierarchy_lines_core(
            report,
            vmware_machines_and_hosts_lines,
            type_grouped_machines,
            virtual_configuration,
            virtual_configuration_grouped_machines,
            datacenter_lines,
            lines,
        )
        return vmware_machines_and_hosts_lines, has_sql_server_content, cluster_name

    @classmethod
    def _get_vmware_machines_and_hosts_lines_microsoft(
        cls,
        report: VMwareVsphereVcloudReportContext,
        virtual_configuration,
        vmware_host_machines,
    ):
        report_module = get_report_module(report)
        vmware_host_machines = cls._filter_vmware_hosts_with_virtual_configuration(vmware_host_machines)

        cluster_cores_data = (
            report_module.BaseTechnology.get_metric_function_data(
                report_module.get_cluster_total_cores,
                vmware_host_machines,
            )
            if virtual_configuration.cluster_name is not None
            else {'value': None, 'conflicted': False, 'default': False}
        )
        number_of_hosts_in_cluster = (
            len(vmware_host_machines) if virtual_configuration.cluster_name is not None else None
        )

        vmware_host_machine_lines = []
        all_esxi_machine_lines = []
        for esxi_machine in vmware_host_machines:
            report.encountered_abstract_machines.add(esxi_machine._id)
            esxi_machine_line = cls.get_vmware_host_machine_line(
                report,
                esxi_machine,
                cluster_cores_data,
                number_of_hosts_in_cluster,
            )

            if cls._is_windows_sheet(report) or len(esxi_machine_line['children']) > 1:
                vmware_host_machine_lines.append(esxi_machine_line)
            all_esxi_machine_lines.append(esxi_machine_line)

        has_sql_server_content = any(len(line['children']) > 1 for line in all_esxi_machine_lines)

        return vmware_host_machine_lines, has_sql_server_content

    @classmethod
    def _build_microsoft_host_sheet_lines(
        cls,
        report,
        report_module,
        esxi_machine,
        sheet_related_lines,
    ):
        windows_sheet_lines = (
            formulas.host_windows_groups(
                report_module.BaseTechnology.get_metric_function_data(
                    report_module.get_number_of_windows_vms_on_esxi_host,
                    esxi_machine,
                    report.sheet_name,
                ),
            )
            if cls._is_windows_sheet(report)
            else []
        )
        sql_server_sheet_lines = (
            formulas.host_sql_groups(
                report_module.BaseTechnology.get_metric_function_data(
                    report_module.get_number_of_vms_with_sql_server_on_esxi_host,
                    esxi_machine,
                ),
                sheet_related_lines,
            )
            if cls._is_sql_server_sheet(report)
            else []
        )
        return windows_sheet_lines, sql_server_sheet_lines

    @classmethod
    def _build_microsoft_vm_sheet_lines(cls, report, sheet_related_lines):
        windows_sheet_lines = formulas.vm_windows_groups() if cls._is_windows_sheet(report) else []
        sql_server_sheet_lines = formulas.vm_sql_groups(sheet_related_lines) if cls._is_sql_server_sheet(report) else []
        return windows_sheet_lines, sql_server_sheet_lines

    @classmethod
    def _build_microsoft_cluster_sheet_lines(cls, report, report_module, hosts_in_cluster, virtual_configuration):
        number_of_hosts = len(list(hosts_in_cluster))
        sql_server_sheet_lines = (
            formulas.cluster_sql_groups(
                report_module.BaseTechnology.get_metric_function_data(
                    report_module.get_number_of_vms_with_sql_server_in_cluster,
                    virtual_configuration,
                ),
                number_of_hosts,
            )
            if cls._is_sql_server_sheet(report)
            else []
        )
        windows_sheet_lines = (
            formulas.cluster_windows_groups(
                report_module.BaseTechnology.get_metric_function_data(
                    report_module.get_number_of_windows_vms_in_cluster,
                    virtual_configuration,
                ),
                number_of_hosts,
            )
            if cls._is_windows_sheet(report)
            else []
        )

        return windows_sheet_lines, sql_server_sheet_lines

    @staticmethod
    def _collect_microsoft_host_vm_state(report_module, vms):
        host_has_datacenter_vm = False

        for vm in vms:
            for software_component in vm._related[paths.ConsolidatedAbstractMachine.to_software_component]:
                if (
                    software_component.type == report_module.SoftwareComponentType.OPERATING_SYSTEM
                    and software_component.edition
                    and 'datacenter' in software_component.edition.lower()
                ):
                    host_has_datacenter_vm = True
                    break

        return {'host_has_datacenter_vm': host_has_datacenter_vm}

    @classmethod
    def _get_vmware_host_machine_line_microsoft(
        cls,
        report: VMwareVsphereVcloudReportContext,
        esxi_machine,
        cluster_cores_data=None,
        number_of_hosts_in_cluster=None,
    ):
        report_module = get_report_module(report)
        if cluster_cores_data is None:
            cluster_cores_data = {'value': None, 'conflicted': False, 'default': False}
        is_esxi_machine_vmware_virtual = cls._is_vmware_virtual_host(esxi_machine)

        sheet_related_lines = report.get_sheet_related_lines(esxi_machine)
        machine_completeness = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(esxi_machine)
        cloud_configuration = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_cloud_config]

        vms = db.get_related(
            esxi_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_vmware_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name': 'windows'},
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

        host_vm_state = cls._collect_microsoft_host_vm_state(report_module, vms)

        other_vms = db.get_related(
            esxi_machine,
            paths.ConsolidatedAbstractMachine.to_hosted_abstract_machines_from_vmware_host,
            **{f'{paths.ConsolidatedAbstractMachine.to_software_component}__name__ne': 'windows'},
        )

        for vm in other_vms:
            report.encountered_abstract_machines.add(vm._id)

        virtual_configuration = db.get_one_related(
            esxi_machine,
            paths.ConsolidatedAbstractMachine.to_virtual_config_from_software_component,
        )
        vmotion_setting = virtual_configuration.vmotion_enabled

        warning = cls._build_microsoft_host_warning(
            report,
            host_vm_state['host_has_datacenter_vm'],
            MicrosoftReportWarning.DC_ON_HOST,
        )
        cloud_esxi_warning = report.join_warnings(warning, report_module.get_vcpu_details_warning(esxi_machine))

        vm_machine_lines = []
        for vm in vms:
            vm_line = cls.get_vmware_machine_line(report, vm)
            if vm_line is not None:
                vm_machine_lines.append(vm_line)

        windows_sheet_lines, sql_server_sheet_lines = cls._build_microsoft_host_sheet_lines(
            report,
            report_module,
            esxi_machine,
            sheet_related_lines,
        )

        if is_esxi_machine_vmware_virtual:
            return {
                'data': [
                    ReportField('Warnings', value=warning),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Name', esxi_machine, 'hostname'),
                        ReportField('Machine Model', value='vmware virtual platform'),
                        ReportField('Number of Processors', value=0),
                        ReportField('Cores per CPU', value=0),
                        ReportField('Total Cluster Cores', **cluster_cores_data),
                        ReportField(
                            'Dynamically Provisioned',
                            value=cls.is_dynamically_provisioned(vmotion_setting, virtual_configuration),
                        ),
                    ),
                ],
                'children': [
                    *report.get_linetype_line(
                        LineType.PHYSICAL_MACHINE,
                        esxi_machine,
                        ReportGroup(
                            'Hardware Inventory Details',
                            ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[esxi_machine]),
                            ReportField(
                                'Operating System',
                                operating_system,
                                'name',
                                value=report_module.get_full_operating_system_name(operating_system),
                            ),
                        ),
                        ReportGroup(
                            'Machine Scope',
                            ReportField(
                                'Environment Designation',
                                value=report_module.environment_designation_physical_unknown_formula
                                if cls._is_sql_server_sheet(report)
                                else report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env')
                                or 'Production',
                            ),
                        ),
                        ReportGroup(
                            'Inventory Data',
                            ReportField('Count in Review', value=report_module.get_count_in_review(esxi_machine)),
                            ReportField(
                                'Last Successful Discovery',
                                value=report_module.get_last_successful_discovery(esxi_machine),
                            ),
                            ReportField('AD OU', value=report_module.get_ad_ou(esxi_machine)),
                        ),
                        *windows_sheet_lines,
                        *sql_server_sheet_lines,
                        *report.get_metric_columns(esxi_machine._id),
                        *sheet_related_lines,
                    ),
                    *vm_machine_lines,
                ],
            }
        elif cloud_configuration:
            from identification.reporting_utils.technologies.cloud import CloudTechnology

            return CloudTechnology.get_cloud_esxi_host_line_microsoft(
                report,
                esxi_machine,
                cloud_configuration,
                machine_completeness,
                operating_system,
                cluster_cores_data,
                number_of_hosts_in_cluster,
                vmotion_setting,
                virtual_configuration,
                cloud_esxi_warning,
                windows_sheet_lines,
                sql_server_sheet_lines,
                sheet_related_lines,
                vm_machine_lines,
            )
        else:
            cpu = first(esxi_machine._related[paths.ConsolidatedAbstractMachine.to_cpu])
            physical_machine = esxi_machine._related[paths.ConsolidatedAbstractMachine.to_physical_machine][0]
            physical_esxi_warning = report.join_warnings(
                warning,
                report_module.get_physical_hardware_details_warning(physical_machine, cpu),
            )

            return {
                'data': [
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Machine Name', esxi_machine, 'hostname'),
                        ReportField(
                            'Machine Model',
                            physical_machine,
                            'manufacturer',
                            value=report_module.get_full_physical_machine_model_name(physical_machine),
                        ),
                        ReportField('Number of Processors', physical_machine, 'number_of_cpus'),
                        ReportField('Cores per CPU', cpu, 'number_of_cores'),
                        ReportField(
                            'Total Physical Cores',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.metric_functions.get_physical_machine_total_cores,
                                physical_machine,
                                cpu,
                            ),
                        ),
                        ReportField(
                            'Dynamically Provisioned',
                            value=cls.is_dynamically_provisioned(vmotion_setting, virtual_configuration),
                        ),
                        ReportField('Total Cluster Cores', **cluster_cores_data),
                    ),
                ],
                'children': [
                    *report.get_linetype_line(
                        LineType.PHYSICAL_MACHINE,
                        esxi_machine,
                        ReportField('Warnings', value=physical_esxi_warning),
                        ReportGroup(
                            'Hardware Inventory Details',
                            ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[esxi_machine]),
                            ReportField(
                                'Operating System',
                                operating_system,
                                'name',
                                value=report_module.get_full_operating_system_name(operating_system),
                            ),
                        ),
                        ReportGroup(
                            'Hardware License Calculations',
                            ReportField(
                                'Total Cores',
                                **report_module.BaseTechnology.get_metric_function_data(
                                    report_module.metric_functions.get_physical_machine_total_cores,
                                    physical_machine,
                                    cpu,
                                ),
                            ),
                            ReportField(
                                'Total Logical Processors',
                                **report_module.BaseTechnology.get_metric_function_data(
                                    report_module.get_physical_machine_total_logical_processors,
                                    physical_machine,
                                    cpu,
                                ),
                            ),
                            ReportField(
                                'Minimum number of licensable physical cores',
                                **report_module.get_minimum_number_of_licensable_physical_cores(
                                    **report_module.BaseTechnology.get_metric_function_data(
                                        report_module.metric_functions.get_physical_machine_total_cores,
                                        physical_machine,
                                        cpu,
                                    ),
                                    sheet_name=report.sheet_name,
                                    number_of_cpus=getattr(physical_machine, 'number_of_cpus', None),
                                    product_type=report_module.get_product_type(
                                        operating_system,
                                        esxi_machine,
                                        report.sheet_name,
                                    ),
                                ),
                            ),
                            ReportField('Number of hosts in cluster', value=number_of_hosts_in_cluster),
                        ),
                        ReportGroup(
                            'Machine Scope',
                            ReportField(
                                'Environment Designation',
                                value=report_module.environment_designation_physical_unknown_formula
                                if cls._is_sql_server_sheet(report)
                                else report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env')
                                or 'Production',
                            ),
                        ),
                        ReportGroup(
                            'Inventory Data',
                            ReportField('Count in Review', value=report_module.get_count_in_review(esxi_machine)),
                            ReportField(
                                'Last Successful Discovery',
                                value=report_module.get_last_successful_discovery(esxi_machine),
                            ),
                            ReportField('AD OU', value=report_module.get_ad_ou(esxi_machine)),
                        ),
                        *windows_sheet_lines,
                        *sql_server_sheet_lines,
                        *report.get_metric_columns(esxi_machine._id),
                        *sheet_related_lines,
                    ),
                    *vm_machine_lines,
                ],
            }

    @classmethod
    def _get_vmware_machine_line_microsoft(
        cls,
        report: VMwareVsphereVcloudReportContext,
        vmware_machine,
    ):
        report_module = get_report_module(report)
        # Mark the VM before sheet filters so a row omitted here is not emitted again as unclassified.
        report.encountered_abstract_machines.add(vmware_machine._id)
        machine_completeness = vmware_machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = report_module.get_operating_system(vmware_machine)
        if (
            cls._is_windows_sheet(report)
            and report_module.get_product_type(operating_system, vmware_machine, report.sheet_name) == 'WIN_CLIENT'
        ):
            return None

        sheet_related_lines = report.get_sheet_related_lines(vmware_machine)
        if not cls._is_windows_sheet(report) and not sheet_related_lines:
            return None

        any_unknown_sql_edition = cls._has_unknown_sql_edition_on_machine(report_module, vmware_machine)

        warning = cls._build_microsoft_vm_warning(
            report,
            report_module,
            vmware_machine,
            operating_system,
            any_unknown_sql_edition,
        )

        windows_sheet_lines, sql_server_sheet_lines = cls._build_microsoft_vm_sheet_lines(report, sheet_related_lines)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', vmware_machine, 'hostname'),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[vmware_machine]),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                    ReportField('vCPUs', value=vmware_machine.number_of_logical_processors),
                    ReportField('Powerstate', vmware_machine, 'powerstate'),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField(
                        'Environment Designation',
                        value=report_module.environment_designation_virtual_l1_formula
                        if cls._is_sql_server_sheet(report)
                        else report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env')
                        or 'Production',
                    ),
                ),
                ReportGroup(
                    'Inventory Data',
                    ReportField('Count in Review', value=report_module.get_count_in_review(vmware_machine)),
                    ReportField(
                        'Last Successful Discovery',
                        value=report_module.get_last_successful_discovery(vmware_machine),
                    ),
                    ReportField('AD OU', value=report_module.get_ad_ou(vmware_machine)),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.VIRTUAL_SERVER_L1,
                    vmware_machine,
                    ReportField('Warnings', value=warning),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *report.get_metric_columns(vmware_machine._id),
                    *sheet_related_lines,
                ),
            ],
        }

    @classmethod
    def _build_microsoft_host_warning(
        cls,
        report: VMwareVsphereVcloudReportContext,
        host_has_datacenter_vm,
        dc_warning,
    ):
        warnings = []
        if host_has_datacenter_vm and cls._is_windows_sheet(report):
            warnings.append(dc_warning)
        return report.join_warnings(*warnings)

    @staticmethod
    def _has_unknown_sql_edition_on_machine(report_module, vmware_machine):
        return report_module.has_unknown_sql_edition(vmware_machine)

    @classmethod
    def _build_microsoft_vm_warning(
        cls,
        report: VMwareVsphereVcloudReportContext,
        report_module,
        vmware_machine,
        operating_system,
        any_unknown_sql_edition,
    ):
        return report.join_warnings(
            (
                MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                if SddReportUtils.shows_missing_windows_edition_warning(report)
                and report_module.is_windows_edition_missing(operating_system)
                else None
            ),
            MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
            (
                MicrosoftReportWarning.DC_ON_VM
                if report_module.get_product_type(operating_system, vmware_machine, report.sheet_name) == 'WIN_SVR_DC'
                else None
            ),
            (
                MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                if any_unknown_sql_edition and cls._is_sql_server_sheet(report)
                else None
            ),
            report_module.get_vcpu_details_warning(vmware_machine),
        )

    @classmethod
    def _get_cluster_line_microsoft(
        cls,
        report: VMwareVsphereVcloudReportContext,
        cluster_name,
        hosts_in_cluster,
        virtual_configuration,
    ):
        report_module = get_report_module(report)
        windows_sheet_lines, sql_server_sheet_lines = cls._build_microsoft_cluster_sheet_lines(
            report,
            report_module,
            hosts_in_cluster,
            virtual_configuration,
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField(
                        'Cluster',
                        value=cluster_name,
                        required=not getattr(virtual_configuration, 'standalone_host', None),
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CLUSTER,
                    virtual_configuration,
                    ReportGroup(
                        'Machine Scope',
                        ReportField('In/out of Scope', value='Out of Scope'),
                    ),
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField(
                            'Total Physical Cores',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.get_cluster_total_cores,
                                [machine_in_cluster for machine_in_cluster in hosts_in_cluster],
                            ),
                        ),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.get_cluster_total_cores,
                                [machine_in_cluster for machine_in_cluster in hosts_in_cluster],
                            ),
                        ),
                        ReportField(
                            'Total Logical Processors',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.get_cluster_total_logical_processors,
                                hosts_in_cluster,
                            ),
                        ),
                        ReportField(
                            'Minimum number of licensable physical cores',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.get_cluster_minimum_licensable_cores,
                                hosts_in_cluster,
                                report.sheet_name,
                            ),
                        ),
                    ),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *report.get_metric_columns(virtual_configuration._id),
                ),
            ],
        }
