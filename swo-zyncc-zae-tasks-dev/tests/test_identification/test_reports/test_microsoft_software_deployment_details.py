# %%
import posixpath
import shutil
import tempfile
import zipfile

from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from xml.etree import ElementTree

import openpyxl

from zae_data_models import infrastructure, lansweeper, relations, snow

from taskrunner.graphdb import db
from taskrunner.task_utils.reporting import ExcelReport, ReportField
from taskrunner.test.factories import (
    infrastructure_factories,
    provided_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from identification.reporting_utils.sdd_report_utils import LineType, MicrosoftReportWarning
from identification.reports import microsoft_software_deployment_details
from identification.reports.microsoft_sdd_report_utils.computations import compute_environment_designation
from identification.reports.microsoft_sdd_report_utils.mappings import COLUMN_MAPPINGS, ROW_MAPPINGS
from identification.reports.microsoft_software_deployment_details import (
    MicrosoftSddReport,
    SheetName,
    _build_azure_ahb_row,
    _compute_azure_ahb_sql_paas_metrics,
    _get_azure_ahb_resource_context,
    _parse_azure_ahb_sku_json,
    _parse_azure_ahb_sku_name,
    _parse_azure_ahb_sku_tier,
    get_ad_ou,
    get_azure_ahb_sheet,
    get_last_successful_discovery,
    is_freeware_sql_edition,
    is_windows_edition_missing,
)
from shared import consolidated_paths as paths
from transformations.lookup_tables.vmware.versions import ALL_VCENTERS_LICENSING


def _flatten_line_types(lines):
    """Recursively extract all Line Type values from nested report lines."""
    result = []
    for line in lines:
        data = line.get('data', [])
        result.extend(
            field.value for field in data if getattr(field, 'header', None) == 'Line Type' and field.value is not None
        )
        for child in line.get('children', []):
            result.extend(
                field.value
                for field in child.get('data', [])
                if getattr(field, 'header', None) == 'Line Type' and field.value is not None
            )
            result.extend(_flatten_line_types(child.get('children', [])))
    return result


def _get_all_line_types(sheet):
    """Extract all Line Type values from a report sheet."""

    def _extract(lines):
        types = []
        for line in lines:
            types.extend(
                item.value
                for item in line.get('data', [])
                if getattr(item, 'header', None) == 'Line Type' and item.value
            )
            types.extend(_extract(line.get('children', [])))
        return types

    return _extract(sheet['data'])


class MicrosoftSddVmwareHierarchyMixin(ArangoZaeTestCase):
    """Mixin providing helper methods for setting up Microsoft SDD VMware test infrastructure.

    The Microsoft SDD fetches VMs from ESXi hosts by traversing:
    ESXi host <- (IsOn FROM) SoftwareComponent -> (Has TO) VmwareVirtualConfiguration -> (RefersTo TO) VM

    This requires a direct Has relation from the SoftwareComponent to VmwareVirtualConfiguration
    (in addition to the Has relation to VirtualConfiguration used by the Oracle SDD).
    """

    def _create_esxi_host(self, name='esxi-host'):
        """Create a standalone ESXi host with physical machine and CPU."""
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name=name,
            domain_name=None,
        )
        physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory(
            manufacturer='dell',
            number_of_cpus=2,
            number_of_sockets=2,
        )
        cpu = tangible_factories.ConsolidatedCpuFactory(
            number_of_cores=8,
            threads_per_core=2,
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name=name,
        )

        self.db.save_relation(abstract_machine, relations.IsOn(), physical_machine)
        self.db.save_relation(physical_machine, relations.Contains(), cpu)
        self.db.save_relation(machine_completeness, relations.Proves(), abstract_machine)

        return abstract_machine, physical_machine, cpu

    def _create_virtual_configuration(self, datacenter_name=None, cluster_name=None):
        """Create a VirtualConfiguration with optional datacenter and cluster names."""
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory(
            datacenter_name=datacenter_name,
            cluster_name=cluster_name,
            standalone_host=True if cluster_name is None else None,
        )
        vmware_virtual_configuration = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        self.db.save_relation(vmware_virtual_configuration, relations.IsA(), virtual_configuration)
        return virtual_configuration, vmware_virtual_configuration

    def _attach_esxi_host_to_virtual_configuration(
        self,
        esxi_host,
        virtual_configuration,
        vmware_virtual_configuration,
    ):
        """Attach an ESXi host to a virtual configuration using the correct relations for Microsoft SDD.

        Creates both:
        - SoftwareComponent Has VirtualConfiguration (for grouping in get_machines_lines)
        - SoftwareComponent Has VmwareVirtualConfiguration (for path_from_vmware_host_to_hosted_vms)
        """
        esxi_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='esxi',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(esxi_component, relations.IsOn(), esxi_host)
        self.db.save_relation(esxi_component, relations.Has(), virtual_configuration)
        # Needed for path_from_vmware_host_to_hosted_vms in Microsoft SDD
        self.db.save_relation(esxi_component, relations.Has(), vmware_virtual_configuration)
        return esxi_component

    def _create_vm_with_sql_server(self, vmware_virtual_configuration, name='vm-sql'):
        """Create a VMware VM with Windows OS and SQL Server (standard edition).

        The VM is connected to the vmware_virtual_configuration via RefersTo.
        SQL Server (standard edition) is a non-freeware edition that will trigger
        has_non_freeware_sql_server() to return True.
        """
        vm = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name=name,
            domain_name=None,
        )
        # Windows OS component — required for the `vms` filter (name='windows') in
        # get_vmware_host_machine_line
        windows_os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='windows',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
            publisher='microsoft',
        )
        # SQL Server standard (non-freeware) component
        sql_server = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition='standard',
            version='2019',
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(
            name='MSSQLSERVER',
            status=None,
        )
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='corp',
            application='erp',
            machine_name=name,
            license_metric_applied='proc',
            env='production',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name=name,
        )

        self.db.save_relation(windows_os, relations.IsOn(), vm)
        self.db.save_relation(sql_server, relations.IsOn(), vm)
        self.db.save_relation(sql_server, relations.Has(), db_instance)
        self.db.save_relation(db_completeness, relations.Proves(), vm)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance)
        self.db.save_relation(machine_completeness, relations.Proves(), vm)
        # Connect VM to the VmwareVirtualConfiguration (for path_from_vmware_host_to_hosted_vms)
        self.db.save_relation(vmware_virtual_configuration, relations.RefersTo(), vm)

        return vm

    def _create_vm_without_sql_server(self, vmware_virtual_configuration, name='vm-nosql'):
        """Create a VMware VM with Windows OS but no SQL Server."""
        vm = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name=name,
            domain_name=None,
        )
        windows_os = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='windows',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
            publisher='microsoft',
            edition=None,
            version=None,
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name=name,
        )

        self.db.save_relation(windows_os, relations.IsOn(), vm)
        self.db.save_relation(machine_completeness, relations.Proves(), vm)
        self.db.save_relation(vmware_virtual_configuration, relations.RefersTo(), vm)

        return vm

    def _create_vcenter_host(self, virtual_configuration, version=None):
        """Create a vCenter server host and attach it to the virtual configuration."""
        if version is None:
            version = ALL_VCENTERS_LICENSING['7.0.0']['version']

        vcenter_host = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='vcenter-host',
            domain_name=None,
        )
        vcenter_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name='vcenter-host',
        )
        vcenter_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='vmware',
            name='vcenter server',
            type=infrastructure.SoftwareComponentType.OTHER,
            version=version,
        )

        self.db.save_relation(vcenter_completeness, relations.Proves(), vcenter_host)
        self.db.save_relation(vcenter_component, relations.IsOn(), vcenter_host)
        self.db.save_relation(vcenter_component, relations.Manages(), virtual_configuration)

        return vcenter_host, vcenter_component

    def _get_sql_server_sheet_data(self):
        """Run MicrosoftSddReport for SQL Server sheet and return the sheet data."""
        report = MicrosoftSddReport(sheet_name='SQL Server')
        sheet = report.get_sql_server_sheet()
        return sheet


