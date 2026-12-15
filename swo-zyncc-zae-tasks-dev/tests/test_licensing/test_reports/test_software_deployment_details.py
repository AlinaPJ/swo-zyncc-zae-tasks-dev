# %%
from zae_data_models import licensing, relations

from taskrunner.task_utils.reporting import (
    extract_excluded_columns_from_header,
)
from taskrunner.test.factories import infrastructure_factories, licensing_factories

from identification.reports import software_deployment_details
from identification.utils import Virtualization
from licensing.metrics import Metric
from licensing.quantifiers import Quantifier

from tests.test_identification.test_reports.test_software_deployment_details import (
    SoftwareDeploymentDetailsBaseTestCase,
    get_fields_values,
    get_report_rows,
)


class TestSoftwareDeploymentDetails(SoftwareDeploymentDetailsBaseTestCase):
    def setUp(self):
        super().setUp()

        self.report = 'licensing'

    def test_report_with_no_licensed_products(self):
        """SDD report generated with no quantifications returns no product headers."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(all_vcenters=True)
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)

        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        product_headers, excluded_product_headers = self.get_product_headers(complete_sheet['header'])
        self.assertEqual(set(), product_headers)
        self.assertNotEqual(set(), excluded_product_headers)

    def test_report_with_licensed_products(self):
        """SDD report only includes required licenses linked to a consumption record.

        Olap and Tuxedo are linked to consumption and appear in the report.
        The Enterprise Edition (database) required license has no consumption link
        and neither does its mutually exclusive counterpart, so it should be excluded.
        """
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(all_vcenters=True)
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)

        # Not linked to a consumption record and has no excluded counterpart with consumption — should be excluded
        licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition='enterprise',
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='database',
            publisher='oracle',
            quantifier=Quantifier.PROC.name,
            quantity=100,
        )

        rl_olap = licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition=None,
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='olap',
            publisher='oracle',
            quantifier=Quantifier.PROC.name,
            quantity=200,
        )
        self.db.save_relation(licensing_factories.ConsumptionFactory(), relations.Covers(), rl_olap)

        rl_tuxedo = licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition=None,
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='Tuxedo',
            publisher='oracle',
            quantifier=Quantifier.PROC.name,
            quantity=300,
        )
        self.db.save_relation(licensing_factories.ConsumptionFactory(), relations.Covers(), rl_tuxedo)

        with self.subTest('Expected products quantified at VCENTER level', level=licensing.QuantificationLevel.VCENTER):
            complete_sheet = software_deployment_details.SddReport(
                sheet_type='Complete',
                level=licensing.QuantificationLevel.VCENTER,
                report=self.report,
            ).get_report()

            expected_products = {'Olap Used', 'Tux Used'}

            product_headers, excluded_product_headers = self.get_product_headers(complete_sheet['header'])
            self.assertEqual(expected_products, product_headers)
            self.assertNotIn('Enterprise Edition Used', product_headers)
            self.assertNotEqual(set(), excluded_product_headers)

        with self.subTest('No products quantified at CLUSTER level', level=licensing.QuantificationLevel.CLUSTER):
            complete_sheet = software_deployment_details.SddReport(
                sheet_type='Complete',
                level=licensing.QuantificationLevel.CLUSTER,
                report=self.report,
            ).get_report()

            product_headers, excluded_product_headers = self.get_product_headers(complete_sheet['header'])
            self.assertEqual(set(), product_headers)
            self.assertNotEqual(set(), excluded_product_headers)

    def test_report_includes_license_without_consumption_if_excluded_counterpart_has_consumption(self):
        """A RequiredLicense without a consumption should still be included via its Excludes counterpart.

        The PROC license for 'olap' has a consumption, the NUP license does not.
        Both should appear because they are linked via Excludes.
        The 'database' license has no consumption and no excluded counterpart — it should be excluded.
        """
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(all_vcenters=True)
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)

        # No consumption and no excluded counterpart — should be excluded
        licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition='enterprise',
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='database',
            publisher='oracle',
            quantifier=Quantifier.PROC.name,
            quantity=100,
        )

        # PROC license WITH consumption
        rl_olap_proc = licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition=None,
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='olap',
            publisher='oracle',
            quantifier=Quantifier.PROC.name,
            quantity=200,
        )
        self.db.save_relation(licensing_factories.ConsumptionFactory(), relations.Covers(), rl_olap_proc)

        # NUP license WITHOUT consumption, but linked to PROC counterpart via Excludes
        rl_olap_nup = licensing_factories.RequiredLicenseFactory(
            chosen_metric=Metric.VMWARE_ALL_VCENTERS.name,
            edition=None,
            grouper='all vCenters',
            level=licensing.QuantificationLevel.VCENTER,
            name='olap',
            publisher='oracle',
            quantifier=Quantifier.NUP_ASSUMED_USAGE.name,
            quantity=150,
        )

        # Create bidirectional Excludes relationship between PROC and NUP
        self.db.save_relation(rl_olap_proc, relations.Excludes(), rl_olap_nup)
        self.db.save_relation(rl_olap_nup, relations.Excludes(), rl_olap_proc)

        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        expected_products = {'Olap Used'}

        product_headers, excluded_product_headers = self.get_product_headers(complete_sheet['header'])
        self.assertEqual(expected_products, product_headers)
        self.assertNotIn('Enterprise Edition Used', product_headers)
        self.assertNotEqual(set(), excluded_product_headers)

        # Assert the NUP license is actually included in the data rows (not just that the header group appears).
        # The 'Min # NUP Required' column must contain the NUP quantity (150), which only occurs when the
        # unconsumed NUP license is retained via its Excludes counterpart (PROC) having consumption.
        rows = get_report_rows(complete_sheet['data'])
        nup_values = get_fields_values(rows, 'Min # NUP Required')
        self.assertIsNotNone(nup_values)
        self.assertIn(150, nup_values)

    def get_product_headers(self, report_headers):
        """Gets all ReportGroup headers for Products, i.e. top level columns ending with 'Used' such as 'Enterprise Edition Used'.

        Args:
            report_headers (list): list of ReportFields and ReportGroups with headers in the report

        Returns:
            found_headers (set): all header names for ReportGroups that belong to a product
            excluded_headers (set): all of the excluded header names from extract_excluded_columns_from_header

        """
        header, excluded_column_keys = extract_excluded_columns_from_header(report_headers)

        found_headers = {
            item.header
            for item in header
            if item.header.endswith(' Used') and item.column_key not in excluded_column_keys
        }

        excluded_headers = {keys[0] for keys in excluded_column_keys if keys[0].endswith(' Used')}

        return found_headers, excluded_headers

    def test_hardware_vmware_machine_infrastructure_in_licensing_report(self):
        """Only host should be printed in licensing report and not vmware machine.

        Because vmware machine does not have any relevant data - middleware or database.

        """
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure()
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        database_sheet = software_deployment_details.SddReport(
            sheet_type='Database',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        middleware_sheet = software_deployment_details.SddReport(
            sheet_type='Middleware',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine'],
                'Physical Machine': ['sun.zeta'],
                'Machine Model': ['julian'],
                'Number of Sockets': [123],
                'Number of Processors': [456],
                'CPU Model': ['beverly'],
                'CPU Speed': [789],
                'Cores per CPU': [2],
                'Threads per Core': [3],
                'Operating System': ['vmware esxi'],
                'Total Cores': [2 * 456],
                'Core Factor': [0.5],  # default value
                'Oracle Processors': [0],
                'Oracle Standard Edition Processors': [1],
                'Environment Designation': ['nimbus'],
                'Tags': ['business_unit: bajoran'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_vmware_machine_infrastructure_with_database_in_licensing_report(self):
        """Vmware host is printed in licensing report together with vmware machine (as vmware machine contains database data)."""
        vmware_machine, _ = self.generate_vmware_machine_infrastructure()
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(vmware_machine)
        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        database_sheet = software_deployment_details.SddReport(
            sheet_type='Database',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        middleware_sheet = software_deployment_details.SddReport(
            sheet_type='Middleware',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Database Instance'],
                'Physical Machine': ['sun.zeta', 'sun', 'sun'],
                'Machine Model': ['julian', None, None],
                'Number of Sockets': [123, None, None],
                'Number of Processors': [456, None, None],
                'CPU Model': ['beverly', None, None],
                'CPU Speed': [789, None, None],
                'Cores per CPU': [2, None, None],
                'Threads per Core': [3, None, None],
                'Virtual Machine L1': [None, 'jupiter', 'jupiter'],
                'Virtualization Technology': [None, Virtualization.VMWARE, Virtualization.VMWARE],
                'Operating System': ['vmware esxi', 'galileo', 'galileo'],
                'Total Cores': [2 * 456, None, None],
                'Core Factor': [0.5, None, None],  # default value
                'Product Type': [None, None, 'DB_EE'],
                'Instance Name': [None, None, 'kirk'],
                'Version': [None, None, '1.0.0'],
                'Instance Reliability': [None, None, db_instance._reliability],
                'Diagnostics Pack Used': [None, None, 'Yes'],
                'Advanced Security Used': [None, None, 'Yes'],
                'Application': [None, None, 'lcars'],
                'Metric': [None, None, 'nup'],
                'Environment Designation': ['nimbus', 'pyris', 'altair'],
                'Tags': ['business_unit: bajoran', 'business_unit: expanse', 'business_unit: xindus'],
                'Business Unit': ['bajoran, expanse, xindus', 'expanse, xindus', 'xindus'],
                'Server Manufacturer': ['julian', None, None],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_unclassified_machine_in_licensing_report(self):
        """Unclassified achine should not be printed in SDD licensing report if it does not contain any relevant data - database or middleware."""
        infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='mariposa',
            domain_name=None,
        )

        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        database_sheet = software_deployment_details.SddReport(
            sheet_type='Database',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        middleware_sheet = software_deployment_details.SddReport(
            sheet_type='Middleware',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assertEqual([], complete_sheet['data'])
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_unclassified_machine_with_database_in_licensing_report(self):
        """Unclassified machine is printed in SDD licensing report as it contains database."""
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='mariposa',
            domain_name=None,
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(abstract_machine)

        complete_sheet = software_deployment_details.SddReport(
            sheet_type='Complete',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        database_sheet = software_deployment_details.SddReport(
            sheet_type='Database',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()
        middleware_sheet = software_deployment_details.SddReport(
            sheet_type='Middleware',
            level=licensing.QuantificationLevel.VCENTER,
            report=self.report,
        ).get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Unclassified', 'Database Instance'],
                'Physical Machine': ['mariposa'] * 2,
                'Product Type': [None, 'DB_EE'],
                'Instance Name': [None, 'kirk'],
                'Version': [None, '1.0.0'],
                'Instance Reliability': [None, db_instance._reliability],
                'Diagnostics Pack Used': [None, 'Yes'],
                'Advanced Security Used': [None, 'Yes'],
                'Application': [None, 'lcars'],
                'Metric': [None, 'nup'],
                'Environment Designation': [None, 'altair'],
                'Tags': [None, 'business_unit: xindus'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])
