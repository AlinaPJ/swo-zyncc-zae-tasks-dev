"""Cloud (Amazon, Azure, Google, Oracle, Generic) technology helpers for reporting variants."""

from typing import Protocol

from zae_data_models import infrastructure

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ReportField, ReportGroup

from identification.reporting_utils.sdd_report_utils import (
    LineType,
    MicrosoftReportWarning,
    SddReportUtils,
    get_full_cloud_configuration_model_name,
    render_tags_as_string,
)
from identification.reporting_utils.technologies.base import BaseTechnology, get_report_module
from identification.reports.microsoft_sdd_report_utils import formulas
from identification.reports.microsoft_sdd_report_utils.azure_info import get_azure_info_for_machine
from identification.utils import Virtualization, get_applied_tags_for_model
from licensing import metric_functions
from licensing.metrics import Metric, get_metric
from shared import consolidated_paths as paths

_CLOUD_SELECT_RELATED = [
    paths.ConsolidatedAbstractMachine.to_cloud_config,
    paths.ConsolidatedAbstractMachine.to_db_completeness,
    paths.ConsolidatedAbstractMachine.to_db_instance,
    paths.ConsolidatedAbstractMachine.to_fmw_completeness,
    paths.ConsolidatedAbstractMachine.to_licensable_product,
    paths.ConsolidatedAbstractMachine.to_licensable_unit,
    paths.ConsolidatedAbstractMachine.to_machine_completeness,
    paths.ConsolidatedAbstractMachine.to_software_component,
    paths.ConsolidatedAbstractMachine.to_tag,
]

# Microsoft SDD also classifies remaining cloud machines against other virtualization
# relations, so prefetch those hops as well.
_MICROSOFT_CLOUD_SELECT_RELATED = [
    *_CLOUD_SELECT_RELATED,
    paths.ConsolidatedAbstractMachine.to_virtual_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
    paths.ConsolidatedAbstractMachine.to_hyperv_config,
    paths.ConsolidatedAbstractMachine.to_kvm_config,
    paths.ConsolidatedAbstractMachine.to_zone_config,
    paths.ConsolidatedAbstractMachine.to_ldom_config,
    paths.ConsolidatedAbstractMachine.to_lpar_config,
]


class CloudReportContext(Protocol):
    """Contract expected from report variants that use cloud technology logic."""

    azure_context_lookup: dict
    encountered_abstract_machines: set
    is_microsoft_variant: bool
    sheet_name: str
    sheet_type: str

    def get_linetype_line(self, *args, **kwargs) -> list: ...

    def get_metric_columns(self, *args, **kwargs) -> list: ...

    def get_oracle_processors_fields(self, *args, **kwargs) -> list: ...

    def get_sheet_related_lines(self, *args, **kwargs) -> list: ...

    def get_software_component_counts(self, *args, **kwargs) -> list: ...