class TestSqlServerHierarchyCreation(MicrosoftSddVmwareHierarchyMixin):
    """Tests that the SQL Server tab creates the correct VMware hierarchy in the report."""

    def test_hierarchy_created_when_vcenter_vm_has_sql_server(self):
        """SQL Server tab creates the hierarchy when a vCenter VM has SQL Server.

        Expected output structure:
        - Datacenter line
          - Cluster line
                        - Physical Machine (host1) with SQL Server VM child
                        - Physical Machine (host2) — included because cluster has SQL Server content
        """
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            datacenter_name='dc1',
            cluster_name='cluster1',
        )

        # Two ESXi hosts in the same cluster
        host1, _, _ = self._create_esxi_host(name='esxi-host-1')
        host2, _, _ = self._create_esxi_host(name='esxi-host-2')

        self._attach_esxi_host_to_virtual_configuration(host1, virtual_configuration, vmware_virtual_configuration)
        self._attach_esxi_host_to_virtual_configuration(host2, virtual_configuration, vmware_virtual_configuration)

        # Only host1 has a SQL Server VM
        self._create_vm_with_sql_server(vmware_virtual_configuration, name='vm-sql-1')

        # Create vCenter (All vCenters type — version 7.0.0)
        self._create_vcenter_host(virtual_configuration)

        sheet = self._get_sql_server_sheet_data()
        line_types = _get_all_line_types(sheet)

        self.assertIn(LineType.CLUSTER, line_types, 'Cluster line should be present')

        # Both Physical Machine lines should be present (host1 and host2)
        physical_machine_count = line_types.count(LineType.PHYSICAL_MACHINE)
        self.assertEqual(
            2,
            physical_machine_count,
            f'Both ESXi hosts should appear in the cluster, got {physical_machine_count} Physical Machine lines',
        )

    def test_all_cluster_hosts_shown_when_any_vm_has_sql_server(self):
        """All cluster hosts appear even if only one host has a SQL Server VM."""
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            cluster_name='cluster1',
        )

        host1, _, _ = self._create_esxi_host(name='esxi-host-1')
        host2, _, _ = self._create_esxi_host(name='esxi-host-2')

        self._attach_esxi_host_to_virtual_configuration(host1, virtual_configuration, vmware_virtual_configuration)
        self._attach_esxi_host_to_virtual_configuration(host2, virtual_configuration, vmware_virtual_configuration)

        # host2 has SQL Server VM, host1 does not
        self._create_vm_with_sql_server(vmware_virtual_configuration, name='vm-sql')
        self._create_vcenter_host(virtual_configuration)

        sheet = self._get_sql_server_sheet_data()
        line_types = _get_all_line_types(sheet)

        physical_machine_count = line_types.count(LineType.PHYSICAL_MACHINE)
        self.assertEqual(
            2,
            physical_machine_count,
            'Both cluster hosts should appear',
        )

    def test_hierarchy_not_created_when_no_sql_server(self):
        """SQL Server tab shows no vCenter/cluster hierarchy when no VMs have SQL Server."""
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            datacenter_name='dc1',
            cluster_name='cluster1',
        )

        host1, _, _ = self._create_esxi_host(name='esxi-host-1')
        self._attach_esxi_host_to_virtual_configuration(host1, virtual_configuration, vmware_virtual_configuration)

        # No SQL Server VMs — only a Windows VM with no SQL Server
        self._create_vm_without_sql_server(vmware_virtual_configuration, name='vm-no-sql')
        self._create_vcenter_host(virtual_configuration)

        sheet = self._get_sql_server_sheet_data()
        line_types = _get_all_line_types(sheet)

        self.assertNotIn(LineType.CLUSTER, line_types, 'Cluster line should be absent (no SQL Server)')
        self.assertNotIn(LineType.PHYSICAL_MACHINE, line_types, 'No physical machine lines when no SQL Server')

    def test_standalone_esxi_host_with_sql_server_vm_appears(self):
        """A standalone ESXi host (not vCenter-managed) appears when it has a SQL Server VM."""
        # standalone_host=True (no cluster, no vcenter)
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration()
        # No vcenter — non-vcenter machine

        host, _, _ = self._create_esxi_host(name='standalone-esxi')
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_virtual_configuration)
        self._create_vm_with_sql_server(vmware_virtual_configuration, name='vm-sql')

        sheet = self._get_sql_server_sheet_data()
        line_types = _get_all_line_types(sheet)

        self.assertIn(
            LineType.PHYSICAL_MACHINE,
            line_types,
            'Standalone ESXi host should appear when it has a SQL Server VM',
        )

    def test_standalone_esxi_host_without_sql_server_does_not_appear(self):
        """A standalone ESXi host without SQL Server VMs is not shown in the SQL Server tab."""
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration()

        host, _, _ = self._create_esxi_host(name='standalone-esxi')
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_virtual_configuration)
        self._create_vm_without_sql_server(vmware_virtual_configuration, name='vm-no-sql')

        sheet = self._get_sql_server_sheet_data()
        line_types = _get_all_line_types(sheet)

        self.assertNotIn(LineType.PHYSICAL_MACHINE, line_types, 'Host without SQL Server should not appear')

    def test_get_vmware_machines_and_hosts_lines_returns_tuple(self):
        """get_vmware_machines_and_hosts_lines returns a (list, bool) tuple."""
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            cluster_name='cluster1',
        )
        host, _, _ = self._create_esxi_host(name='esxi-host')
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_virtual_configuration)

        [host] = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            _id=host._id,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cloud_config,
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
            ],
        )

        report = MicrosoftSddReport(sheet_name='SQL Server')
        result = report.get_vmware_machines_and_hosts_lines(virtual_configuration, [host])

        self.assertIsInstance(result, tuple, 'Method should return a tuple (list, bool)')
        self.assertEqual(2, len(result), 'Tuple should have exactly 2 elements')
        lines, has_content = result
        self.assertIsInstance(lines, list, 'First element should be a list')
        self.assertIsInstance(has_content, bool, 'Second element should be a bool')

    def test_get_hyper_v_machines_and_hosts_lines_returns_tuple(self):
        """get_hyper_v_machines_and_hosts_lines returns a (list, bool) tuple."""
        virtual_configuration = infrastructure_factories.ConsolidatedVirtualConfigurationFactory()
        hyper_v_configuration = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        self.db.save_relation(hyper_v_configuration, relations.IsA(), virtual_configuration)

        host, _, _ = self._create_esxi_host(name='hyper-v-host')
        hyper_v_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='hyper-v',
            type=infrastructure.SoftwareComponentType.OTHER,
        )
        self.db.save_relation(hyper_v_component, relations.IsOn(), host)
        self.db.save_relation(hyper_v_component, relations.Has(), hyper_v_configuration)

        [host] = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            _id=host._id,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_db_instance,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
            ],
        )

        report = MicrosoftSddReport(sheet_name='SQL Server')
        result = report.get_hyper_v_machines_and_hosts_lines(virtual_configuration, [host])

        self.assertIsInstance(result, tuple, 'Method should return a tuple (list, bool)')
        self.assertEqual(2, len(result), 'Tuple should have exactly 2 elements')
        lines, has_content = result
        self.assertIsInstance(lines, list, 'First element should be a list')
        self.assertIsInstance(has_content, bool, 'Second element should be a bool')


class TestComputeEnvironmentDesignation(ZaeTestCase):
    def test_none_returns_production(self):
        self.assertEqual('Production', compute_environment_designation(None))

    def test_empty_string_returns_production(self):
        self.assertEqual('Production', compute_environment_designation(''))

    def test_enterprise_agreement_returns_production(self):
        self.assertEqual('Production', compute_environment_designation('EnterpriseAgreement_2014-09-01'))

    def test_csp_returns_production(self):
        self.assertEqual('Production', compute_environment_designation('CSP_MG_2017-12-01'))

    def test_msdn_returns_non_production(self):
        self.assertEqual('Non-Production', compute_environment_designation('MSDNDevTest_2014-09-01'))

    def test_dev_keyword_returns_non_production(self):
        self.assertEqual('Non-Production', compute_environment_designation('DevTest_something'))

    def test_test_keyword_returns_non_production(self):
        self.assertEqual('Non-Production', compute_environment_designation('something_test_env'))

    def test_case_insensitive_msdn(self):
        self.assertEqual('Non-Production', compute_environment_designation('msdn_offer'))

    def test_case_insensitive_dev(self):
        self.assertEqual('Non-Production', compute_environment_designation('SomethingDEV'))

    def test_subscription_name_none_returns_production(self):
        self.assertEqual('Production', compute_environment_designation('EnterpriseAgreement_2014-09-01', None))

    def test_subscription_name_production_returns_production(self):
        self.assertEqual(
            'Production',
            compute_environment_designation('EnterpriseAgreement_2014-09-01', 'My-Prod-Subscription'),
        )

    def test_subscription_name_test_keyword_returns_non_production(self):
        self.assertEqual(
            'Non-Production',
            compute_environment_designation('EnterpriseAgreement_2014-09-01', 'My-Test-Subscription'),
        )

    def test_subscription_name_acceptance_keyword_returns_non_production(self):
        self.assertEqual(
            'Non-Production',
            compute_environment_designation('EnterpriseAgreement_2014-09-01', 'My-Acceptance-Subscription'),
        )

    def test_subscription_name_development_keyword_returns_non_production(self):
        self.assertEqual(
            'Non-Production',
            compute_environment_designation('EnterpriseAgreement_2014-09-01', 'My-Development-Subscription'),
        )

    def test_subscription_name_case_insensitive(self):
        self.assertEqual(
            'Non-Production',
            compute_environment_designation('EnterpriseAgreement_2014-09-01', 'MY-TEST-SUB'),
        )

    def test_subscription_name_abbreviation_token_returns_non_production(self):
        names = [
            'dev-name',
            'acc-billing',
            'tst-app',
            'corp-dev-app',
            'corp-tst-eu',
            'corp-app-acc',
            'CORP-APP-DEV',
            'corp_app_acc',
            'corp app tst',
        ]
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(
                    'Non-Production',
                    compute_environment_designation('EnterpriseAgreement_2014-09-01', name),
                )

    def test_subscription_name_abbreviation_inside_word_returns_production(self):
        for name in ['corp-accounting-prod', 'corp-device-prod', 'devops', 'deviation', 'accounting', 'tstar']:
            with self.subTest(name=name):
                self.assertEqual(
                    'Production',
                    compute_environment_designation('EnterpriseAgreement_2014-09-01', name),
                )


class TestIsWindowsEditionMissing(ZaeTestCase):
    """Unit tests for is_windows_edition_missing."""

    @staticmethod
    def _os(name='windows', edition=None, version=None):
        return SimpleNamespace(name=name, edition=edition, version=version)

    def test_no_operating_system(self):
        self.assertFalse(is_windows_edition_missing(None))

    def test_windows_without_edition_is_missing(self):
        self.assertTrue(is_windows_edition_missing(self._os(version='2019')))

    def test_windows_client_version_without_edition_is_not_missing(self):
        self.assertFalse(is_windows_edition_missing(self._os(version='10')))

    def test_bare_server_edition_is_missing(self):
        self.assertTrue(is_windows_edition_missing(self._os(edition='server', version='2003')))

    def test_specific_server_edition_is_not_missing(self):
        self.assertFalse(is_windows_edition_missing(self._os(edition='server standard', version='2019')))

    def test_other_operating_system_is_not_missing(self):
        self.assertFalse(is_windows_edition_missing(self._os(name='linux', edition='server')))