class CloudTechnology:
    """Cloud-specific report logic for all cloud providers (Amazon EC2/RDS, Azure, Google, Oracle, Generic).

    Intended to be called directly as a technology service with the report instance
    passed explicitly.
    """

    @staticmethod
    def _is_microsoft_variant(report: CloudReportContext):
        return getattr(report, 'is_microsoft_variant', False)

    @staticmethod
    def get_cloud_virtualization(cloud_configuration):
        """Map cloud provider to Virtualization enum value.

        Args:
            cloud_configuration: ConsolidatedCloudConfiguration instance.

        Returns:
            Virtualization: The virtualization technology enum value.

        """
        if cloud_configuration.provider == 'amazon':
            return (
                Virtualization.AMAZON_RDS_CLOUD
                if str(cloud_configuration.family).startswith('db')
                else Virtualization.AMAZON_EC2_CLOUD
            )
        elif cloud_configuration.provider == 'google':
            return Virtualization.GOOGLE_CLOUD
        elif cloud_configuration.provider == 'microsoft':
            return Virtualization.MICROSOFT_CLOUD
        elif cloud_configuration.provider == 'oracle':
            return Virtualization.ORACLE_CLOUD
        else:
            return Virtualization.GENERIC_CLOUD

    @staticmethod
    def get_cloud_metric_key(cloud_configuration):
        """Determine the licensing metric key for a cloud configuration.

        Args:
            cloud_configuration: ConsolidatedCloudConfiguration instance.

        Returns:
            str: The metric name to use for oracle processors fields.

        """
        if cloud_configuration.provider and cloud_configuration.ocpu:
            return get_metric(f'{cloud_configuration.provider}_CLOUD_OCPU', raise_error=True).name
        elif cloud_configuration.provider is not None and cloud_configuration.provider in ['amazon', 'microsoft']:
            return get_metric(f'{cloud_configuration.provider}_CLOUD_VCPU', raise_error=True).name
        else:
            return Metric.NONAUTHORISED_CLOUD_VCPU.name

    @staticmethod
    def get_cloud_esxi_metric_key(cloud_configuration):
        """Determine the licensing metric key for a cloud ESXi host configuration.

        This variant uses a different fallback (None) compared to standalone cloud machines.

        Args:
            cloud_configuration: ConsolidatedCloudConfiguration instance.

        Returns:
            str or None: The metric name to use for oracle processors fields.

        """
        if cloud_configuration.provider and cloud_configuration.ocpu:
            return get_metric(f'{cloud_configuration.provider}_CLOUD_OCPU', raise_error=True).name
        elif cloud_configuration.provider and not cloud_configuration.ocpu:
            return get_metric(f'{cloud_configuration.provider}_CLOUD_VCPU', raise_error=True).name
        else:
            return None

    @classmethod
    def _get_cloud_machines(cls, report: CloudReportContext):
        """Fetch remaining standalone cloud machines for Oracle and Microsoft SDD.

        Both variants query the same cloud-configuration filter. Microsoft SDD additionally
        prefetches virtualization hops used later when classifying leftover machines.
        """
        select_related = _MICROSOFT_CLOUD_SELECT_RELATED if cls._is_microsoft_variant(report) else _CLOUD_SELECT_RELATED
        return db.filter_iter(
            infrastructure.ConsolidatedAbstractMachine,
            _id__notin=tuple(report.encountered_abstract_machines),
            **{paths.ConsolidatedAbstractMachine.to_cloud_config: True},
            select_related=select_related,
        )

    @classmethod
    def get_cloud_machine_lines(cls, report: CloudReportContext):
        """Get lines for standalone cloud machines.

        Args:
            report: report instance providing the report context contract.

        Returns:
            list: list of lines (dictionaries with ReportFields).

        """
        line_builder = (
            cls._get_cloud_machine_line_microsoft if cls._is_microsoft_variant(report) else cls.get_cloud_machine_line
        )

        lines = []
        for machine in cls._get_cloud_machines(report):
            report.encountered_abstract_machines.add(machine._id)
            cloud_machine_line = line_builder(report, machine)
            if cloud_machine_line:
                lines.append(cloud_machine_line)

        return lines

    @classmethod
    def get_cloud_machine_line(cls, report: CloudReportContext, machine):
        """Get report line for a standalone cloud machine (software variant).

        Args:
            report: report instance providing the report context contract.
            machine: ConsolidatedAbstractMachine with cloud configuration.

        Returns:
            dict or None: dictionary with ReportFields, or None if filtered out.

        """
        report_module = get_report_module(report)

        sheet_related_lines = report.get_sheet_related_lines(machine)
        if report.sheet_type != 'Complete' and not sheet_related_lines:
            return None

        cloud_configuration = machine._related[paths.ConsolidatedAbstractMachine.to_cloud_config][0]
        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]
        operating_system = BaseTechnology.get_operating_system(machine)
        tags = get_applied_tags_for_model(machine)

        virtualization = cls.get_cloud_virtualization(cloud_configuration)
        metric_key = cls.get_cloud_metric_key(cloud_configuration)

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', machine, 'hostname'),
                    ReportField('Machine Model', value=get_full_cloud_configuration_model_name(cloud_configuration)),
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
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', value=virtualization),
                        ReportField(
                            'Threads per Core',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_threads_per_core,
                                cloud_configuration,
                            ),
                        ),
                        ReportField('Cloud vCPUs', machine, 'number_of_logical_processors'),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **BaseTechnology.get_metric_function_data(
                                metric_functions.get_cloud_machine_total_cores,
                                cloud_configuration,
                                machine,
                            ),
                        ),
                        *report.get_oracle_processors_fields(machine, metric_key),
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
                    *report.get_metric_columns(machine._id, cloud_configuration._id),
                    *report.get_software_component_counts(machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def get_cloud_esxi_host_line(
        cls,
        report: CloudReportContext,
        esxi_machine,
        cloud_configuration,
        machine_completeness,
        operating_system,
        tags,
        sheet_related_lines,
    ):
        """Get report line for a cloud ESXi host (software variant).

        Used by VmwareVsphereVcloudTechnology when the ESXi host has a cloud configuration
        instead of a physical machine.

        Args:
            report: report instance.
            esxi_machine: the ESXi host abstract machine.
            cloud_configuration: list of cloud configuration records from _related.
            machine_completeness: machine completeness records from _related.
            operating_system: operating system software component or None.
            tags: applied tags for the machine.
            sheet_related_lines: pre-computed sheet-related lines.

        Returns:
            dict: dictionary with ReportFields.

        """
        report_module = get_report_module(report)

        report.encountered_abstract_machines.add(esxi_machine._id)

        metric_key = cls.get_cloud_esxi_metric_key(cloud_configuration[0])

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', esxi_machine, 'hostname'),
                    ReportField(
                        'Machine Model',
                        value=get_full_cloud_configuration_model_name(cloud_configuration[0]),
                    ),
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
                    report_module.LineType.CLOUD_SERVER,
                    esxi_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', cloud_configuration[0], 'provider'),
                        ReportField(
                            'Threads per Core',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.metric_functions.get_threads_per_core,
                                cloud_configuration[0],
                            ),
                        ),
                        ReportField('Cloud vCPUs', esxi_machine, 'number_of_logical_processors'),
                    ),
                    ReportGroup(
                        'Hardware License Calculations',
                        ReportField(
                            'Total Cores',
                            **report_module.BaseTechnology.get_metric_function_data(
                                report_module.metric_functions.get_cloud_machine_total_cores,
                                cloud_configuration[0],
                                esxi_machine,
                            ),
                        ),
                        *report.get_oracle_processors_fields(esxi_machine, metric_key),
                    ),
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
                    *report.get_metric_columns(esxi_machine._id, cloud_configuration[0]._id),
                    *report.get_software_component_counts(esxi_machine),
                ),
                *sheet_related_lines,
            ],
        }

    @classmethod
    def get_cloud_esxi_host_line_microsoft(
        cls,
        report: CloudReportContext,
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
    ):
        """Get report line for a cloud ESXi host (Microsoft variant).

        Used by VmwareVsphereVcloudTechnology when the ESXi host has a cloud configuration
        instead of a physical machine.

        Args:
            report: report instance.
            esxi_machine: the ESXi host abstract machine.
            cloud_configuration: list of cloud configuration records from _related.
            machine_completeness: machine completeness records from _related.
            operating_system: operating system software component or None.
            cluster_cores_data: dict with value/conflicted/default for cluster cores.
            number_of_hosts_in_cluster: number of hosts in cluster or None.
            vmotion_setting: vmotion enabled setting.
            virtual_configuration: virtual configuration object.
            cloud_esxi_warning: pre-computed warning string.
            windows_sheet_lines: pre-computed Windows sheet lines.
            sql_server_sheet_lines: pre-computed SQL Server sheet lines.
            sheet_related_lines: pre-computed sheet-related lines.
            vm_machine_lines: pre-computed VM machine lines.

        Returns:
            dict: dictionary with ReportFields.

        """
        from identification.reporting_utils.technologies.vmware_vsphere_vcloud import VmwareVsphereVcloudTechnology

        report_module = get_report_module(report)

        return {
            'data': [
                ReportField('Warnings', value=cloud_esxi_warning),
                ReportField('Machine Reliability', esxi_machine, '_reliability'),
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Machine Name', esxi_machine, 'hostname'),
                    ReportField(
                        'Machine Model',
                        value=get_full_cloud_configuration_model_name(cloud_configuration[0]),
                    ),
                    ReportField('Total Cluster Cores', **cluster_cores_data),
                    ReportField(
                        'Dynamically Provisioned',
                        value=VmwareVsphereVcloudTechnology.is_dynamically_provisioned(
                            vmotion_setting,
                            virtual_configuration,
                        ),
                    ),
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.CLOUD_SERVER,
                    esxi_machine,
                    ReportGroup(
                        'Hardware Inventory Details',
                        ReportField('Virtualization Technology', cloud_configuration[0], 'provider'),
                        ReportField('Cloud vCPUs', esxi_machine, 'number_of_logical_processors'),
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
                                report_module.metric_functions.get_cloud_machine_total_cores,
                                cloud_configuration[0],
                                esxi_machine,
                            ),
                        ),
                        ReportField(
                            'Minimum number of licensable physical cores',
                            **report_module.get_minimum_number_of_licensable_physical_cores(
                                **report_module.BaseTechnology.get_metric_function_data(
                                    report_module.metric_functions.get_cloud_machine_total_cores,
                                    cloud_configuration[0],
                                    esxi_machine,
                                ),
                            ),
                        ),
                        ReportField('Number of hosts in cluster', value=number_of_hosts_in_cluster),
                    ),
                    ReportGroup(
                        'Machine Scope',
                        ReportField(
                            'Environment Designation',
                            value=report_module.BaseTechnology.join_model_field_values(machine_completeness, 'env')
                            or (
                                report_module.environment_designation_physical_unknown_formula
                                if SddReportUtils.is_sql_server_sheet(report)
                                else 'Production'
                            ),
                        ),
                        ReportField('In/out of Scope', value='In Scope'),
                    ),
                    ReportGroup(
                        'Inventory Data',
                        ReportField('Count in Review', value=report_module.get_count_in_review(esxi_machine)),
                        ReportField(
                            'Last Successful Discovery',
                            value=report_module.get_last_successful_discovery(esxi_machine),
                        ),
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
    def _get_cloud_machine_line_microsoft(cls, report: CloudReportContext, machine):
        """Get report line for a standalone cloud machine (Microsoft variant).

        Args:
            report: report instance providing the report context contract.
            machine: ConsolidatedAbstractMachine with cloud configuration.

        Returns:
            dict or None: dictionary with ReportFields, or None if filtered out.

        """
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

        cloud_configuration = machine._related[paths.ConsolidatedAbstractMachine.to_cloud_config][0]
        machine_completeness = machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness]

        azure_info = get_azure_info_for_machine(machine, report.azure_context_lookup, report.sheet_name)

        any_unknown_sql_edition = report_module.has_unknown_sql_edition(machine)

        warning = (
            ' | '.join(
                filter(
                    None,
                    [
                        MicrosoftReportWarning.MISSING_WINDOWS_EDITION
                        if SddReportUtils.is_windows_sheet(report)
                        and report_module.is_windows_edition_missing(operating_system)
                        else None,
                        MicrosoftReportWarning.MISSING_OS if operating_system is None else None,
                        MicrosoftReportWarning.UNKNOWN_SQL_EDITION
                        if any_unknown_sql_edition and SddReportUtils.is_sql_server_sheet(report)
                        else None,
                        report_module.get_vcpu_details_warning(machine),
                        MicrosoftReportWarning.PROD_LICENSE_ON_NON_PROD_ENV
                        if azure_info
                        and report_module.computations.compute_environment_designation(
                            azure_info['offer_type'],
                            azure_info['subscription_name'],
                        )
                        == 'Non-Production'
                        and not report_module.computations.is_non_production_offer_type(azure_info['offer_type'])
                        else None,
                    ],
                ),
            )
            or None
        )

        windows_sheet_lines = formulas.cloud_vm_windows_groups() if SddReportUtils.is_windows_sheet(report) else []
        sql_server_sheet_lines = (
            formulas.cloud_vm_sql_groups(sheet_related_lines) if SddReportUtils.is_sql_server_sheet(report) else []
        )

        return {
            'data': [
                ReportGroup(
                    'Hardware Inventory Details',
                    ReportField('Virtual Machine L1', machine, 'hostname'),
                    ReportField('Machine Model', value=get_full_cloud_configuration_model_name(cloud_configuration)),
                    ReportField(
                        'Operating System',
                        operating_system,
                        'name',
                        value=report_module.get_full_operating_system_name(operating_system),
                    ),
                    ReportField('Machine Type', value=report_module.MACHINE_TYPE_MAP[machine]),
                    ReportField('vCPUs', value=machine.number_of_logical_processors),
                    ReportField('Powerstate', machine, 'powerstate'),
                ),
                ReportGroup(
                    'Machine Scope',
                    ReportField(
                        'Environment Designation',
                        value=report_module.computations.compute_environment_designation(
                            azure_info['offer_type'],
                            azure_info['subscription_name'],
                        )
                        if azure_info
                        else report_module.environment_designation_virtual_l1_formula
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
                *(
                    [
                        ReportGroup(
                            'Azure Information',
                            ReportField('Subscription Name', value=azure_info['subscription_name']),
                            ReportField('Subscription Id', value=azure_info['subscription_id']),
                            ReportField('Resource Group', value=azure_info['resource_group']),
                            ReportField('AHB Cores', value=azure_info['ahb_cores']),
                            ReportField('License Type', value=azure_info['license_type']),
                            ReportField('Offer Type', value=azure_info['offer_type']),
                            ReportField('Hybrid Benefit', value=azure_info['hybrid_benefit']),
                        ),
                    ]
                    if azure_info
                    and (SddReportUtils.is_windows_sheet(report) or SddReportUtils.is_windows_client_sheet(report))
                    else []
                ),
                *(
                    [
                        ReportGroup(
                            'Azure Information',
                            ReportField('Subscription Name', value=azure_info['subscription_name']),
                            ReportField('Subscription Id', value=azure_info['subscription_id']),
                            ReportField('Resource Group', value=azure_info['resource_group']),
                            ReportField('License Type', value=azure_info['license_type']),
                            ReportField('STD AHB Cores', value=azure_info['std_ahb_cores']),
                            ReportField('ENT AHB Cores', value=azure_info['ent_ahb_cores']),
                            ReportField('Offer Type', value=azure_info['offer_type']),
                            ReportField('Hybrid Benefit', value=azure_info['hybrid_benefit']),
                        ),
                    ]
                    if azure_info and SddReportUtils.is_sql_server_sheet(report)
                    else []
                ),
            ],
            'children': [
                *report.get_linetype_line(
                    LineType.AZURE_VIRTUAL_SERVER
                    if azure_info or cloud_configuration.provider == 'microsoft'
                    else LineType.VIRTUAL_SERVER_L1,
                    machine,
                    ReportField('Warnings', value=warning),
                    *report.get_metric_columns(machine._id),
                    *report.get_metric_columns(cloud_configuration._id),
                    *windows_sheet_lines,
                    *sql_server_sheet_lines,
                    *sheet_related_lines,
                ),
            ],
        }