class TestIsFreewareSqlEdition(ZaeTestCase):
    """Unit tests for is_freeware_sql_edition."""

    def test_express_is_freeware(self):
        self.assertTrue(is_freeware_sql_edition('express'))

    def test_developer_is_freeware(self):
        self.assertTrue(is_freeware_sql_edition('developer'))

    def test_compact_is_freeware(self):
        self.assertTrue(is_freeware_sql_edition('compact'))

    def test_standard_is_not_freeware(self):
        self.assertFalse(is_freeware_sql_edition('standard'))

    def test_enterprise_is_not_freeware(self):
        self.assertFalse(is_freeware_sql_edition('enterprise'))

    def test_none_is_not_freeware(self):
        self.assertFalse(is_freeware_sql_edition(None))

    def test_empty_string_is_not_freeware(self):
        self.assertFalse(is_freeware_sql_edition(''))

    def test_express_case_insensitive(self):
        self.assertTrue(is_freeware_sql_edition('Express 2019'))

    def test_standard_case_insensitive(self):
        self.assertFalse(is_freeware_sql_edition('Standard Edition'))


def _extract_warnings_from_sheet(sheet):
    """Recursively collect all non-empty Warnings field values from a report sheet."""
    warnings = []

    def _scan(items):
        for item in items:
            if isinstance(item, dict):
                warnings.extend(
                    field.value
                    for field in item.get('data', [])
                    if getattr(field, 'header', None) == 'Warnings' and field.value
                )
                _scan(item.get('children', []))

    _scan(sheet['data'])
    return warnings


class TestUnknownSqlEditionWarning(ArangoZaeTestCase):
    """Integration tests for the any_unknown_sql_edition warning logic.

    Covers three behavioral requirements:
    1. Machines proven by AllSqlServers are excluded from the unknown-edition check.
    2. A SQL Server component with no edition and no non-freeware edition triggers the warning.
    3. Freeware editions (express, developer) alongside a no-edition component do not suppress
       the warning; only a non-freeware edition (standard, enterprise) suppresses it.
    """

    def _create_unclassified_sql_machine(self, sql_edition=None, name='sql-vm'):
        """Create an unclassified machine with a SQL Server component and a DB instance.

        The machine has no physical or virtual infrastructure, so it ends up in
        get_unclassified_machines_lines(). sql_edition=None simulates the case where
        Lansweeper AllSoftware reports SQL Server without a known edition.
        """
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name=name,
            domain_name=None,
        )
        sql_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition=sql_edition,
            version='2019',
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(
            name='MSSQLSERVER',
            status=None,
        )
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='corp',
            application='erp',
            machine_name=name,
            license_metric_applied='proc',
            env='production',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name=name,
        )
        self.db.save_relation(sql_component, relations.IsOn(), machine)
        self.db.save_relation(sql_component, relations.Has(), db_instance)
        self.db.save_relation(db_completeness, relations.Proves(), machine)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance)
        self.db.save_relation(machine_completeness, relations.Proves(), machine)
        return machine, sql_component

    def _get_sql_server_sheet(self):
        return MicrosoftSddReport(sheet_name='SQL Server').get_sql_server_sheet()

    def test_warning_shown_when_sql_has_no_edition_and_no_all_sql_servers(self):
        """UNKNOWN_SQL_EDITION warning is shown when SQL Server has no edition and no AllSqlServers data."""
        self._create_unclassified_sql_machine(sql_edition=None)
        sheet = self._get_sql_server_sheet()
        warnings = _extract_warnings_from_sheet(sheet)
        self.assertTrue(
            any(MicrosoftReportWarning.UNKNOWN_SQL_EDITION in w for w in warnings),
            f'Expected UNKNOWN_SQL_EDITION in warnings, got: {warnings}',
        )

    def test_warning_suppressed_when_machine_has_all_sql_servers_relation(self):
        """UNKNOWN_SQL_EDITION warning is suppressed when the machine is proven by AllSqlServers."""
        machine, _ = self._create_unclassified_sql_machine(sql_edition=None)
        all_sql_servers = lansweeper.AllSqlServers()
        self.db.save(all_sql_servers)
        self.db.save_relation(all_sql_servers, relations.Proves(), machine)
        sheet = self._get_sql_server_sheet()
        warnings = _extract_warnings_from_sheet(sheet)
        self.assertFalse(
            any(MicrosoftReportWarning.UNKNOWN_SQL_EDITION in w for w in warnings),
            f'Expected no UNKNOWN_SQL_EDITION when AllSqlServers present, got: {warnings}',
        )

    def test_warning_suppressed_by_non_freeware_edition(self):
        """UNKNOWN_SQL_EDITION warning is suppressed when a non-freeware SQL Server edition is also present."""
        machine, _ = self._create_unclassified_sql_machine(sql_edition=None)
        standard_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition='standard',
        )
        self.db.save_relation(standard_component, relations.IsOn(), machine)
        sheet = self._get_sql_server_sheet()
        warnings = _extract_warnings_from_sheet(sheet)
        self.assertFalse(
            any(MicrosoftReportWarning.UNKNOWN_SQL_EDITION in w for w in warnings),
            f'Expected no UNKNOWN_SQL_EDITION when standard edition present, got: {warnings}',
        )

    def test_warning_not_suppressed_by_freeware_edition_alongside_no_edition(self):
        """UNKNOWN_SQL_EDITION warning fires when a freeware edition co-exists with a no-edition component.

        Express/developer/compact editions do not count as authoritative — the warning is still shown
        to signal that the effective edition (assumed STD) is uncertain.
        """
        machine, _ = self._create_unclassified_sql_machine(sql_edition=None)
        express_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition='express',
        )
        self.db.save_relation(express_component, relations.IsOn(), machine)
        sheet = self._get_sql_server_sheet()
        warnings = _extract_warnings_from_sheet(sheet)
        self.assertTrue(
            any(MicrosoftReportWarning.UNKNOWN_SQL_EDITION in w for w in warnings),
            f'Expected UNKNOWN_SQL_EDITION when only freeware edition present, got: {warnings}',
        )

    def test_ssrs_component_with_no_edition_triggers_warning(self):
        """UNKNOWN_SQL_EDITION warning fires when SQL Server Reporting Services has no edition.

        SSRS is listed alongside SQL Server in the unknown-edition check because it shares
        the same licensing implications.
        """
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='ssrs-vm',
            domain_name=None,
        )
        ssrs_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server reporting services',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition=None,
        )
        sql_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
            edition=None,
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(name='SSRS', status=None)
        db_completeness = provided_factories.DatabaseCompletenessFactory(
            bu_location='corp',
            application='reporting',
            machine_name='ssrs-vm',
            license_metric_applied='proc',
            env='production',
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name='ssrs-vm',
        )
        self.db.save_relation(ssrs_component, relations.IsOn(), machine)
        self.db.save_relation(sql_component, relations.IsOn(), machine)
        self.db.save_relation(sql_component, relations.Has(), db_instance)
        self.db.save_relation(db_completeness, relations.Proves(), machine)
        self.db.save_relation(db_completeness, relations.Proves(), db_instance)
        self.db.save_relation(machine_completeness, relations.Proves(), machine)
        sheet = self._get_sql_server_sheet()
        warnings = _extract_warnings_from_sheet(sheet)
        self.assertTrue(
            any(MicrosoftReportWarning.UNKNOWN_SQL_EDITION in w for w in warnings),
            f'Expected UNKNOWN_SQL_EDITION for SSRS with no edition, got: {warnings}',
        )


class TestGetAdOu(ArangoZaeTestCase):
    def _create_machine(self, name='machine'):
        return infrastructure_factories.ConsolidatedAbstractMachineFactory(name=name, domain_name=None)

    def _prove_with_lansweeper(self, machine, **fields):
        device = lansweeper.AllDevices(**fields)
        self.db.save(device)
        self.db.save_relation(device, relations.Proves(), machine)
        return device

    def _prove_with_deployment_check(self, machine, **fields):
        deployment_check = snow.DeploymentCheck(**fields)
        self.db.save(deployment_check)
        self.db.save_relation(deployment_check, relations.Proves(), machine)
        return deployment_check

    def _prove_with_all_computers(self, machine, **fields):
        all_computers = snow.AllComputers(**fields)
        self.db.save(all_computers)
        self.db.save_relation(all_computers, relations.Proves(), machine)
        return all_computers

    def test_uses_lansweeper_ad_ou_when_only_lansweeper_present(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, ad_ou='OU=Servers,OU=Corp')
        self.assertEqual(get_ad_ou(machine), 'OU=Servers,OU=Corp')

    def test_uses_snow_ad_distinguished_name_when_only_snow_present(self):
        machine = self._create_machine()
        self._prove_with_deployment_check(
            machine,
            ad_distinguished_name='CN=SERVER01,OU=Servers,OU=Domain Controllers,DC=corp,DC=example,DC=com',
        )
        self.assertEqual(
            get_ad_ou(machine),
            'CN=SERVER01,OU=Servers,OU=Domain Controllers,DC=corp,DC=example,DC=com',
        )

    def test_uses_snow_distinguished_name_when_ad_distinguished_name_missing(self):
        machine = self._create_machine()
        self._prove_with_deployment_check(
            machine,
            distinguished_name='CN=SERVER01,OU=Servers,DC=corp,DC=example,DC=com',
        )
        self.assertEqual(get_ad_ou(machine), 'CN=SERVER01,OU=Servers,DC=corp,DC=example,DC=com')

    def test_uses_all_computers_distinguished_name_when_only_all_computers_present(self):
        machine = self._create_machine()
        self._prove_with_all_computers(machine, distinguished_name='CN=SERVER01,OU=Servers,DC=corp,DC=com')
        self.assertEqual(get_ad_ou(machine), 'CN=SERVER01,OU=Servers,DC=corp,DC=com')

    def test_all_computers_wins_over_deployment_check_when_populated(self):
        machine = self._create_machine()
        self._prove_with_all_computers(machine, distinguished_name='CN=SERVER01,OU=AllComputers,DC=corp,DC=com')
        self._prove_with_deployment_check(
            machine,
            ad_distinguished_name='CN=SERVER01,OU=DeploymentCheck,DC=corp,DC=com',
        )
        self.assertEqual(get_ad_ou(machine), 'CN=SERVER01,OU=AllComputers,DC=corp,DC=com')

    def test_falls_back_to_deployment_check_when_all_computers_distinguished_name_is_blank(self):
        """Value-based fallback: a blank AllComputers value still falls through to DeploymentCheck."""
        machine = self._create_machine()
        self._prove_with_all_computers(machine, distinguished_name='NULL')
        self._prove_with_deployment_check(
            machine,
            ad_distinguished_name='CN=SERVER01,OU=DeploymentCheck,DC=corp,DC=com',
        )
        self.assertEqual(get_ad_ou(machine), 'CN=SERVER01,OU=DeploymentCheck,DC=corp,DC=com')

    def test_both_present_snow_wins_when_lansweeper_value_is_blank(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, ad_ou='NULL')
        self._prove_with_deployment_check(
            machine,
            ad_distinguished_name='CN=SERVER01,OU=Servers,DC=corp,DC=com',
        )
        self.assertEqual(get_ad_ou(machine), 'CN=SERVER01,OU=Servers,DC=corp,DC=com')

    def test_both_present_lansweeper_wins_when_usable(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, ad_ou='OU=Servers,OU=Corp')
        self._prove_with_deployment_check(
            machine,
            ad_distinguished_name='CN=SERVER01,OU=Other,DC=corp,DC=com',
        )
        self.assertEqual(get_ad_ou(machine), 'OU=Servers,OU=Corp')

    def test_returns_none_when_neither_source_has_data(self):
        machine = self._create_machine()
        self.assertIsNone(get_ad_ou(machine))


class TestGetLastSuccessfulDiscovery(ArangoZaeTestCase):
    def _create_machine(self, name='machine'):
        return infrastructure_factories.ConsolidatedAbstractMachineFactory(name=name, domain_name=None)

    def _prove_with_lansweeper(self, machine, **fields):
        device = lansweeper.AllDevices(**fields)
        self.db.save(device)
        self.db.save_relation(device, relations.Proves(), machine)
        return device

    def _prove_with_deployment_check(self, machine, **fields):
        deployment_check = snow.DeploymentCheck(**fields)
        self.db.save(deployment_check)
        self.db.save_relation(deployment_check, relations.Proves(), machine)
        return deployment_check

    def _prove_with_all_computers(self, machine, **fields):
        all_computers = snow.AllComputers(**fields)
        self.db.save(all_computers)
        self.db.save_relation(all_computers, relations.Proves(), machine)
        return all_computers

    def test_uses_lansweeper_value_when_only_lansweeper_present(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, last_successful_discovery='2026-01-15')
        self.assertEqual(get_last_successful_discovery(machine), '2026-01-15')

    def test_uses_max_of_snow_last_active_fields_when_only_deployment_check_present(self):
        machine = self._create_machine()
        self._prove_with_deployment_check(
            machine,
            ad_last_active='2026-02-01',
            cloud_last_active='2026-03-10',
            last_active='2026-01-01',
        )
        self.assertEqual(get_last_successful_discovery(machine), '2026-03-10')

    def test_uses_last_logon_when_it_is_the_most_recent_snow_field(self):
        machine = self._create_machine()
        self._prove_with_deployment_check(
            machine,
            ad_last_active='2026-02-01',
            last_logon='2026-05-20',
        )
        self.assertEqual(get_last_successful_discovery(machine), '2026-05-20')

    def test_uses_all_computers_last_scanned_when_only_all_computers_present(self):
        machine = self._create_machine()
        self._prove_with_all_computers(machine, last_scanned='2026-04-05')
        self.assertEqual(get_last_successful_discovery(machine), '2026-04-05')

    def test_all_computers_present_wins_over_deployment_check(self):
        machine = self._create_machine()
        self._prove_with_all_computers(machine, last_scanned='2026-04-05')
        self._prove_with_deployment_check(machine, last_active='2026-03-10')
        self.assertEqual(get_last_successful_discovery(machine), '2026-04-05')

    def test_all_computers_present_with_blank_last_scanned_does_not_fall_back_to_deployment_check(self):
        machine = self._create_machine()
        self._prove_with_all_computers(machine, last_scanned='NULL')
        self._prove_with_deployment_check(machine, last_active='2026-03-10')
        self.assertIsNone(get_last_successful_discovery(machine))

    def test_both_present_snow_wins_when_lansweeper_value_is_blank(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, last_successful_discovery='NULL')
        self._prove_with_deployment_check(machine, last_active='2026-03-10')
        self.assertEqual(get_last_successful_discovery(machine), '2026-03-10')

    def test_both_present_lansweeper_wins_when_usable(self):
        machine = self._create_machine()
        self._prove_with_lansweeper(machine, last_successful_discovery='2026-01-15')
        self._prove_with_deployment_check(machine, last_active='2026-03-10')
        self.assertEqual(get_last_successful_discovery(machine), '2026-01-15')

    def test_returns_none_when_neither_source_has_data(self):
        machine = self._create_machine()
        self.assertIsNone(get_last_successful_discovery(machine))


class TestWindowsClientSheet(MicrosoftSddVmwareHierarchyMixin):
    def _create_unclassified_windows_machine(self, name, edition):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name=name, domain_name=None)
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='windows',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
            publisher='microsoft',
            edition=edition,
        )
        machine_completeness = provided_factories.MachineCompletenessFactory(
            bu_location='corp',
            env='production',
            machine_name=name,
        )
        self.db.save_relation(operating_system, relations.IsOn(), machine)
        self.db.save_relation(machine_completeness, relations.Proves(), machine)
        return machine

    def _create_win_client_vm(self, vmware_virtual_configuration, name='vm-winclient'):
        machine = self._create_unclassified_windows_machine(name, 'professional')
        self.db.save_relation(vmware_virtual_configuration, relations.RefersTo(), machine)
        return machine

    def test_windows_client_host_warns_when_edition_is_missing(self):
        host, _, _ = self._create_esxi_host(name='hyper-v-host')
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='windows',
            type=infrastructure.SoftwareComponentType.OPERATING_SYSTEM,
            publisher='microsoft',
            edition=None,
            version=None,
        )
        self.db.save_relation(operating_system, relations.IsOn(), host)
        [host] = db.filter(
            infrastructure.ConsolidatedAbstractMachine,
            _id=host._id,
            select_related=[
                paths.ConsolidatedAbstractMachine.to_cpu,
                paths.ConsolidatedAbstractMachine.to_machine_completeness,
                paths.ConsolidatedAbstractMachine.to_physical_machine,
                paths.ConsolidatedAbstractMachine.to_software_component,
            ],
        )

        line = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_hyper_v_host_machine_line(host)
        warnings = [
            field.value
            for field in line.get('data', [])
            if getattr(field, 'header', None) == 'Warnings' and field.value
        ]
        self.assertTrue(
            any(MicrosoftReportWarning.MISSING_WINDOWS_EDITION in warning for warning in warnings),
            f'Expected missing Windows edition warning, got: {warnings}',
        )

    def test_windows_client_sheet_contains_only_win_client_rows(self):
        self._create_unclassified_windows_machine('win-client', 'professional')
        self._create_unclassified_windows_machine('win-server', 'server standard')

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()

        self.assertEqual(1, len(sheet['data']))

    def test_windows_sheet_excludes_win_client_rows(self):
        self._create_unclassified_windows_machine('win-client', 'professional')
        self._create_unclassified_windows_machine('win-server', 'server standard')

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS).get_report()

        self.assertEqual(1, len(sheet['data']))

    def test_windows_client_sheet_includes_host_with_client_vm(self):
        virtual_configuration, vmware_configuration = self._create_virtual_configuration(cluster_name='cluster')
        host, _, _ = self._create_esxi_host()
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_configuration)
        self._create_win_client_vm(vmware_configuration)

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()

        self.assertIn(LineType.PHYSICAL_MACHINE, _get_all_line_types(sheet))

    def test_windows_client_header_omits_server_licensing_groups(self):
        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()
        group_names = {name for start, end in sheet['column_groups'] for name in (start[0], end[0])}

        self.assertNotIn('Windows Datacenter Licensing Scenarios (core licenses per host/physical)', group_names)
        self.assertNotIn('Windows Standard Licensing Scenarios (core licenses per host/physical)', group_names)

    def test_win_client_machines_excluded_from_windows_sheet(self):
        """WIN_CLIENT machines do not appear in the Windows Server sheet.

        With one WIN_CLIENT and one WIN_SVR machine in the database, the Windows sheet must
        contain exactly one machine line (the WIN_SVR), confirming WIN_CLIENT is filtered out.
        """
        self._create_unclassified_windows_machine('win-client-machine', 'professional')
        self._create_unclassified_windows_machine('win-server-machine', 'server standard')

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS).get_report()

        self.assertEqual(
            1,
            len(sheet['data']),
            'Only the WIN_SVR machine should appear in the Windows sheet; WIN_CLIENT must be filtered out',
        )

    def test_vmware_host_excluded_from_windows_client_sheet_when_no_win_client_vms(self):
        """An ESXi host with only WIN_SVR VMs is not shown in the Windows Client sheet.

        The host is pruned when none of its VMs produce Windows Client lines — the host
        line would have only its own PHYSICAL_SERVER entry as a child, which does not meet
        the len(children) > 1 inclusion threshold for non-Windows sheets.
        """
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            cluster_name='cluster-svronly',
        )
        host, _, _ = self._create_esxi_host(name='esxi-svronly')
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_virtual_configuration)
        # WIN_SVR VM — uses default edition=None which resolves to WIN_SVR_STD for virtual machines
        self._create_vm_without_sql_server(vmware_virtual_configuration, name='vm-winsvr')

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()
        line_types = _get_all_line_types(sheet)

        self.assertNotIn(
            LineType.PHYSICAL_SERVER,
            line_types,
            'ESXi host with only WIN_SVR VMs should not appear in the Windows Client sheet',
        )

    def test_vmware_host_appears_in_windows_client_sheet_when_has_win_client_vms(self):
        """An ESXi host is included in the Windows Client sheet when at least one hosted VM is WIN_CLIENT.

        The WIN_CLIENT VM produces a valid child line for the host, causing len(children) > 1
        and triggering the host's inclusion in the sheet.
        """
        virtual_configuration, vmware_virtual_configuration = self._create_virtual_configuration(
            cluster_name='cluster-winclient',
        )
        host, _, _ = self._create_esxi_host(name='esxi-winclient')
        self._attach_esxi_host_to_virtual_configuration(host, virtual_configuration, vmware_virtual_configuration)
        self._create_win_client_vm(vmware_virtual_configuration, name='vm-winclient')

        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()
        line_types = _get_all_line_types(sheet)

        self.assertIn(
            LineType.PHYSICAL_SERVER,
            line_types,
            'ESXi host with WIN_CLIENT VMs should appear in the Windows Client sheet',
        )

    def test_windows_client_header_omits_licensing_scenario_column_groups(self):
        """Windows Client sheet header does not include Windows licensing scenario column groups.

        The Windows Server sheet exposes datacenter and standard licensing scenario groups
        ('Windows Datacenter Licensing Scenarios …' and 'Windows Standard Licensing Scenarios …').
        The Windows Client sheet must not include these groups.
        """
        sheet = MicrosoftSddReport(sheet_name=SheetName.WINDOWS_CLIENT).get_windows_client_sheet()

        # Collect all group names referenced in column_groups
        group_names = {name for start, end in sheet['column_groups'] for name in (start[0], end[0])}

        self.assertNotIn(
            'Windows Datacenter Licensing Scenarios (core licenses per host/physical)',
            group_names,
            'Windows Client sheet must not include the Datacenter licensing scenario column group',
        )
        self.assertNotIn(
            'Windows Standard Licensing Scenarios (core licenses per host/physical)',
            group_names,
            'Windows Client sheet must not include the Standard licensing scenario column group',
        )


class TestAzureAhbHelpers(ZaeTestCase):
    def test_parse_sku_helpers(self):
        sku = '{"name":"GP_Gen5_2","tier":"GeneralPurpose"}'

        self.assertEqual({'name': 'GP_Gen5_2', 'tier': 'GeneralPurpose'}, _parse_azure_ahb_sku_json(sku))
        self.assertEqual('GP_Gen5_2', _parse_azure_ahb_sku_name(sku))
        self.assertEqual('GeneralPurpose', _parse_azure_ahb_sku_tier(sku))
        self.assertEqual({}, _parse_azure_ahb_sku_json('not-json'))
        self.assertEqual('not-json', _parse_azure_ahb_sku_name('not-json'))
        self.assertIsNone(_parse_azure_ahb_sku_tier(None))

    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_convert_to_ent_cores')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_convert_to_std_cores')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_hybrid_benefit_sql')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_sql_paas_ent_ahb_cores')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_sql_paas_std_ahb_cores')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_vcore')
    @mock.patch.object(microsoft_software_deployment_details.computations, 'compute_additional_info')
    def test_compute_azure_metrics(
        self,
        compute_additional_info,
        compute_vcore,
        compute_sql_paas_std_ahb_cores,
        compute_sql_paas_ent_ahb_cores,
        compute_hybrid_benefit_sql,
        compute_convert_to_std_cores,
        compute_convert_to_ent_cores,
    ):
        compute_additional_info.return_value = 'info'
        compute_vcore.return_value = 6
        compute_sql_paas_std_ahb_cores.return_value = 8
        compute_sql_paas_ent_ahb_cores.return_value = 10
        compute_hybrid_benefit_sql.return_value = True
        compute_convert_to_std_cores.return_value = 12
        compute_convert_to_ent_cores.return_value = 14

        resource = mock.Mock(kind='database')
        resource_properties = mock.Mock(sku='{"name":"sku","tier":"tier"}', license_type='baseprice')
        subscription_properties = mock.Mock(offer_type='ea')

        metrics = _compute_azure_ahb_sql_paas_metrics(
            resource,
            resource_properties,
            subscription_properties,
        )

        self.assertEqual('sku', metrics['sku_name'])
        self.assertEqual('tier', metrics['sku_tier'])
        self.assertEqual('baseprice', metrics['license_type'])
        self.assertEqual('ea', metrics['offer_type'])
        self.assertEqual(6, metrics['vcore'])
        self.assertTrue(metrics['hybrid_benefit'])

    @mock.patch.object(microsoft_software_deployment_details.db, 'get_one_related')
    def test_resource_context_uses_shared_paths(self, get_one_related):
        resource = mock.sentinel.resource
        get_one_related.side_effect = [
            mock.sentinel.resource_properties,
            mock.sentinel.resource_group,
            mock.sentinel.subscription,
            mock.sentinel.subscription_properties,
        ]

        result = _get_azure_ahb_resource_context(resource)

        self.assertEqual(
            (
                mock.sentinel.resource_properties,
                mock.sentinel.resource_group,
                mock.sentinel.subscription,
                mock.sentinel.subscription_properties,
            ),
            result,
        )
        self.assertEqual(
            [
                mock.call(resource, paths.Resource.to_resource_properties),
                mock.call(resource, paths.Resource.to_resource_group),
                mock.call(mock.sentinel.resource_group, paths.ResourceGroup.to_subscription),
                mock.call(mock.sentinel.subscription, paths.Subscription.to_subscription_properties),
            ],
            get_one_related.call_args_list,
        )

    def test_build_azure_row(self):
        resource = mock.Mock(name='sql-resource', type='microsoft.sql/servers', kind='v12')
        resource.name = 'sql-resource'
        resource_properties = mock.Mock(sku='sku-json', properties='properties-json')
        resource_group = mock.Mock(resource_group='rg')
        subscription = mock.Mock(subscription_id='sub-id', subscription_name='subscription')
        metrics = {
            'offer_type': 'ea',
            'sku_name': 'sku',
            'sku_tier': 'tier',
            'vcore': 4,
            'additional_info': None,
            'license_type': 'baseprice',
            'std_ahb_cores': 4,
            'ent_ahb_cores': 0,
            'convert_to_std_cores': 4,
            'convert_to_ent_cores': 1,
            'hybrid_benefit': True,
        }

        row = _build_azure_ahb_row(resource, resource_properties, resource_group, subscription, metrics)

        values = {field.header: field.value for field in row}
        self.assertEqual('sql-resource', values['Name'])
        self.assertEqual('rg', values['Resource Group'])
        self.assertEqual('sub-id', values['Subscription Id'])
        self.assertEqual(4, values['vCore'])

    @mock.patch.object(microsoft_software_deployment_details, '_build_azure_ahb_row')
    @mock.patch.object(microsoft_software_deployment_details, '_compute_azure_ahb_sql_paas_metrics')
    @mock.patch.object(microsoft_software_deployment_details, '_get_azure_ahb_resource_context')
    @mock.patch.object(microsoft_software_deployment_details.db, 'all')
    def test_azure_sheet_includes_only_sql_paas_resources(
        self,
        all_resources,
        get_context,
        compute_metrics,
        build_row,
    ):
        sql_paas = mock.Mock(type='microsoft.sql/servers/databases')
        sql_vm = mock.Mock(type='microsoft.sqlvirtualmachine/sqlvirtualmachines')
        unrelated = mock.Mock(type='microsoft.compute/virtualmachines')
        all_resources.return_value = [sql_paas, sql_vm, unrelated]
        get_context.return_value = (mock.sentinel.properties, mock.sentinel.group, mock.sentinel.subscription, None)
        compute_metrics.return_value = mock.sentinel.metrics
        build_row.return_value = mock.sentinel.row

        sheet = get_azure_ahb_sheet()

        self.assertEqual([mock.sentinel.row], sheet['data'])
        get_context.assert_called_once_with(sql_paas)


class TestGenerateSoftwareReport(ZaeTestCase):
    def test_cover_branding_and_pricing_rows(self):
        def sheet(name):
            return {
                'name': name,
                'header': [ReportField('Name')],
                'data': [{'data': [ReportField('Name', value='Example')]}],
            }

        class StubReport:
            def __init__(self, sheet_name):
                self.sheet_name = sheet_name

            def get_report(self):
                return sheet(self.sheet_name)

            get_windows_client_sheet = get_sql_server_sheet = get_report

        path = Path(tempfile.mkdtemp()) / 'report.xlsx'
        self.addCleanup(shutil.rmtree, path.parent)
        with (
            mock.patch.object(
                microsoft_software_deployment_details,
                'ExcelReport',
                side_effect=lambda _filename, **kwargs: ExcelReport(str(path), **kwargs),
            ),
            mock.patch.object(microsoft_software_deployment_details, 'MicrosoftSddReport', StubReport),
            mock.patch.object(
                microsoft_software_deployment_details,
                'get_azure_ahb_sheet',
                return_value={'header': [ReportField('Name')], 'data': [[ReportField('Name', value='Example')]]},
            ),
        ):
            microsoft_software_deployment_details.generate_software_report()

        workbook = openpyxl.load_workbook(path)
        self.assertEqual(
            [
                'Cover',
                SheetName.WINDOWS,
                SheetName.WINDOWS_CLIENT,
                SheetName.SQL_SERVER,
                'Azure SQL PaaS',
                'Pricing (Hide)',
            ],
            workbook.sheetnames,
        )
        cover = workbook['Cover']
        data_sheet_names = [
            worksheet.title for worksheet in workbook.worksheets[1:] if worksheet.sheet_state == 'visible'
        ]
        self.assertEqual(SheetName.PRICING, workbook.worksheets[-1].title)
        self.assertEqual('hidden', workbook[SheetName.PRICING].sheet_state)
        for row, sheet_name in enumerate(data_sheet_names, start=10):
            self.assertEqual(sheet_name, cover[f'B{row}'].value)
            self.assertEqual(f"'{sheet_name}'!A1", cover[f'B{row}'].hyperlink.location)
            self.assertIsNone(cover[f'F{row}'].value)
            self.assertEqual('\u25c4', workbook[sheet_name]['A1'].value)
            self.assertEqual("'Cover'!A1", workbook[sheet_name]['A1'].hyperlink.location)
        self.assertEqual("'Cover'!A1", workbook[SheetName.PRICING]['A1'].hyperlink.location)
        self.assertIsNone(cover[f'B{10 + len(data_sheet_names)}'].value)
        self.assertEqual('Customer:', cover['B6'].value)
        self.assertIsNone(cover['D6'].value)
        self.assertEqual('Date:', cover['B7'].value)
        self.assertEqual('Tab', cover['B9'].value)
        for worksheet in workbook.worksheets[1:]:
            self.assertEqual(15.0, worksheet.row_dimensions[1].height)
            expected_header = 'Product (SA)' if worksheet.title == SheetName.PRICING else 'Name'
            self.assertEqual(expected_header, worksheet['B2'].value)
        pricing = workbook[SheetName.PRICING]
        for product, row in ROW_MAPPINGS[SheetName.PRICING].items():
            self.assertEqual(product, pricing[f'{COLUMN_MAPPINGS[SheetName.PRICING]["Product (SA)"]}{row}'].value)
        workbook.close()

        with zipfile.ZipFile(path) as archive:
            relationships = ElementTree.fromstring(archive.read('xl/worksheets/_rels/sheet1.xml.rels'))  # noqa: S314
            cover_drawing = next(
                posixpath.normpath(posixpath.join('xl/worksheets', relation.attrib['Target'])).lstrip('/')
                for relation in relationships
                if relation.attrib['Type'].endswith('/drawing')
            )
            drawings = [name for name in archive.namelist() if name.startswith('xl/drawings/drawing')]
            self.assertEqual([cover_drawing], drawings)
            self.assertEqual(
                2,
                len(ElementTree.fromstring(archive.read(cover_drawing)).findall('.//{*}pic')),  # noqa: S314
            )
