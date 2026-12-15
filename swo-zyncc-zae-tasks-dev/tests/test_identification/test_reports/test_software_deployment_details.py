# %%
import tempfile

from zae_data_models import provided, relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.consts import settings
from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup, flatten_report_groups
from taskrunner.test.factories import (
    infrastructure_factories,
    licensing_factories,
    products_factories,
    tag_factories,
    tangible_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from identification.reporting_utils.sdd_report_utils import ReportWarning, SddReportUtils
from identification.reports import software_deployment_details
from identification.utils import Virtualization
from inventory.licenses import License
from inventory.products import ProductName
from licensing.metrics import Metric, MetricCategory
from shared import consolidated_paths as paths

from tests.test_identification.utils import (
    DatabaseSoftwareInfrastructureMixin,
    HardwareInfrastructureMixin,
    LicensableUnitMixin,
    MiddlewareSoftwareInfrastructureMixin,
)


class NotNone:
    """Use to match any not None value."""

    def __repr__(self):
        return 'NotNone()'

    def __eq__(self, other):
        return other is not None


class TestHelperFunctions(ArangoZaeTestCase):
    def test_get_business_unit(self):
        with self.subTest('Empty list of models provided'):
            models = []
            self.assertIsNone(SddReportUtils.get_business_unit(models))

        model = infrastructure_factories.ConsolidatedAbstractMachineFactory()

        with self.subTest('Model without related business unit'):
            self.assertIsNone(SddReportUtils.get_business_unit(model))
            self.assertIsNone(SddReportUtils.get_business_unit([model]))

        tag = tag_factories.ConsolidatedTagFactory(key='business_unit', value='section 31', provided=True)
        self.db.save_relation(tag, relations.AppliesTo(), model)

        with self.subTest('Model with related business unit'):
            self.assertEqual('section 31', SddReportUtils.get_business_unit(model))
            self.assertEqual('section 31', SddReportUtils.get_business_unit([model]))

        tag = tag_factories.ConsolidatedTagFactory(key='business_unit', value='engineering', provided=False)
        self.db.save_relation(tag, relations.AppliesTo(), model)

        with self.subTest('Model with one provided business unit'):
            self.assertEqual('section 31', SddReportUtils.get_business_unit(model))
            self.assertEqual('section 31', SddReportUtils.get_business_unit([model]))

        other_model = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(tag, relations.AppliesTo(), other_model)

        with self.subTest('Two models with different business units'):
            self.assertEqual('engineering, section 31', SddReportUtils.get_business_unit([model, other_model]))

        tag = tag_factories.ConsolidatedTagFactory(key='business_unit', value='medical', provided=True)
        self.db.save_relation(tag, relations.AppliesTo(), model)

        with self.subTest('Model with multiple provided business units'):
            self.assertEqual('medical, section 31', SddReportUtils.get_business_unit(model))
            self.assertEqual('medical, section 31', SddReportUtils.get_business_unit([model]))

    def test_get_subtotal_lines_for_combined_business_units(self):
        tag_factories.ConsolidatedTagFactory(key='business_unit', value='a', provided=True)
        report = software_deployment_details.SddReport(sheet_type='Complete')

        lines = report.get_subtotal_lines({'a', 'a, b'})

        business_units = [
            field.value for line in lines for field in line['data'] if getattr(field, 'header', None) == 'Business Unit'
        ]
        self.assertCountEqual(business_units, ['', 'a', 'a, b'])

    def test_render_tags_as_strings(self):
        with self.subTest('Empty list of Tags provided'):
            tags = []
            self.assertIsNone(software_deployment_details.render_tags_as_string(tags))

        with self.subTest('Single Tag provided'):
            tags = [tag_factories.ConsolidatedTagFactory(key='name', value='picard')]
            self.assertEqual('name: picard', software_deployment_details.render_tags_as_string(tags))

        with self.subTest('Multiple Tags with different keys provided'):
            tags = [
                tag_factories.ConsolidatedTagFactory(key='name', value='picard'),
                tag_factories.ConsolidatedTagFactory(key='title', value='captain'),
                tag_factories.ConsolidatedTagFactory(key='faction', value='starfleet'),
            ]
            self.assertEqual(
                'faction: starfleet, name: picard, title: captain',
                software_deployment_details.render_tags_as_string(tags),
            )

        with self.subTest('Tag sorting is done by key, then value'):
            tags = [
                tag_factories.ConsolidatedTagFactory(key='name', value='picard'),
                tag_factories.ConsolidatedTagFactory(key='name', value='jean-luc'),
                tag_factories.ConsolidatedTagFactory(key='title', value='captain'),
                tag_factories.ConsolidatedTagFactory(key='title', value='admiral'),
                tag_factories.ConsolidatedTagFactory(key='faction', value='starfleet'),
            ]
            self.assertEqual(
                'faction: starfleet, name: jean-luc, name: picard, title: admiral, title: captain',
                software_deployment_details.render_tags_as_string(tags),
            )

    def test_tags_have_conflicts(self):
        with self.subTest('No Tags should mean no conflicts'):
            tags = []
            self.assertFalse(software_deployment_details.tags_have_conflicts(tags))

        with self.subTest('Single Tag should mean no conflicts'):
            tags = [tag_factories.ConsolidatedTagFactory(key='name', value='picard')]
            self.assertFalse(software_deployment_details.tags_have_conflicts(tags))

        with self.subTest('Multiple Tags with same key and same values should mean no conflicts'):
            tags = tag_factories.ConsolidatedTagFactory.create_batch(size=3, key='name', value='picard')
            self.assertFalse(software_deployment_details.tags_have_conflicts(tags))

        with self.subTest('Multiple Tags with same key and different values should mean conflicts'):
            tags = [
                tag_factories.ConsolidatedTagFactory(key='name', value='picard'),
                tag_factories.ConsolidatedTagFactory(key='name', value='riker'),
                tag_factories.ConsolidatedTagFactory(key='name', value='crusher'),
            ]
            self.assertTrue(software_deployment_details.tags_have_conflicts(tags))

    def test_is_default_used(self):
        with self.subTest('Licensable Unit without any default_used should result in False'):
            licensable_unit = licensing_factories.LicensableUnitFactory()

            self.assertFalse(
                software_deployment_details.is_default_used(licensable_unit, Metric.PHYSICAL_MACHINE_HOST.name),
            )

        with self.subTest('Licensable Unit with default used but for different metric should result in False'):
            licensable_unit = licensing_factories.LicensableUnitFactory(
                INDIVIDUAL_default_used=True,
            )

            self.assertFalse(
                software_deployment_details.is_default_used(licensable_unit, Metric.PHYSICAL_MACHINE_HOST.name),
            )

        with self.subTest('Licensable Unit with default used should result in True'):
            licensable_unit = licensing_factories.LicensableUnitFactory(
                PHYSICAL_MACHINE_HOST_default_used=True,
            )

            self.assertTrue(
                software_deployment_details.is_default_used(licensable_unit, Metric.PHYSICAL_MACHINE_HOST.name),
            )

    def test_get_metric_columns(self):
        with self.subTest('Metric columns with no metric_quantities returns expected lines'):
            metrics_by_product = {
                'product_one': {
                    'metric_quantities': [],
                    'chosen_metric': 'Processor',
                },
                'product_two': {
                    'metric_quantities': [],
                    'chosen_metric': 'Processor',
                },
            }

            lines = software_deployment_details.get_unique_metric_columns(metrics_by_product)
            for line in lines:
                self.assertEqual(1, len(line.fields))  # Expecting only the Metric field

        with self.subTest('Metric columns with no duplicate metric_quantities for NUP returns expected lines'):
            metrics_by_product = {
                'product_one': {
                    'metric_quantities': [{'category': MetricCategory.NUP, 'quantity': 1}],
                    'chosen_metric': 'Named User Plus',
                },
                'product_two': {
                    'metric_quantities': [
                        {
                            'category': MetricCategory.NUP,
                            'quantity': 2,
                        },
                    ],
                    'chosen_metric': 'Named User Plus',
                },
            }

            lines = software_deployment_details.get_unique_metric_columns(metrics_by_product)
            for line in lines:
                self.assertEqual(2, len(line.fields))  # Expecting the Min # NUP field alongside the Metric field

        with self.subTest('Metric columns with no duplicate metric_quantities for NUP and PROC returns expected lines'):
            metrics_by_product = {
                'product_one': {
                    'metric_quantities': [
                        {'category': MetricCategory.NUP, 'quantity': 1},
                        {'category': MetricCategory.PROC, 'quantity': 1},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
                'product_two': {
                    'metric_quantities': [
                        {
                            'category': MetricCategory.NUP,
                            'quantity': 2,
                        },
                        {'category': MetricCategory.PROC, 'quantity': 2},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
            }

            lines = software_deployment_details.get_unique_metric_columns(metrics_by_product)
            for line in lines:
                self.assertEqual(3, len(line.fields))  # Expecting the Min # NUP/PROC fields alongside the Metric field

        with self.subTest('Metric columns with duplicate metric_quantities for NUP returns expected lines'):
            metrics_by_product = {
                'product_one': {
                    'metric_quantities': [
                        {'category': MetricCategory.NUP, 'quantity': 1},
                        {'category': MetricCategory.NUP, 'quantity': 1},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
                'product_two': {
                    'metric_quantities': [
                        {
                            'category': MetricCategory.NUP,
                            'quantity': 2,
                        },
                        {'category': MetricCategory.NUP, 'quantity': 2},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
            }

            lines = software_deployment_details.get_unique_metric_columns(metrics_by_product)
            for line in lines:
                self.assertEqual(2, len(line.fields))  # Expecting the Min # NUP field alongside the Metric field

        with self.subTest(
            'Metric columns with two metric_quantities containing differing quantities for NUP returns error message',
        ):
            metrics_by_product = {
                'product_one': {
                    'metric_quantities': [
                        {'category': MetricCategory.NUP, 'quantity': 1},
                        {'category': MetricCategory.NUP, 'quantity': 50},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
                'product_two': {
                    'metric_quantities': [
                        {
                            'category': MetricCategory.NUP,
                            'quantity': 2,
                        },
                        {'category': MetricCategory.NUP, 'quantity': 100},
                    ],
                    'chosen_metric': 'Named User Plus',
                },
            }

            with self.assertRaisesRegex(
                ValueError,
                "Product 'product_one' has conflicting metric quantities for Named User Plus",
            ):
                software_deployment_details.get_unique_metric_columns(metrics_by_product)


class SoftwareDeploymentDetailsBaseTestCase(
    DatabaseSoftwareInfrastructureMixin,
    HardwareInfrastructureMixin,
    LicensableUnitMixin,
    MiddlewareSoftwareInfrastructureMixin,
    ZaeTestCase,
):
    def setUp(self):
        super().setUp()

        self.sheet_types = ('Complete', 'Database', 'Middleware')

        output_path = tempfile.TemporaryDirectory()
        self.addCleanup(output_path.cleanup)

        settings.override(self, output_path=output_path.name)

    def assert_valid_report(self, report):
        """Assert if the generated report is valid."""
        with ExcelReport('test_report.xlsx', use_defaults=False) as test_report:
            test_report.add_styled_nested_data_sheet(**report, name='test_sheet')

    def assert_equal_fields(self, report, **kwargs):
        """Assert if the fields generated in the report are as expected.

        Args:
            report (dict): dictionary with 'data' and 'header' keys with ReportField and ReportGroup objects generated via
                get_software_deployment_details_report() function.
            kwargs (dict): dictionary of field names and expected values.

        Raises:
            ValueError: raised when a key (column header name) used in kwargs is not found in the report.
            AssertionError: raised when the value of the field is not equal to expected value.

        """
        columns_headers = set(get_report_headers(report['header']))

        for key in kwargs:
            if key not in columns_headers:
                raise ValueError(f'{key} is not a valid column header')

        report_rows = get_report_rows(report['data'])
        self.maxDiff = None

        expected_rows = [
            {key: value for key, value in zip(kwargs.keys(), row, strict=True)}
            for row in zip(*kwargs.values(), strict=True)
        ]
        actual_rows = get_rows_as_dicts(report_rows, list(kwargs.keys()))

        row_mapping = {}

        try:
            # Check if everything is equal
            self.assertEqual(expected_rows, actual_rows)
        except AssertionError:
            try:
                # Check if the expected rows are there, but perhaps in a different order
                self.assertCountEqual(expected_rows, actual_rows)
            except AssertionError:
                for column_header in columns_headers:
                    expected_cells = kwargs.get(column_header)
                    report_cells = get_fields_values(report_rows, column_header)

                    with self.subTest(column_header=column_header):
                        try:
                            self.assertEqual(expected_cells, report_cells)
                        except AssertionError as error:
                            # Catch and raise again without causes to keep the error focused and clear
                            raise error from None
            else:
                # Do not report lines already in correct location
                correct_location = [
                    line_number
                    for line_number, (expected_row, actual_row) in enumerate(
                        zip(expected_rows, actual_rows, strict=True),
                    )
                    if expected_row == actual_row
                ]
                for expected_row_number, expected_row in enumerate(expected_rows):
                    if expected_row_number in correct_location:
                        continue
                    actual_row_number = next(
                        actual_row_number
                        for actual_row_number, actual_row in enumerate(actual_rows)
                        if (
                            actual_row_number not in [*correct_location, *row_mapping.values()]
                            and expected_row == actual_row
                        )
                    )
                    row_mapping[expected_row_number] = actual_row_number

        if row_mapping:
            self.fail(f'All expected rows exist, but in a different order, expected - actual mapping: {row_mapping}')


class TestSoftwareDeploymentDetails(SoftwareDeploymentDetailsBaseTestCase):
    def test_empty_report(self):
        """No infrastructure, therefore the report is empty."""
        for sheet_type in self.sheet_types:
            with self.subTest(sheet_type=sheet_type):
                sheet = software_deployment_details.SddReport(sheet_type=sheet_type).get_report()
                self.assertEqual([], sheet['data'])

    # Cloud machines tests
    def test_hardware_cloud_machine_infrastructure(self):
        """Hardwarware only - cloud machine infrastructure."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.add_licensable_unit(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1'],
                'Source': ['star_trek.xml'],
                'Machine Model': ['oracle'],
                'Threads per Core': [2],
                'Virtual Machine L1': ['mercury'],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD],
                'Operating System': ['reliant'],
                'Cloud vCPUs': [16],
                'Total Cores': [8],
                'Oracle Processors': [18],
                'Oracle Standard Edition Processors': [19],
                'Environment Designation': ['turkana'],
                'Tags': ['business_unit: badlands'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_hardware_cloud_machine_vcpu_infrastructure(self):
        """Hardwarware only - cloud machine vcpu infrastructure."""
        cloud_machine = self.generate_cloud_machine_infrastructure(ocpu=False)
        self.add_licensable_unit(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1'],
                'Source': ['star_trek.xml'],
                'Machine Model': ['amazon'],
                'Threads per Core': [2],
                'Virtual Machine L1': ['mercury'],
                'Virtualization Technology': [Virtualization.AMAZON_EC2_CLOUD],
                'Operating System': ['reliant'],
                'Cloud vCPUs': [16],
                'Total Cores': [8],
                'Oracle Processors': [21],
                'Oracle Standard Edition Processors': [22],
                'Environment Designation': ['turkana'],
                'Tags': ['business_unit: badlands'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_cloud_machine_with_non_multitenant_database(self):
        """Cloud machine with two non-multitenant databases - one enterprise and one standard."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            cloud_machine,
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Database Instance', 'Database Instance'],
                'Warnings': [None, ee_warning, None],
                'Source': ['star_trek.xml', None, None],
                'Machine Model': ['oracle'] * 3,
                'Threads per Core': [2, None, None],
                'Virtual Machine L1': ['mercury'] * 3,
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, None, None],
                'Operating System': ['reliant'] * 3,
                'Cloud vCPUs': [16, None, None],
                'Total Cores': [8, None, None],
                'Product Type': [None, 'DB_SE', 'DB_EE'],
                'Instance Name': [None, 'kirk', 'kirk'],
                'Version': [None, '1.0.0', '1.0.0'],
                'Instance Reliability': [None, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [None, 'Yes', 'Yes'],
                'Advanced Security Used': [None, 'Yes', 'Yes'],
                'Application': [None, 'lcars', 'lcars'],
                'Metric': [None, 'nup', 'nup'],
                'Environment Designation': ['turkana', 'altair', 'altair'],
                'Tags': ['business_unit: badlands', 'business_unit: xindus', 'business_unit: xindus'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_cloud_machine_with_multitenant_database(self):
        """Cloud machine with multitenant database."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Database Instance', 'Database Instance'],
                'Source': ['star_trek.xml', None, None],
                'Machine Model': ['oracle'] * 3,
                'Threads per Core': [2, None, None],
                'Virtual Machine L1': ['mercury'] * 3,
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, None, None],
                'Operating System': ['reliant'] * 3,
                'Cloud vCPUs': [16, None, None],
                'Total Cores': [8, None, None],
                'Product Type': [None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2],
                'Olap Used': [None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, 'Yes', 'Yes'],
                'Application': [None, 'lcars', 'lcars'],
                'Metric': [None, 'nup', 'nup'],
                'Environment Designation': ['turkana', 'tellar', 'tellar'],
                'Tags': ['business_unit: badlands', 'business_unit: xahea', 'business_unit: xahea'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_cloud_machine_with_database_managed_by_oem(self):
        """Cloud machine with database managed by oem - one enterprise and one standard."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.generate_standalone_database_managed_by_oem(repository_machine=cloud_machine)
        self.generate_standalone_database_managed_by_oem(repository_machine=cloud_machine, edition='standard')
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance'] * 4,
                ],
                'Warnings': [None, None, ee_warning, *[None] * 5, ee_warning, None, ee_warning],
                'Source': ['star_trek.xml', *[None] * 10],
                'Physical Machine': [*[None] * 3, *['saturn', 'saturn', 'titan', 'titan'] * 2],
                'Machine Model': [*['oracle'] * 3, *[None] * 8],
                'Threads per Core': [2, *[None] * 10],
                'Virtual Machine L1': [*['mercury'] * 3, *[None] * 8],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, *[None] * 10],
                'Operating System': [
                    *['reliant'] * 3,
                    *['yorktown saturn', 'yorktown saturn', 'yorktown titan', 'yorktown titan'] * 2,
                ],
                'Cloud vCPUs': [16, *[None] * 10],
                'Total Cores': [8, *[None] * 10],
                'Product Type': [None, 'DB_EE', 'DB_SE', None, 'DB_EE', None, 'DB_EE', None, 'DB_SE', None, 'DB_SE'],
                'Instance Name': [None, 'kirk', 'kirk', *[None, 'saturn_saviour', None, 'titan_saviour'] * 2],
                'Version': [None, '1.0.0', '1.0.0', *[None, '1.0.0'] * 4],
                'Instance Reliability': [None, NotNone(), NotNone(), *[None, NotNone()] * 4],
                'Diagnostics Pack Used': [None, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Tuning Pack Used': [*[None] * 4, 'Yes', *[None] * 3, 'Yes', None, None],
                'Change Management Pack Used': [*[None] * 6, 'Yes', *[None] * 3, 'Yes'],
                'Advanced Security Used': [None, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Application': [None, 'lcars', 'lcars', *[None, 'lcars'] * 4],
                'Metric': [None, 'nup', 'nup', *[None, 'nup'] * 4],
                'Environment Designation': ['turkana', 'altair', 'altair', *['aia', 'altair'] * 4],
                'Tags': [
                    'business_unit: badlands',
                    'business_unit: xindus',
                    'business_unit: xindus',
                    *['business_unit: neutral', 'business_unit: xindus'] * 4,
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_cloud_machine_with_multitenant_database_managed_by_oem(self):
        """Cloud machine with multitenant database managed by oem."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.generate_standalone_database_managed_by_oem(cloud_machine, multitenant=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance', 'Database Instance'] * 2,
                ],
                'Source': ['star_trek.xml', *[None] * 8],
                'Physical Machine': [*[None] * 3, *['saturn'] * 3, *['titan'] * 3],
                'Machine Model': [*['oracle'] * 3, *[None] * 6],
                'Threads per Core': [2, *[None] * 8],
                'Virtual Machine L1': [*['mercury'] * 3, *[None] * 6],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, *[None] * 8],
                'Operating System': [*['reliant'] * 3, *['yorktown saturn'] * 3, *['yorktown titan'] * 3],
                'Cloud vCPUs': [16, *[None] * 8],
                'Total Cores': [8, *[None] * 8],
                'Product Type': [None, 'DB_EE', 'DB_EE'] * 3,
                'Instance Name': [
                    None,
                    'spock~cdb_root',
                    'spock~vulcan_human',
                    None,
                    'saturn_saviour~cdb_root',
                    'saturn_saviour~vulcan_human',
                    None,
                    'titan_saviour~cdb_root',
                    'titan_saviour~vulcan_human',
                ],
                'Version': [None, '9.9.9', '9.9.9'] * 3,
                'Instance Reliability': [None, NotNone(), NotNone()] * 3,
                'Tuning Pack Used': [*[None] * 4, 'Yes', 'Yes', *[None] * 3],
                'Change Management Pack Used': [*[None] * 7, 'Yes', 'Yes'],
                'Olap Used': [*[None, 'Yes*', 'Yes*'] * 3],
                'Partitioning Used': [*[None, 'Yes', 'Yes'] * 3],
                'Application': [*[None, 'lcars', 'lcars'] * 3],
                'Metric': [*[None, 'nup', 'nup'] * 3],
                'Environment Designation': ['turkana', 'tellar', 'tellar', *['aia', 'tellar', 'tellar'] * 2],
                'Tags': [
                    'business_unit: badlands',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    *['business_unit: neutral', 'business_unit: xahea', 'business_unit: xahea'] * 2,
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_cloud_machine_with_web_logic_server(self):
        """Cloud machine with web logic server (without application)."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.generate_weblogic_server(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Component'],
                'Source': ['star_trek.xml', None],
                'Machine Model': ['oracle', 'oracle'],
                'Threads per Core': [2, None],
                'Virtual Machine L1': ['mercury', 'mercury'],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, None],
                'Operating System': ['reliant', 'reliant'],
                'Cloud vCPUs': [16, None],
                'Total Cores': [8, None],
                'Product Type': [None, 'WBL_ST'],
                'Component': [None, 'weblogic server'],
                'Version': [None, '1.2.3'],
                'Application': [None, 'weblogic'],
                'Metric': [None, 'stasis'],
                'Environment Designation': ['turkana', 'zimja'],
                'Tags': ['business_unit: badlands', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual(complete_sheet['data'], middleware_sheet['data'])

    def test_cloud_machine_with_web_logic_server_with_app(self):
        """Cloud machine with web logic server (with application)."""
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.generate_app_on_weblogic_server(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Component', 'Component'],
                'Source': ['star_trek.xml', None, None],
                'Machine Model': ['oracle'] * 3,
                'Threads per Core': [2, None, None],
                'Virtual Machine L1': ['mercury'] * 3,
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, None, None],
                'Operating System': ['reliant', 'reliant', 'reliant'],
                'Cloud vCPUs': [16, None, None],
                'Total Cores': [8, None, None],
                'Product Type': [None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, 'weblogic server clustering', 'weblogic server'],
                'Version': [None, None, '1.2.3'],
                'Application': [None, 'weblogic', 'weblogic'],
                'Metric': [None, 'stasis', 'stasis'],
                'Environment Designation': ['turkana', 'zimja', 'zimja'],
                'Tags': ['business_unit: badlands', None, None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual(complete_sheet['data'], middleware_sheet['data'])

    def test_cloud_machine_with_database_and_web_logic_server(self):
        """Cloud machine with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        cloud_machine = self.generate_cloud_machine_infrastructure()
        self.generate_app_on_weblogic_server(cloud_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(cloud_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', *['Database Instance'] * 2, *['Component'] * 2],
                'Source': ['star_trek.xml', *[None] * 4],
                'Virtual Machine L1': ['mercury'] * 5,
                'Machine Model': ['oracle'] * 5,
                'Operating System': ['reliant'] * 5,
                'Product Type': [None, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [None, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [None, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [None, 'Yes', 'Yes', None, None],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, *[None] * 4],
                'Threads per Core': [2, *[None] * 4],
                'Cloud vCPUs': [16, *[None] * 4],
                'Total Cores': [8, *[None] * 4],
                'Application': [None, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [None, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': ['turkana', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': ['business_unit: badlands', 'business_unit: xahea', 'business_unit: xahea', None, None],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Virtual Machine L1', *['Database Instance'] * 2],
                'Source': ['star_trek.xml', *[None] * 2],
                'Virtual Machine L1': ['mercury'] * 3,
                'Machine Model': ['oracle'] * 3,
                'Operating System': ['reliant'] * 3,
                'Product Type': [None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2],
                'Olap Used': [None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, 'Yes', 'Yes'],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, *[None] * 2],
                'Threads per Core': [2, *[None] * 2],
                'Cloud vCPUs': [16, *[None] * 2],
                'Total Cores': [8, *[None] * 2],
                'Application': [None, 'lcars', 'lcars'],
                'Metric': [None, 'nup', 'nup'],
                'Environment Designation': ['turkana', 'tellar', 'tellar'],
                'Tags': ['business_unit: badlands', 'business_unit: xahea', 'business_unit: xahea'],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Virtual Machine L1', *['Component'] * 2],
                'Source': ['star_trek.xml', *[None] * 2],
                'Virtual Machine L1': ['mercury'] * 3,
                'Machine Model': ['oracle'] * 3,
                'Operating System': ['reliant'] * 3,
                'Product Type': [None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, 'weblogic server clustering', 'weblogic server'],
                'Version': [None, None, '1.2.3'],
                'Virtualization Technology': [Virtualization.ORACLE_CLOUD, *[None] * 2],
                'Threads per Core': [2, *[None] * 2],
                'Cloud vCPUs': [16, *[None] * 2],
                'Total Cores': [8, *[None] * 2],
                'Application': [None, 'weblogic', 'weblogic'],
                'Metric': [None, 'stasis', 'stasis'],
                'Environment Designation': ['turkana', 'zimja', 'zimja'],
                'Tags': ['business_unit: badlands', None, None],
            },
        )

    # Ibm lpar machines tests
    def test_hardware_ibm_lpar_machine_infrastructure(self):
        """Hardware only - ibm lpar machine infrastructure."""
        (ibm_lpar_machine,) = self.generate_ibm_lpar_machine_infrastructure()
        self.add_licensable_unit(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Business Unit': ['delphic', 'delphic'],
                'Physical Machine': ['11-22-33-444', '11-22-33-444'],
                'Machine Model': ['bashir', 'bashir'],
                'Number of Sockets': [246, 246],
                'Number of Processors': [357, 357],
                'CPU Model': ['sun ultrasparc t1-', 'sun ultrasparc t1-'],
                'CPU Speed': [101, 101],
                'Cores per CPU': [5, 5],
                'Threads per Core': [6, 6],
                'Virtual Machine L1': [None, 'wolf.zero'],
                'Virtualization Technology': [None, Virtualization.LPAR],
                'Operating System': [None, 'invincible'],
                'Online Virtual CPUs': [None, 3],
                'Entitled Capacity': [None, 2],
                'LPAR Type': [None, 'dedicated'],
                'LPAR Mode': [None, 'capped'],
                'Total Cores': [5 * 357, 2],
                'Core Factor': [0.25, 0.25],
                'Oracle Processors': [0, 75],
                'Oracle Standard Edition Processors': [1, 76],
                'Environment Designation': [None, 'cardassia'],
                'Tags': [None, 'business_unit: delphic'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_non_multitenant_database(self):
        """Ibm lpar with two non-multitenant databases - one enterprise and one standard."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            ibm_lpar_machine,
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Database Instance', 'Database Instance'],
                'Warnings': [None, None, ee_warning, None],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'Virtual Machine L1': [None, *['wolf.zero'] * 3],
                'Virtualization Technology': [None, Virtualization.LPAR, None, None],
                'Operating System': [None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3],
                'Entitled Capacity': [None, *[2] * 3],
                'LPAR Type': [None, *['dedicated'] * 3],
                'LPAR Mode': [None, *['capped'] * 3],
                'Total Cores': [5 * 357, 2, None, None],
                'Core Factor': [0.25, 0.25, None, None],
                'Product Type': [None, None, 'DB_SE', 'DB_EE'],
                'Instance Name': [None, None, 'kirk', 'kirk'],
                'Version': [None, None, '1.0.0', '1.0.0'],
                'Instance Reliability': [None, None, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [None, None, 'Yes', 'Yes'],
                'Advanced Security Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': [None, 'cardassia', 'altair', 'altair'],
                'Tags': [None, 'business_unit: delphic', 'business_unit: xindus', 'business_unit: xindus'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_multitenant_database(self):
        """Ibm lpar with multitenant database."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Database Instance', 'Database Instance'],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'Virtual Machine L1': [None, *['wolf.zero'] * 3],
                'Virtualization Technology': [None, Virtualization.LPAR, None, None],
                'Operating System': [None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3],
                'Entitled Capacity': [None, *[2] * 3],
                'LPAR Type': [None, *['dedicated'] * 3],
                'LPAR Mode': [None, *['capped'] * 3],
                'Total Cores': [5 * 357, 2, None, None],
                'Core Factor': [0.25, 0.25, None, None],
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': [None, 'cardassia', 'tellar', 'tellar'],
                'Tags': [None, 'business_unit: delphic', 'business_unit: xahea', 'business_unit: xahea'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_database_managed_by_oem(self):
        """Ibm lpar with database managed by oem - one enterprise and one standard."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machine)
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machine, edition='standard')
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance'] * 4,
                ],
                'Warnings': [*[None] * 3, ee_warning, *[None] * 5, ee_warning, None, ee_warning],
                'Physical Machine': [*['11-22-33-444'] * 4, *['saturn', 'saturn', 'titan', 'titan'] * 2],
                'Machine Model': [*['bashir'] * 4, *[None] * 8],
                'Number of Sockets': [*[246] * 4, *[None] * 8],
                'Number of Processors': [*[357] * 4, *[None] * 8],
                'CPU Model': [*['sun ultrasparc t1-'] * 4, *[None] * 8],
                'CPU Speed': [*[101] * 4, *[None] * 8],
                'Cores per CPU': [*[5] * 4, *[None] * 8],
                'Threads per Core': [*[6] * 4, *[None] * 8],
                'Virtual Machine L1': [None, *['wolf.zero'] * 3, *[None] * 8],
                'Virtualization Technology': [None, Virtualization.LPAR, *[None] * 10],
                'Operating System': [
                    None,
                    *['invincible'] * 3,
                    *[*['yorktown saturn'] * 2, *['yorktown titan'] * 2] * 2,
                ],
                'Online Virtual CPUs': [None, *[3] * 3, *[None] * 8],
                'Entitled Capacity': [None, *[2] * 3, *[None] * 8],
                'LPAR Type': [None, *['dedicated'] * 3, *[None] * 8],
                'LPAR Mode': [None, *['capped'] * 3, *[None] * 8],
                'Total Cores': [5 * 357, 2, *[None] * 10],
                'Core Factor': [0.25, 0.25, *[None] * 10],
                'Product Type': [None, None, 'DB_EE', 'DB_SE', *[None, 'DB_EE'] * 2, *[None, 'DB_SE'] * 2],
                'Instance Name': [None, None, 'kirk', 'kirk', *[None, 'saturn_saviour', None, 'titan_saviour'] * 2],
                'Version': [None, None, '1.0.0', '1.0.0', *[None, '1.0.0'] * 4],
                'Instance Reliability': [None, None, NotNone(), NotNone(), *[None, NotNone()] * 4],
                'Diagnostics Pack Used': [None, None, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Tuning Pack Used': [*[None] * 5, 'Yes', *[None] * 3, 'Yes', None, None],
                'Change Management Pack Used': [*[None] * 7, 'Yes', *[None] * 3, 'Yes'],
                'Advanced Security Used': [None, None, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Application': [None, None, 'lcars', 'lcars', *[None, 'lcars'] * 4],
                'Metric': [None, None, 'nup', 'nup', *[None, 'nup'] * 4],
                'Environment Designation': [None, 'cardassia', 'altair', 'altair', *['aia', 'altair'] * 4],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    'business_unit: xindus',
                    'business_unit: xindus',
                    *['business_unit: neutral', 'business_unit: xindus'] * 4,
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_database_managed_by_oem_without_database_object(self):
        """Ibm lpar connected to target oem database infrastructure without database object connected to target db instance."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure()
        self.generate_standalone_database_managed_by_oem(target_machines=ibm_lpar_machines, no_database=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Unclassified',
                    'Database Instance',
                ],
                'Physical Machine': [*['11-22-33-444'] * 3, 'ring', 'ring'],
                'Machine Model': [*['bashir'] * 3, None, None],
                'Number of Sockets': [*[246] * 3, None, None],
                'Number of Processors': [*[357] * 3, None, None],
                'CPU Model': [*['sun ultrasparc t1-'] * 3, None, None],
                'CPU Speed': [*[101] * 3, None, None],
                'Cores per CPU': [*[5] * 3, None, None],
                'Threads per Core': [*[6] * 3, None, None],
                'Virtual Machine L1': [None, *['wolf.zero'] * 2, None, None],
                'Virtualization Technology': [None, Virtualization.LPAR, *[None] * 3],
                'Operating System': [None, *['invincible'] * 2, *['yorktown ring'] * 2],
                'Online Virtual CPUs': [None, 3, 3, None, None],
                'Entitled Capacity': [None, 2, 2, None, None],
                'LPAR Type': [None, 'dedicated', 'dedicated', None, None],
                'LPAR Mode': [None, 'capped', 'capped', None, None],
                'Total Cores': [5 * 357, 2, *[None] * 3],
                'Core Factor': [0.25, 0.25, *[None] * 3],
                'Product Type': [None, None, 'DB_EE', None, 'DB_EE'],
                'Instance Name': [None, None, 'wolf_destroyer', None, 'kirk'],
                'Version': [None, None, '8.8.8', None, '1.0.0'],
                'Instance Reliability': [None, None, NotNone(), None, NotNone()],
                'Diagnostics Pack Used': [*[None] * 4, 'Yes'],
                'Tuning Pack Used': [None, None, 'Yes', None, None],
                'Advanced Security Used': [*[None] * 4, 'Yes'],
                'Application': [None, None, 'lcars', None, 'lcars'],
                'Metric': [None, None, 'proc', None, 'nup'],
                'Environment Designation': [None, 'cardassia', 'risa', None, 'altair'],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    'business_unit: gaia',
                    None,
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_multitenant_database_managed_by_oem(self):
        """Ibm lpar machine with multitenant database managed by oem."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machine, multitenant=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance', 'Database Instance'] * 2,
                ],
                'Physical Machine': [*['11-22-33-444'] * 4, *['saturn'] * 3, *['titan'] * 3],
                'Machine Model': [*['bashir'] * 4, *[None] * 6],
                'Number of Sockets': [*[246] * 4, *[None] * 6],
                'Number of Processors': [*[357] * 4, *[None] * 6],
                'CPU Model': [*['sun ultrasparc t1-'] * 4, *[None] * 6],
                'CPU Speed': [*[101] * 4, *[None] * 6],
                'Cores per CPU': [*[5] * 4, *[None] * 6],
                'Threads per Core': [*[6] * 4, *[None] * 6],
                'Virtual Machine L1': [None, *['wolf.zero'] * 3, *[None] * 6],
                'Virtualization Technology': [None, Virtualization.LPAR, *[None] * 8],
                'Operating System': [None, *['invincible'] * 3, *['yorktown saturn'] * 3, *['yorktown titan'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3, *[None] * 6],
                'Entitled Capacity': [None, *[2] * 3, *[None] * 6],
                'LPAR Type': [None, *['dedicated'] * 3, *[None] * 6],
                'LPAR Mode': [None, *['capped'] * 3, *[None] * 6],
                'Total Cores': [5 * 357, 2, *[None] * 8],
                'Core Factor': [0.25, 0.25, *[None] * 8],
                'Product Type': [None, *[None, 'DB_EE', 'DB_EE'] * 3],
                'Instance Name': [
                    None,
                    None,
                    'spock~cdb_root',
                    'spock~vulcan_human',
                    None,
                    'saturn_saviour~cdb_root',
                    'saturn_saviour~vulcan_human',
                    None,
                    'titan_saviour~cdb_root',
                    'titan_saviour~vulcan_human',
                ],
                'Version': [None, *[None, '9.9.9', '9.9.9'] * 3],
                'Instance Reliability': [None, *[None, NotNone(), NotNone()] * 3],
                'Tuning Pack Used': [*[None] * 5, 'Yes', 'Yes', *[None] * 3],
                'Change Management Pack Used': [*[None] * 8, 'Yes', 'Yes'],
                'Olap Used': [None, *[None, 'Yes*', 'Yes*'] * 3],
                'Partitioning Used': [None, *[None, 'Yes', 'Yes'] * 3],
                'Application': [None, *[None, 'lcars', 'lcars'] * 3],
                'Metric': [None, *[None, 'nup', 'nup'] * 3],
                'Environment Designation': [
                    None,
                    'cardassia',
                    'tellar',
                    'tellar',
                    *['aia', 'tellar', 'tellar'] * 2,
                ],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    *['business_unit: neutral', 'business_unit: xahea', 'business_unit: xahea'] * 2,
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_with_web_logic_server(self):
        """Ibm lpar with web logic server (without application)."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        self.generate_weblogic_server(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Component'],
                'Physical Machine': ['11-22-33-444'] * 3,
                'Machine Model': ['bashir'] * 3,
                'Number of Sockets': [246] * 3,
                'Number of Processors': [357] * 3,
                'CPU Model': ['sun ultrasparc t1-'] * 3,
                'CPU Speed': [101] * 3,
                'Cores per CPU': [5] * 3,
                'Threads per Core': [6] * 3,
                'Virtual Machine L1': [None, *['wolf.zero'] * 2],
                'Virtualization Technology': [None, Virtualization.LPAR, None],
                'Operating System': [None, *['invincible'] * 2],
                'Online Virtual CPUs': [None, 3, 3],
                'Entitled Capacity': [None, 2, 2],
                'LPAR Type': [None, 'dedicated', 'dedicated'],
                'LPAR Mode': [None, 'capped', 'capped'],
                'Total Cores': [5 * 357, 2, None],
                'Core Factor': [0.25, 0.25, None],
                'Product Type': [None, None, 'WBL_ST'],
                'Component': [None, None, 'weblogic server'],
                'Version': [None, None, '1.2.3'],
                'Application': [None, None, 'weblogic'],
                'Metric': [None, None, 'stasis'],
                'Environment Designation': [None, 'cardassia', 'zimja'],
                'Tags': [None, 'business_unit: delphic', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual(complete_sheet['data'], middleware_sheet['data'])

    def test_ibm_lpar_with_web_logic_server_with_app(self):
        """Ibm lpar machine with web logic server (with application)."""
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        self.generate_app_on_weblogic_server(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Component', 'Component'],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'Virtual Machine L1': [None, *['wolf.zero'] * 3],
                'Virtualization Technology': [None, Virtualization.LPAR, None, None],
                'Operating System': [None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3],
                'Entitled Capacity': [None, *[2] * 3],
                'LPAR Type': [None, *['dedicated'] * 3],
                'LPAR Mode': [None, *['capped'] * 3],
                'Total Cores': [5 * 357, 2, None, None],
                'Core Factor': [0.25, 0.25, None, None],
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': [None, 'cardassia', 'zimja', 'zimja'],
                'Tags': [None, 'business_unit: delphic', None, None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual(complete_sheet['data'], middleware_sheet['data'])

    def test_ibm_lpar_with_database_and_web_logic_server(self):
        """Ibm lpar machine with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        ibm_lpar_machine = self.generate_ibm_lpar_machine_infrastructure()[0]
        self.generate_app_on_weblogic_server(ibm_lpar_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2, *['Component'] * 2],
                'Physical Machine': ['11-22-33-444'] * 6,
                'Machine Model': ['bashir'] * 6,
                'Number of Sockets': [246] * 6,
                'Number of Processors': [357] * 6,
                'CPU Model': ['sun ultrasparc t1-'] * 6,
                'CPU Speed': [101] * 6,
                'Cores per CPU': [5] * 6,
                'Threads per Core': [6] * 6,
                'Virtual Machine L1': [None, *['wolf.zero'] * 5],
                'Virtualization Technology': [None, Virtualization.LPAR, *[None] * 4],
                'Operating System': [None, *['invincible'] * 5],
                'Online Virtual CPUs': [None, *[3] * 5],
                'Entitled Capacity': [None, *[2] * 5],
                'LPAR Type': [None, *['dedicated'] * 5],
                'LPAR Mode': [None, *['capped'] * 5],
                'Total Cores': [5 * 357, 2, *[None] * 4],
                'Core Factor': [0.25, 0.25, *[None] * 4],
                'Product Type': [None, None, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 4, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [None, None, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [None, None, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [None, None, 'Yes', 'Yes', None, None],
                'Application': [None, None, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [None, None, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': [None, 'cardassia', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'Virtual Machine L1': [None, *['wolf.zero'] * 3],
                'Virtualization Technology': [None, Virtualization.LPAR, *[None] * 2],
                'Operating System': [None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3],
                'Entitled Capacity': [None, *[2] * 3],
                'LPAR Type': [None, *['dedicated'] * 3],
                'LPAR Mode': [None, *['capped'] * 3],
                'Total Cores': [5 * 357, 2, None, None],
                'Core Factor': [0.25, 0.25, None, None],
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': [None, 'cardassia', 'tellar', 'tellar'],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'Virtual Machine L1': [None, *['wolf.zero'] * 3],
                'Virtualization Technology': [None, Virtualization.LPAR, None, None],
                'Operating System': [None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, *[3] * 3],
                'Entitled Capacity': [None, *[2] * 3],
                'LPAR Type': [None, *['dedicated'] * 3],
                'LPAR Mode': [None, *['capped'] * 3],
                'Total Cores': [5 * 357, 2, None, None],
                'Core Factor': [0.25, 0.25, None, None],
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': [None, 'cardassia', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: delphic',
                    None,
                    None,
                ],
            },
        )

    # Ibm lpar cpu pool machines tests
    def test_hardware_ibm_lpar_cpu_pool_machine_infrastructure(self):
        """Hardwarware only - ibm lpar cpu pool machine infrastructure."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        for ibm_lpar_machine in ibm_lpar_machines:
            self.add_licensable_unit(ibm_lpar_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2],
                'Business Unit': ['nekrit', 'nekrit', 'nekrit', 'nekrit', 'nekrit', 'nekrit', 'nekrit'],
                'Physical Machine': ['11-22-33-444'] * 7,
                'Machine Model': ['bashir'] * 7,
                'Number of Sockets': [246] * 7,
                'Number of Processors': [357] * 7,
                'CPU Model': ['sun ultrasparc t1-'] * 7,
                'CPU Speed': [101] * 7,
                'Cores per CPU': [5] * 7,
                'Threads per Core': [6] * 7,
                'CPU Pool': [None, *[1234] * 3, *[5678] * 3],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 3],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    'proxima_centauri.two',
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                ],
                'Operating System': [None, None, 'invincible', 'invincible', None, 'invincible', 'invincible'],
                'Online Virtual CPUs': [None, None, 4, 4, None, 4, 4],
                'Entitled Capacity': [None, None, 3, 3, None, 3, 3],
                'LPAR Type': [None, None, 'shared', 'shared', None, 'shared', 'shared'],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', 'uncapped'],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4],
                'Core Factor': [0.25] * 7,
                'Oracle Processors': [0, 78, 75, 75, 78, 75, 75],
                'Oracle Standard Edition Processors': [1, 79, 76, 76, 79, 76, 76],
                'Environment Designation': [None, *[None, 'betazed', 'betazed'] * 2],
                'Tags': [None, *[None, 'business_unit: nekrit', 'business_unit: nekrit'] * 2],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_cpu_pool_with_non_multitenant_database(self):
        """Ibm lpar cpu pool with two non-multitenant databases - one enterprise and one standard."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            ibm_lpar_machines[3],
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(ibm_lpar_machines[3])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Database Instance',
                    'Database Instance',
                ],
                'Warnings': [*[None] * 7, ee_warning, None],
                'Physical Machine': ['11-22-33-444'] * 9,
                'Machine Model': ['bashir'] * 9,
                'Number of Sockets': [246] * 9,
                'Number of Processors': [357] * 9,
                'CPU Model': ['sun ultrasparc t1-'] * 9,
                'CPU Speed': [101] * 9,
                'Cores per CPU': [5] * 9,
                'Threads per Core': [6] * 9,
                'CPU Pool': [None, *[1234] * 3, *[5678] * 5],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 5],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    None,
                ],
                'Operating System': [None, None, *['invincible'] * 2, None, *['invincible'] * 4],
                'Online Virtual CPUs': [None, None, 4, 4, None, *[4] * 4],
                'Entitled Capacity': [None, None, 3, 3, None, *[3] * 4],
                'LPAR Type': [None, None, *['shared'] * 2, None, *['shared'] * 4],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 3],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, None, None],
                'Core Factor': [*[0.25] * 7, None, None],
                'Product Type': [*[None] * 7, 'DB_SE', 'DB_EE'],
                'Instance Name': [*[None] * 7, 'kirk', 'kirk'],
                'Version': [*[None] * 7, '1.0.0', '1.0.0'],
                'Instance Reliability': [*[None] * 7, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [*[None] * 7, 'Yes', 'Yes'],
                'Advanced Security Used': [*[None] * 7, 'Yes', 'Yes'],
                'Application': [*[None] * 7, 'lcars', 'lcars'],
                'Metric': [*[None] * 7, 'nup', 'nup'],
                'Environment Designation': [None, *[None, 'betazed', 'betazed'] * 2, 'altair', 'altair'],
                'Tags': [
                    None,
                    *[None, 'business_unit: nekrit', 'business_unit: nekrit'] * 2,
                    'business_unit: xindus',
                    'business_unit: xindus',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                ],
                'Warnings': [*[None] * 3, ee_warning, None],
                'Physical Machine': ['11-22-33-444'] * 5,
                'Machine Model': ['bashir'] * 5,
                'Number of Sockets': [246] * 5,
                'Number of Processors': [357] * 5,
                'CPU Model': ['sun ultrasparc t1-'] * 5,
                'CPU Speed': [101] * 5,
                'Cores per CPU': [5] * 5,
                'Threads per Core': [6] * 5,
                'CPU Pool': [None, *[5678] * 4],
                'Active CPUs in Pool': [None, *[3] * 4],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 3],
                'Virtualization Technology': [None, None, Virtualization.LPAR, None, None],
                'Operating System': [None, None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, None, *[4] * 3],
                'Entitled Capacity': [None, None, *[3] * 3],
                'LPAR Type': [None, None, *['shared'] * 3],
                'LPAR Mode': [None, None, *['uncapped'] * 3],
                'Total Cores': [5 * 357, 3, 4, None, None],
                'Core Factor': [*[0.25] * 3, None, None],
                'Product Type': [*[None] * 3, 'DB_SE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'kirk', 'kirk'],
                'Version': [*[None] * 3, '1.0.0', '1.0.0'],
                'Instance Reliability': [*[None] * 3, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [*[None] * 3, 'Yes', 'Yes'],
                'Advanced Security Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': [None, None, 'betazed', 'altair', 'altair'],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    'business_unit: xindus',
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_cpu_pool_with_multitenant_database(self):
        """Ibm lpar cpu pool with multitenant database."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ibm_lpar_machines[3])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Database Instance',
                    'Database Instance',
                ],
                'Physical Machine': ['11-22-33-444'] * 9,
                'Machine Model': ['bashir'] * 9,
                'Number of Sockets': [246] * 9,
                'Number of Processors': [357] * 9,
                'CPU Model': ['sun ultrasparc t1-'] * 9,
                'CPU Speed': [101] * 9,
                'Cores per CPU': [5] * 9,
                'Threads per Core': [6] * 9,
                'CPU Pool': [None, *[1234] * 3, *[5678] * 5],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 5],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    None,
                ],
                'Operating System': [None, None, *['invincible'] * 2, None, *['invincible'] * 4],
                'Online Virtual CPUs': [None, None, 4, 4, None, *[4] * 4],
                'Entitled Capacity': [None, None, 3, 3, None, *[3] * 4],
                'LPAR Type': [None, None, *['shared'] * 2, None, *['shared'] * 4],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 3],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, None, None],
                'Core Factor': [*[0.25] * 7, None, None],
                'Product Type': [*[None] * 7, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 7, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 7, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 7, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 7, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 7, 'Yes', 'Yes'],
                'Application': [*[None] * 7, 'lcars', 'lcars'],
                'Metric': [*[None] * 7, 'nup', 'nup'],
                'Environment Designation': [None, *[None, 'betazed', 'betazed'] * 2, 'tellar', 'tellar'],
                'Tags': [
                    None,
                    *[None, 'business_unit: nekrit', 'business_unit: nekrit'] * 2,
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                ],
                'Physical Machine': ['11-22-33-444'] * 5,
                'Machine Model': ['bashir'] * 5,
                'Number of Sockets': [246] * 5,
                'Number of Processors': [357] * 5,
                'CPU Model': ['sun ultrasparc t1-'] * 5,
                'CPU Speed': [101] * 5,
                'Cores per CPU': [5] * 5,
                'Threads per Core': [6] * 5,
                'CPU Pool': [None, *[5678] * 4],
                'Active CPUs in Pool': [None, *[3] * 4],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 3],
                'Virtualization Technology': [None, None, Virtualization.LPAR, None, None],
                'Operating System': [None, None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, None, *[4] * 3],
                'Entitled Capacity': [None, None, *[3] * 3],
                'LPAR Type': [None, None, *['shared'] * 3],
                'LPAR Mode': [None, None, *['uncapped'] * 3],
                'Total Cores': [5 * 357, 3, 4, None, None],
                'Core Factor': [*[0.25] * 3, None, None],
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 3, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 3, db_instance._reliability, db_instance._reliability],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': [None, None, 'betazed', 'tellar', 'tellar'],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_cpu_pool_with_database_managed_by_oem(self):
        """Ibm lpar cpu pool with database managed by oem - one enterprise and one standard."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machines[3])
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machines[3], edition='standard')
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance'] * 4,
                ],
                'Warnings': [*[None] * 8, ee_warning, *[None] * 5, ee_warning, None, ee_warning],
                'Physical Machine': [*['11-22-33-444'] * 9, *['saturn', 'saturn', 'titan', 'titan'] * 2],
                'Machine Model': [*['bashir'] * 9, *[None] * 8],
                'Number of Sockets': [*[246] * 9, *[None] * 8],
                'Number of Processors': [*[357] * 9, *[None] * 8],
                'CPU Model': [*['sun ultrasparc t1-'] * 9, *[None] * 8],
                'CPU Speed': [*[101] * 9, *[None] * 8],
                'Cores per CPU': [*[5] * 9, *[None] * 8],
                'Threads per Core': [*[6] * 9, *[None] * 8],
                'CPU Pool': [None, *[1234] * 3, *[5678] * 5, *[None] * 8],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 5, *[None] * 8],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                    *[None] * 8,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    *[None] * 10,
                ],
                'Operating System': [
                    None,
                    None,
                    *['invincible'] * 2,
                    None,
                    *['invincible'] * 4,
                    *['yorktown saturn', 'yorktown saturn', 'yorktown titan', 'yorktown titan'] * 2,
                ],
                'Online Virtual CPUs': [None, None, 4, 4, None, *[4] * 4, *[None] * 8],
                'Entitled Capacity': [None, None, 3, 3, None, *[3] * 4, *[None] * 8],
                'LPAR Type': [None, None, *['shared'] * 2, None, *['shared'] * 4, *[None] * 8],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 3, *[None] * 8],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, *[None] * 10],
                'Core Factor': [*[0.25] * 7, *[None] * 10],
                'Product Type': [
                    *[None] * 7,
                    'DB_EE',
                    'DB_SE',
                    None,
                    'DB_EE',
                    None,
                    'DB_EE',
                    None,
                    'DB_SE',
                    None,
                    'DB_SE',
                ],
                'Instance Name': [*[None] * 7, 'kirk', 'kirk', *[None, 'saturn_saviour', None, 'titan_saviour'] * 2],
                'Version': [*[None] * 7, '1.0.0', '1.0.0', *[None, '1.0.0'] * 4],
                'Instance Reliability': [*[None] * 7, NotNone(), NotNone(), *[None, NotNone()] * 4],
                'Diagnostics Pack Used': [*[None] * 7, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Tuning Pack Used': [*[None] * 10, 'Yes', *[None] * 3, 'Yes', None, None],
                'Change Management Pack Used': [*[None] * 12, 'Yes', *[None] * 3, 'Yes'],
                'Advanced Security Used': [*[None] * 7, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Application': [*[None] * 7, 'lcars', 'lcars', *[None, 'lcars'] * 4],
                'Metric': [*[None] * 7, 'nup', 'nup', *[None, 'nup'] * 4],
                'Environment Designation': [
                    None,
                    None,
                    'betazed',
                    'betazed',
                    None,
                    'betazed',
                    'betazed',
                    'altair',
                    'altair',
                    *['aia', 'altair'] * 4,
                ],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    'business_unit: nekrit',
                    None,
                    'business_unit: nekrit',
                    'business_unit: nekrit',
                    'business_unit: xindus',
                    'business_unit: xindus',
                    *['business_unit: neutral', 'business_unit: xindus'] * 4,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance'] * 4,
                ],
                'Warnings': [*[None] * 4, ee_warning, *[None] * 5, ee_warning, None, ee_warning],
                'Physical Machine': [*['11-22-33-444'] * 5, *['saturn', 'saturn', 'titan', 'titan'] * 2],
                'Machine Model': [*['bashir'] * 5, *[None] * 8],
                'Number of Sockets': [*[246] * 5, *[None] * 8],
                'Number of Processors': [*[357] * 5, *[None] * 8],
                'CPU Model': [*['sun ultrasparc t1-'] * 5, *[None] * 8],
                'CPU Speed': [*[101] * 5, *[None] * 8],
                'Cores per CPU': [*[5] * 5, *[None] * 8],
                'Threads per Core': [*[6] * 5, *[None] * 8],
                'CPU Pool': [None, *[5678] * 4, *[None] * 8],
                'Active CPUs in Pool': [None, *[3] * 4, *[None] * 8],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 3, *[None] * 8],
                'Virtualization Technology': [None, None, Virtualization.LPAR, *[None] * 10],
                'Operating System': [
                    None,
                    None,
                    *['invincible'] * 3,
                    *['yorktown saturn', 'yorktown saturn', 'yorktown titan', 'yorktown titan'] * 2,
                ],
                'Online Virtual CPUs': [None, None, *[4] * 3, *[None] * 8],
                'Entitled Capacity': [None, None, *[3] * 3, *[None] * 8],
                'LPAR Type': [None, None, *['shared'] * 3, *[None] * 8],
                'LPAR Mode': [None, None, *['uncapped'] * 3, *[None] * 8],
                'Total Cores': [5 * 357, 3, 4, *[None] * 10],
                'Core Factor': [*[0.25] * 3, *[None] * 10],
                'Product Type': [
                    *[None] * 3,
                    'DB_EE',
                    'DB_SE',
                    None,
                    'DB_EE',
                    None,
                    'DB_EE',
                    None,
                    'DB_SE',
                    None,
                    'DB_SE',
                ],
                'Instance Name': [*[None] * 3, 'kirk', 'kirk', *[None, 'saturn_saviour', None, 'titan_saviour'] * 2],
                'Version': [*[None] * 3, '1.0.0', '1.0.0', *[None, '1.0.0'] * 4],
                'Instance Reliability': [*[None] * 3, NotNone(), NotNone(), *[None, NotNone()] * 4],
                'Diagnostics Pack Used': [*[None] * 3, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Tuning Pack Used': [*[None] * 6, 'Yes', *[None] * 3, 'Yes', None, None],
                'Change Management Pack Used': [*[None] * 8, 'Yes', *[None] * 3, 'Yes'],
                'Advanced Security Used': [*[None] * 3, 'Yes', 'Yes', *[None, 'Yes'] * 4],
                'Application': [*[None] * 3, 'lcars', 'lcars', *[None, 'lcars'] * 4],
                'Metric': [*[None] * 3, 'nup', 'nup', *[None, 'nup'] * 4],
                'Environment Designation': [None, None, 'betazed', 'altair', 'altair', *['aia', 'altair'] * 4],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    'business_unit: xindus',
                    'business_unit: xindus',
                    *['business_unit: neutral', 'business_unit: xindus'] * 4,
                ],
            },
        )
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_cpu_pool_with_multitenant_database_managed_by_oem(self):
        """Ibm lpar cpu pool machine with multitenant database managed by oem."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        self.generate_standalone_database_managed_by_oem(ibm_lpar_machines[3], multitenant=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance', 'Database Instance'] * 2,
                ],
                'Physical Machine': [*['11-22-33-444'] * 9, *['saturn'] * 3, *['titan'] * 3],
                'Machine Model': [*['bashir'] * 9, *[None] * 6],
                'Number of Sockets': [*[246] * 9, *[None] * 6],
                'Number of Processors': [*[357] * 9, *[None] * 6],
                'CPU Model': [*['sun ultrasparc t1-'] * 9, *[None] * 6],
                'CPU Speed': [*[101] * 9, *[None] * 6],
                'Cores per CPU': [*[5] * 9, *[None] * 6],
                'Threads per Core': [*[6] * 9, *[None] * 6],
                'CPU Pool': [None, *[1234] * 3, *[5678] * 5, *[None] * 6],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 5, *[None] * 6],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                    *[None] * 6,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    *[None] * 8,
                ],
                'Operating System': [
                    None,
                    None,
                    *['invincible'] * 2,
                    None,
                    *['invincible'] * 4,
                    *['yorktown saturn'] * 3,
                    *['yorktown titan'] * 3,
                ],
                'Online Virtual CPUs': [None, None, 4, 4, None, *[4] * 4, *[None] * 6],
                'Entitled Capacity': [None, None, 3, 3, None, *[3] * 4, *[None] * 6],
                'LPAR Type': [None, None, *['shared'] * 2, None, *['shared'] * 4, *[None] * 6],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 3, *[None] * 6],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, *[None] * 8],
                'Core Factor': [*[0.25] * 7, *[None] * 8],
                'Product Type': [*[None] * 6, *[None, 'DB_EE', 'DB_EE'] * 3],
                'Instance Name': [
                    *[None] * 7,
                    'spock~cdb_root',
                    'spock~vulcan_human',
                    None,
                    'saturn_saviour~cdb_root',
                    'saturn_saviour~vulcan_human',
                    None,
                    'titan_saviour~cdb_root',
                    'titan_saviour~vulcan_human',
                ],
                'Version': [*[None] * 6, *[None, '9.9.9', '9.9.9'] * 3],
                'Instance Reliability': [*[None] * 6, *[None, NotNone(), NotNone()] * 3],
                'Tuning Pack Used': [*[None] * 10, 'Yes', 'Yes', *[None] * 3],
                'Change Management Pack Used': [*[None] * 13, 'Yes', 'Yes'],
                'Olap Used': [*[None] * 6, *[None, 'Yes*', 'Yes*'] * 3],
                'Partitioning Used': [*[None] * 6, *[None, 'Yes', 'Yes'] * 3],
                'Application': [*[None] * 7, 'lcars', 'lcars', *[None, 'lcars', 'lcars'] * 2],
                'Metric': [*[None] * 7, 'nup', 'nup', *[None, 'nup', 'nup'] * 2],
                'Environment Designation': [
                    None,
                    None,
                    'betazed',
                    'betazed',
                    None,
                    'betazed',
                    'betazed',
                    'tellar',
                    'tellar',
                    *['aia', 'tellar', 'tellar'] * 2,
                ],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    'business_unit: nekrit',
                    None,
                    'business_unit: nekrit',
                    'business_unit: nekrit',
                    *['business_unit: xahea', 'business_unit: xahea', 'business_unit: neutral'] * 2,
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                    *['Unclassified', 'Database Instance', 'Database Instance'] * 2,
                ],
                'Physical Machine': [*['11-22-33-444'] * 5, *['saturn'] * 3, *['titan'] * 3],
                'Machine Model': [*['bashir'] * 5, *[None] * 6],
                'Number of Sockets': [*[246] * 5, *[None] * 6],
                'Number of Processors': [*[357] * 5, *[None] * 6],
                'CPU Model': [*['sun ultrasparc t1-'] * 5, *[None] * 6],
                'CPU Speed': [*[101] * 5, *[None] * 6],
                'Cores per CPU': [*[5] * 5, *[None] * 6],
                'Threads per Core': [*[6] * 5, *[None] * 6],
                'CPU Pool': [None, *[5678] * 4, *[None] * 6],
                'Active CPUs in Pool': [None, *[3] * 4, *[None] * 6],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 3, *[None] * 6],
                'Virtualization Technology': [None, None, Virtualization.LPAR, *[None] * 8],
                'Operating System': [
                    None,
                    None,
                    *['invincible'] * 3,
                    *['yorktown saturn'] * 3,
                    *['yorktown titan'] * 3,
                ],
                'Online Virtual CPUs': [None, None, *[4] * 3, *[None] * 6],
                'Entitled Capacity': [None, None, *[3] * 3, *[None] * 6],
                'LPAR Type': [None, None, *['shared'] * 3, *[None] * 6],
                'LPAR Mode': [None, None, *['uncapped'] * 3, *[None] * 6],
                'Total Cores': [5 * 357, 3, 4, *[None] * 8],
                'Core Factor': [*[0.25] * 3, *[None] * 8],
                'Product Type': [None, None, *[None, 'DB_EE', 'DB_EE'] * 3],
                'Instance Name': [
                    *[None] * 3,
                    'spock~cdb_root',
                    'spock~vulcan_human',
                    None,
                    'saturn_saviour~cdb_root',
                    'saturn_saviour~vulcan_human',
                    None,
                    'titan_saviour~cdb_root',
                    'titan_saviour~vulcan_human',
                ],
                'Version': [None, None, *[None, '9.9.9', '9.9.9'] * 3],
                'Instance Reliability': [None, None, *[None, NotNone(), NotNone()] * 3],
                'Tuning Pack Used': [*[None] * 6, 'Yes', 'Yes', *[None] * 3],
                'Change Management Pack Used': [*[None] * 9, 'Yes', 'Yes'],
                'Olap Used': [None, None, *[None, 'Yes*', 'Yes*'] * 3],
                'Partitioning Used': [None, None, *[None, 'Yes', 'Yes'] * 3],
                'Application': [*[None] * 3, 'lcars', 'lcars', *[None, 'lcars', 'lcars'] * 2],
                'Metric': [*[None] * 3, 'nup', 'nup', *[None, 'nup', 'nup'] * 2],
                'Environment Designation': [
                    None,
                    None,
                    'betazed',
                    'tellar',
                    'tellar',
                    *['aia', 'tellar', 'tellar'] * 2,
                ],
                'Tags': [
                    None,
                    None,
                    'business_unit: nekrit',
                    *['business_unit: xahea', 'business_unit: xahea', 'business_unit: neutral'] * 2,
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assertEqual([], middleware_sheet['data'])

    def test_ibm_lpar_cpu_pool_with_web_logic_server(self):
        """Ibm lpar cpu pool with web logic server (without application)."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        self.generate_weblogic_server(ibm_lpar_machines[3])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Component',
                ],
                'Physical Machine': ['11-22-33-444'] * 8,
                'Machine Model': ['bashir'] * 8,
                'Number of Sockets': [246] * 8,
                'Number of Processors': [357] * 8,
                'CPU Model': ['sun ultrasparc t1-'] * 8,
                'CPU Speed': [101] * 8,
                'Cores per CPU': [5] * 8,
                'Threads per Core': [6] * 8,
                'CPU Pool': [None, *[1234] * 3, *[5678] * 4],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 4],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 2,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                ],
                'Operating System': [None, None, 'invincible', 'invincible', None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, None, 4, 4, None, 4, 4, 4],
                'Entitled Capacity': [None, None, 3, 3, None, 3, 3, 3],
                'LPAR Type': [None, None, 'shared', 'shared', None, *['shared'] * 3],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 2],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, None],
                'Core Factor': [*[0.25] * 7, None],
                'Product Type': [*[None] * 7, 'WBL_ST'],
                'Component': [*[None] * 7, 'weblogic server'],
                'Version': [*[None] * 7, '1.2.3'],
                'Application': [*[None] * 6, None, 'weblogic'],
                'Metric': [*[None] * 6, None, 'stasis'],
                'Environment Designation': [None, *[None, 'betazed', 'betazed'] * 2, 'zimja'],
                'Tags': [None, *[None, 'business_unit: nekrit', 'business_unit: nekrit'] * 2, None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool 1', 'Virtual Machine L1', 'Component'],
                'Physical Machine': ['11-22-33-444'] * 4,
                'Machine Model': ['bashir'] * 4,
                'Number of Sockets': [246] * 4,
                'Number of Processors': [357] * 4,
                'CPU Model': ['sun ultrasparc t1-'] * 4,
                'CPU Speed': [101] * 4,
                'Cores per CPU': [5] * 4,
                'Threads per Core': [6] * 4,
                'CPU Pool': [None, *[5678] * 3],
                'Active CPUs in Pool': [None, *[3] * 3],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 2],
                'Virtualization Technology': [None, None, Virtualization.LPAR, None],
                'Operating System': [None, None, *['invincible'] * 2],
                'Online Virtual CPUs': [None, None, 4, 4],
                'Entitled Capacity': [None, None, 3, 3],
                'LPAR Type': [None, None, *['shared'] * 2],
                'LPAR Mode': [None, None, *['uncapped'] * 2],
                'Total Cores': [5 * 357, 3, 4, None],
                'Core Factor': [*[0.25] * 3, None],
                'Product Type': [*[None] * 3, 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [*[None] * 3, 'weblogic'],
                'Metric': [*[None] * 3, 'stasis'],
                'Environment Designation': [None, None, 'betazed', 'zimja'],
                'Tags': [None, None, 'business_unit: nekrit', None],
            },
        )

    def test_ibm_lpar_cpu_pool_with_web_logic_server_with_app(self):
        """Ibm lpar cpu pool with web logic server (with application)."""
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        self.generate_app_on_weblogic_server(ibm_lpar_machines[3])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['CPU Pool 1', 'Virtual Machine L1', 'Virtual Machine L1'] * 2,
                    'Component',
                    'Component',
                ],
                'Physical Machine': ['11-22-33-444'] * 9,
                'Machine Model': ['bashir'] * 9,
                'Number of Sockets': [246] * 9,
                'Number of Processors': [357] * 9,
                'CPU Model': ['sun ultrasparc t1-'] * 9,
                'CPU Speed': [101] * 9,
                'Cores per CPU': [5] * 9,
                'Threads per Core': [6] * 9,
                'CPU Pool': [None, *[1234] * 3, *[5678] * 5],
                'Active CPUs in Pool': [None, *[2] * 3, *[3] * 5],
                'Virtual Machine L1': [
                    None,
                    None,
                    'pluto.one',
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                ],
                'Virtualization Technology': [
                    None,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    None,
                ],
                'Operating System': [None, None, 'invincible', 'invincible', None, *['invincible'] * 4],
                'Online Virtual CPUs': [None, None, 4, 4, None, *[4] * 4],
                'Entitled Capacity': [None, None, 3, 3, None, *[3] * 4],
                'LPAR Type': [None, None, 'shared', 'shared', None, *['shared'] * 4],
                'LPAR Mode': [None, None, 'capped', 'uncapped', None, 'capped', *['uncapped'] * 3],
                'Total Cores': [5 * 357, 2, 3, 4, 3, 3, 4, None, None],
                'Core Factor': [*[0.25] * 7, None, None],
                'Product Type': [*[None] * 7, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 7, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 8, '1.2.3'],
                'Application': [*[None] * 6, None, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 6, None, 'stasis', 'stasis'],
                'Environment Designation': [None, *[None, 'betazed', 'betazed'] * 2, 'zimja', 'zimja'],
                'Tags': [None, *[None, 'business_unit: nekrit', 'business_unit: nekrit'] * 2, None, None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool 1', 'Virtual Machine L1', 'Component', 'Component'],
                'Physical Machine': ['11-22-33-444'] * 5,
                'Machine Model': ['bashir'] * 5,
                'Number of Sockets': [246] * 5,
                'Number of Processors': [357] * 5,
                'CPU Model': ['sun ultrasparc t1-'] * 5,
                'CPU Speed': [101] * 5,
                'Cores per CPU': [5] * 5,
                'Threads per Core': [6] * 5,
                'CPU Pool': [None, *[5678] * 4],
                'Active CPUs in Pool': [None, *[3] * 4],
                'Virtual Machine L1': [None, None, *['proxima_centauri.two'] * 3],
                'Virtualization Technology': [None, None, Virtualization.LPAR, None, None],
                'Operating System': [None, None, *['invincible'] * 3],
                'Online Virtual CPUs': [None, None, *[4] * 3],
                'Entitled Capacity': [None, None, *[3] * 3],
                'LPAR Type': [None, None, *['shared'] * 3],
                'LPAR Mode': [None, None, *['uncapped'] * 3],
                'Total Cores': [5 * 357, 3, 4, None, None],
                'Core Factor': [*[0.25] * 3, None, None],
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 4, '1.2.3'],
                'Application': [*[None] * 3, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 3, 'stasis', 'stasis'],
                'Environment Designation': [None, None, 'betazed', 'zimja', 'zimja'],
                'Tags': [None, None, 'business_unit: nekrit', None, None],
            },
        )

    def test_ibm_lpar_cpu_pool_with_database_and_web_logic_server(self):
        """Ibm lpar cpu pool with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        ibm_lpar_machines = self.generate_ibm_lpar_machine_infrastructure(cpu_pool=True)
        self.generate_app_on_weblogic_server(ibm_lpar_machines[0])
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ibm_lpar_machines[3])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    *['Component'] * 2,
                    'Virtual Machine L1',
                    'CPU Pool 1',
                    'Virtual Machine L1',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                ],
                'Physical Machine': ['11-22-33-444'] * 11,
                'Machine Model': ['bashir'] * 11,
                'Number of Sockets': [246] * 11,
                'Number of Processors': [357] * 11,
                'CPU Model': ['sun ultrasparc t1-'] * 11,
                'CPU Speed': [101] * 11,
                'Cores per CPU': [5] * 11,
                'Threads per Core': [6] * 11,
                'CPU Pool': [None, *[1234] * 5, *[5678] * 5],
                'Active CPUs in Pool': [None, *[2] * 5, *[3] * 5],
                'Virtual Machine L1': [
                    None,
                    None,
                    *['pluto.one'] * 3,
                    'pluto.two',
                    None,
                    'proxima_centauri.one',
                    *['proxima_centauri.two'] * 3,
                ],
                'Virtualization Technology': [
                    *[None, None, Virtualization.LPAR] * 2,
                    None,
                    Virtualization.LPAR,
                    Virtualization.LPAR,
                    None,
                    None,
                ],
                'Operating System': [None, *[None, *['invincible'] * 4] * 2],
                'Online Virtual CPUs': [None, *[None, *[4] * 4] * 2],
                'Entitled Capacity': [None, *[None, *[3] * 4] * 2],
                'LPAR Type': [None, *[None, *['shared'] * 4] * 2],
                'LPAR Mode': [None, None, *['capped'] * 3, 'uncapped', None, 'capped', *['uncapped'] * 3],
                'Total Cores': [5 * 357, 2, 3, None, None, 4, 3, 3, 4, None, None],
                'Core Factor': [*[0.25] * 3, None, None, *[0.25] * 4, None, None],
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST', *[None] * 4, 'DB_EE', 'DB_EE'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server', *[None] * 6],
                'Instance Name': [*[None] * 9, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 4, '1.2.3', *[None] * 4, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 9, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 9, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 9, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'weblogic', 'weblogic', *[None] * 4, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'stasis', 'stasis', *[None] * 4, 'nup', 'nup'],
                'Environment Designation': [
                    None,
                    None,
                    'betazed',
                    'zimja',
                    'zimja',
                    'betazed',
                    None,
                    'betazed',
                    'betazed',
                    'tellar',
                    'tellar',
                ],
                'Tags': [
                    None,
                    *[None, 'business_unit: nekrit', None] * 2,
                    'business_unit: nekrit',
                    'business_unit: nekrit',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )

    # Ovm x86 sub capacity machines tests
    def test_hardware_ovm_x86_machine_infrastructure(self):
        """Hardwarware only - ovm x86 machine infrastructure."""
        ovm_machine, ovm_hosts = self.generate_ovm_x86_machine_infrastructure()
        for machine in [ovm_machine, *ovm_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1'],
                'Business Unit': ['bajoran, spatial', 'spatial', 'spatial'],
                'Physical Machine': ['sun.gamma', 'sun.gamma', 'sun.gamma'],
                'Machine Model': ['julian', 'julian', 'julian'],
                'Number of Sockets': [123, 123, 123],
                'Number of Processors': [456, 456, 456],
                'CPU Model': ['beverly', 'beverly', 'beverly'],
                'CPU Speed': [789, 789, 789],
                'Cores per CPU': [2, 2, 2],
                'Threads per Core': [3, 3, 3],
                'CPU Pool': [None, '2', '2'],
                'Virtual Machine L1': [None, None, 'venus'],
                'Virtualization Technology': [None, None, Virtualization.OVM_X86],
                'Operating System': ['defiant', None, 'discovery'],
                'Assigned Threads': [11, None, None],
                'OVM vCPUs': [None, None, 222],
                'OVM cpu affinity': [None, None, '2'],
                'Total Cores': [2 * 456, None, 1],
                'Core Factor': [0.5, None, 0.5],  # default value
                'Oracle Processors': [0, 9, 6],
                'Oracle Standard Edition Processors': [1, 10, 7],
                'Environment Designation': ['nimbus', None, 'qonos'],
                'Tags': ['business_unit: bajoran', None, 'business_unit: spatial'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ovm_x86_with_non_multitenant_database(self):
        """Ovm x86 with two non-multitenant databases - one enterprise and one standard."""
        ovm_machine, _ = self.generate_ovm_x86_machine_infrastructure()
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            ovm_machine,
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(ovm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                ],
                'Business Unit': ['bajoran, spatial, xindus', 'spatial, xindus', 'spatial, xindus', 'xindus', 'xindus'],
                'Warnings': [*[None] * 3, ee_warning, None],
                'Physical Machine': ['sun.gamma'] * 5,
                'Machine Model': ['julian'] * 5,
                'Number of Sockets': [123] * 5,
                'Number of Processors': [456] * 5,
                'CPU Model': ['beverly'] * 5,
                'CPU Speed': [789] * 5,
                'Cores per CPU': [2] * 5,
                'Threads per Core': [3] * 5,
                'CPU Pool': [
                    None,
                    *['2'] * 4,
                ],  # TODO: ovm_configuration.cpu_affinity is a string in the model. Is that correct?
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3],
                'Operating System': ['defiant', None, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 4],
                'OVM vCPUs': [None, None, 222, 222, 222],
                'OVM cpu affinity': [
                    None,
                    None,
                    *['2'] * 3,
                ],  # TODO: ovm_configuration.cpu_affinity is a string in the model. Is that correct?
                'Total Cores': [2 * 456, None, 1, None, None],
                'Core Factor': [0.5, None, 0.5, None, None],  # default value
                'Product Type': [*[None] * 3, 'DB_SE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'kirk', 'kirk'],
                'Version': [*[None] * 3, '1.0.0', '1.0.0'],
                'Instance Reliability': [*[None] * 3, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [*[None] * 3, 'Yes', 'Yes'],
                'Advanced Security Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': ['nimbus', None, 'qonos', 'altair', 'altair'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: spatial',
                    'business_unit: xindus',
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ovm_x86_with_database_and_web_logic_server(self):
        """Ovm x86 with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        ovm_machine, _ = self.generate_ovm_x86_machine_infrastructure()
        self.generate_app_on_weblogic_server(ovm_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ovm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                ],
                'Business Unit': [
                    'bajoran, spatial, xahea',
                    'spatial, xahea',
                    'spatial, xahea',
                    'xahea',
                    'xahea',
                    None,
                    None,
                ],
                'Physical Machine': [*['sun.gamma'] * 7],
                'Machine Model': [*['julian'] * 7],
                'Number of Sockets': [*[123] * 7],
                'Number of Processors': [*[456] * 7],
                'CPU Model': [*['beverly'] * 7],
                'CPU Speed': [*[789] * 7],
                'Cores per CPU': [*[2] * 7],
                'Threads per Core': [*[3] * 7],
                'CPU Pool': [None, *['2'] * 6],
                'Virtual Machine L1': [None, None, *['venus'] * 5],
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 5],
                'Operating System': ['defiant', None, *['discovery'] * 5],
                'Assigned Threads': [11, *[None] * 6],
                'OVM vCPUs': [None, None, *[222] * 5],
                'OVM cpu affinity': [None, None, *['2'] * 5],
                'Total Cores': [2 * 456, None, 1, *[None] * 4],
                'Core Factor': [0.5, None, 0.5, *[None] * 4],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 3, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes', None, None],
                'Application': [None, None, None, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [None, None, None, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', None, 'qonos', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, spatial, xahea', 'spatial, xahea', 'spatial, xahea', 'xahea', 'xahea'],
                'Physical Machine': [*['sun.gamma'] * 5],
                'Machine Model': [*['julian'] * 5],
                'Number of Sockets': [*[123] * 5],
                'Number of Processors': [*[456] * 5],
                'CPU Model': [*['beverly'] * 5],
                'CPU Speed': [*[789] * 5],
                'Cores per CPU': [*[2] * 5],
                'Threads per Core': [*[3] * 5],
                'CPU Pool': [None, *['2'] * 4],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3],
                'Operating System': ['defiant', None, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 4],
                'OVM vCPUs': [None, None, *[222] * 3],
                'OVM cpu affinity': [None, None, *['2'] * 3],
                'Total Cores': [2 * 456, None, 1, None, None],
                'Core Factor': [0.5, None, 0.5, None, None],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 3, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [None, None, None, 'lcars', 'lcars'],
                'Metric': [None, None, None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', None, 'qonos', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, spatial', 'spatial', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 5],
                'Machine Model': [*['julian'] * 5],
                'Number of Sockets': [*[123] * 5],
                'Number of Processors': [*[456] * 5],
                'CPU Model': [*['beverly'] * 5],
                'CPU Speed': [*[789] * 5],
                'Cores per CPU': [*[2] * 5],
                'Threads per Core': [*[3] * 5],
                'CPU Pool': [None, *['2'] * 4],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3],
                'Operating System': ['defiant', None, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 4],
                'OVM vCPUs': [None, None, *[222] * 3],
                'OVM cpu affinity': [None, None, *['2'] * 3],
                'Total Cores': [2 * 456, None, 1, None, None],
                'Core Factor': [0.5, None, 0.5, None, None],  # default value
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 4, '1.2.3'],
                'Application': [None, None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', None, 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    def test_ovm_x86_with_database_and_web_logic_server_on_physical_server(self):
        """Ovm x86 with multitenant database and web logic server with app on ovm host (physical server)."""
        ovm_machine, ovm_hosts = self.generate_ovm_x86_machine_infrastructure()
        self.generate_app_on_weblogic_server(ovm_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ovm_hosts[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Database Instance'] * 2,
                    'CPU Pool',
                    'Virtual Machine L1',
                    *['Component'] * 2,
                ],
                'Business Unit': ['bajoran, spatial, xahea', 'xahea', 'xahea', 'spatial', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 7],
                'Machine Model': [*['julian'] * 7],
                'Number of Sockets': [*[123] * 7],
                'Number of Processors': [*[456] * 7],
                'CPU Model': [*['beverly'] * 7],
                'CPU Speed': [*[789] * 7],
                'Cores per CPU': [*[2] * 7],
                'Threads per Core': [*[3] * 7],
                'CPU Pool': [*[None] * 3, *['2'] * 4],
                'Virtual Machine L1': [*[None] * 4, *['venus'] * 3],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.OVM_X86] * 3],
                'Operating System': ['defiant', *[None] * 3, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 6],
                'OVM vCPUs': [*[None] * 4, *[222] * 3],
                'OVM cpu affinity': [*[None] * 4, *['2'] * 3],
                'Total Cores': [2 * 456, *[None] * 3, 1, None, None],
                'Core Factor': [0.5, *[None] * 3, 0.5, None, None],  # default value
                'Product Type': [None, 'DB_EE', 'DB_EE', None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human', *[None] * 4],
                'Version': [None, '9.9.9', '9.9.9', *[None] * 3, '1.2.3'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2, *[None] * 4],
                'Olap Used': [None, 'Yes*', 'Yes*', *[None] * 4],
                'Partitioning Used': [None, 'Yes', 'Yes', *[None] * 4],
                'Application': [None, 'lcars', 'lcars', None, None, 'weblogic', 'weblogic'],
                'Metric': [None, 'nup', 'nup', None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'tellar', 'tellar', None, 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, xahea', 'xahea', 'xahea'],
                'Physical Machine': [*['sun.gamma'] * 3],
                'Machine Model': [*['julian'] * 3],
                'Number of Sockets': [*[123] * 3],
                'Number of Processors': [*[456] * 3],
                'CPU Model': [*['beverly'] * 3],
                'CPU Speed': [*[789] * 3],
                'Cores per CPU': [*[2] * 3],
                'Threads per Core': [*[3] * 3],
                'Operating System': ['defiant', None, None],
                'Assigned Threads': [11, None, None],
                'Total Cores': [2 * 456, None, None],
                'Core Factor': [0.5, None, None],  # default value
                'Product Type': [None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2],
                'Olap Used': [None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, 'Yes', 'Yes'],
                'Application': [None, 'lcars', 'lcars'],
                'Metric': [None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, spatial', 'spatial', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 5],
                'Machine Model': [*['julian'] * 5],
                'Number of Sockets': [*[123] * 5],
                'Number of Processors': [*[456] * 5],
                'CPU Model': [*['beverly'] * 5],
                'CPU Speed': [*[789] * 5],
                'Cores per CPU': [*[2] * 5],
                'Threads per Core': [*[3] * 5],
                'CPU Pool': [None, *['2'] * 4],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3],
                'Operating System': ['defiant', None, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 4],
                'OVM vCPUs': [None, None, *[222] * 3],
                'OVM cpu affinity': [None, None, *['2'] * 3],
                'Total Cores': [2 * 456, None, 1, None, None],
                'Core Factor': [0.5, None, 0.5, None, None],  # default value
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 4, '1.2.3'],
                'Application': [*[None] * 3, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 3, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', None, 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    # Ovm x86 cpu pool machines tests
    def test_hardware_ovm_x86_cpu_pool_machine_infrastructure(self):
        """Hardwarware only - ovm x86 cpu pool machine infrastructure."""
        self.generate_ovm_x86_machine_infrastructure(cpu_pool=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1'] * 2,
                'Business Unit': ['bajoran, spatial', 'spatial', 'spatial', 'bajoran, spatial', 'spatial', 'spatial'],
                'Physical Machine': ['sun.alpha', 'sun.alpha', 'sun.alpha', 'sun.beta', 'sun.beta', 'sun.beta'],
                'Machine Model': ['julian', 'julian', 'julian'] * 2,
                'Number of Sockets': [123, 123, 123] * 2,
                'Number of Processors': [456, 456, 456] * 2,
                'CPU Model': ['beverly', 'beverly', 'beverly'] * 2,
                'CPU Speed': [789, 789, 789] * 2,
                'Cores per CPU': [2, 2, 2] * 2,
                'Threads per Core': [3, 3, 3] * 2,
                'CPU Pool': [None, '2', '2'] * 2,
                'Virtual Machine L1': [None, None, 'venus'] * 2,
                'Virtualization Technology': [None, None, Virtualization.OVM_X86] * 2,
                'Operating System': ['defiant', None, 'discovery'] * 2,
                'Assigned Threads': [11, None, None] * 2,
                'OVM vCPUs': [None, None, 222] * 2,
                'OVM cpu affinity': [None, None, '2'] * 2,
                'Total Cores': [2 * 456, None, 1] * 2,
                'Core Factor': [0.5, None, 0.5] * 2,  # default value
                'Environment Designation': ['nimbus', None, 'qonos'] * 2,
                'Tags': [*['business_unit: bajoran', None, 'business_unit: spatial'] * 2],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ovm_x86_cpu_pool_with_database_and_web_logic_server(self):
        """OVM x86 cpu pool with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        ovm_machine, _ = self.generate_ovm_x86_machine_infrastructure(cpu_pool=True)
        self.generate_app_on_weblogic_server(ovm_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ovm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'CPU Pool',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                ]
                * 2,
                'Business Unit': [
                    'bajoran, spatial, xahea',
                    'spatial, xahea',
                    'spatial, xahea',
                    'xahea',
                    'xahea',
                    None,
                    None,
                    'bajoran, spatial, xahea',
                    'spatial, xahea',
                    'spatial, xahea',
                    'xahea',
                    'xahea',
                    None,
                    None,
                ],
                'Physical Machine': [*['sun.alpha'] * 7, *['sun.beta'] * 7],
                'Machine Model': [*['julian'] * 14],
                'Number of Sockets': [*[123] * 14],
                'Number of Processors': [*[456] * 14],
                'CPU Model': [*['beverly'] * 14],
                'CPU Speed': [*[789] * 14],
                'Cores per CPU': [*[2] * 14],
                'Threads per Core': [*[3] * 14],
                'CPU Pool': [None, *['2'] * 6] * 2,
                'Virtual Machine L1': [None, None, *['venus'] * 5] * 2,
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 5] * 2,
                'Operating System': ['defiant', None, *['discovery'] * 5] * 2,
                'Assigned Threads': [11, *[None] * 6] * 2,
                'OVM vCPUs': [None, None, *[222] * 5] * 2,
                'OVM cpu affinity': [None, None, *['2'] * 5] * 2,
                'Total Cores': [2 * 456, None, 1, *[None] * 4] * 2,
                'Core Factor': [0.5, None, 0.5, *[None] * 4] * 2,  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'] * 2,
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'] * 2,
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human', None, None] * 2,
                'Version': [*[None] * 3, '9.9.9', '9.9.9', None, '1.2.3'] * 2,
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2, None, None] * 2,
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*', None, None] * 2,
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes', None, None] * 2,
                'Application': [None, None, None, 'lcars', 'lcars', 'weblogic', 'weblogic'] * 2,
                'Metric': [None, None, None, 'nup', 'nup', 'stasis', 'stasis'] * 2,
                'Environment Designation': ['nimbus', None, 'qonos', 'tellar', 'tellar', 'zimja', 'zimja'] * 2,
                'Tags': [
                    *[
                        'business_unit: bajoran',
                        None,
                        'business_unit: spatial',
                        'business_unit: xahea',
                        'business_unit: xahea',
                        None,
                        None,
                    ]
                    * 2,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1', *['Database Instance'] * 2] * 2,
                'Business Unit': [
                    'bajoran, spatial, xahea',
                    'spatial, xahea',
                    'spatial, xahea',
                    'xahea',
                    'xahea',
                    'bajoran, spatial, xahea',
                    'spatial, xahea',
                    'spatial, xahea',
                    'xahea',
                    'xahea',
                ],
                'Physical Machine': [*['sun.alpha'] * 5, *['sun.beta'] * 5],
                'Machine Model': [*['julian'] * 10],
                'Number of Sockets': [*[123] * 10],
                'Number of Processors': [*[456] * 10],
                'CPU Model': [*['beverly'] * 10],
                'CPU Speed': [*[789] * 10],
                'Cores per CPU': [*[2] * 10],
                'Threads per Core': [*[3] * 10],
                'CPU Pool': [None, *['2'] * 4] * 2,
                'Virtual Machine L1': [None, None, *['venus'] * 3] * 2,
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3] * 2,
                'Operating System': ['defiant', None, *['discovery'] * 3] * 2,
                'Assigned Threads': [11, *[None] * 4] * 2,
                'OVM vCPUs': [None, None, *[222] * 3] * 2,
                'OVM cpu affinity': [None, None, *['2'] * 3] * 2,
                'Total Cores': [2 * 456, None, 1, *[None] * 2] * 2,
                'Core Factor': [0.5, None, 0.5, *[None] * 2] * 2,  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE'] * 2,
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human'] * 2,
                'Version': [*[None] * 3, '9.9.9', '9.9.9'] * 2,
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2] * 2,
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*'] * 2,
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes'] * 2,
                'Application': [None, None, None, 'lcars', 'lcars'] * 2,
                'Metric': [None, None, None, 'nup', 'nup'] * 2,
                'Environment Designation': ['nimbus', None, 'qonos', 'tellar', 'tellar'] * 2,
                'Tags': [
                    *[
                        'business_unit: bajoran',
                        None,
                        'business_unit: spatial',
                        'business_unit: xahea',
                        'business_unit: xahea',
                    ]
                    * 2,
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool', 'Virtual Machine L1', *['Component'] * 2] * 2,
                'Business Unit': [
                    'bajoran, spatial',
                    'spatial',
                    'spatial',
                    None,
                    None,
                    'bajoran, spatial',
                    'spatial',
                    'spatial',
                    None,
                    None,
                ],
                'Physical Machine': [*['sun.alpha'] * 5, *['sun.beta'] * 5],
                'Machine Model': [*['julian'] * 10],
                'Number of Sockets': [*[123] * 10],
                'Number of Processors': [*[456] * 10],
                'CPU Model': [*['beverly'] * 10],
                'CPU Speed': [*[789] * 10],
                'Cores per CPU': [*[2] * 10],
                'Threads per Core': [*[3] * 10],
                'CPU Pool': [None, *['2'] * 4] * 2,
                'Virtual Machine L1': [None, None, *['venus'] * 3] * 2,
                'Virtualization Technology': [None, None, *[Virtualization.OVM_X86] * 3] * 2,
                'Operating System': ['defiant', None, *['discovery'] * 3] * 2,
                'Assigned Threads': [11, *[None] * 4] * 2,
                'OVM vCPUs': [None, None, *[222] * 3] * 2,
                'OVM cpu affinity': [None, None, *['2'] * 3] * 2,
                'Total Cores': [2 * 456, None, 1, *[None] * 2] * 2,
                'Core Factor': [0.5, None, 0.5, *[None] * 2] * 2,  # default value
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'] * 2,
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'] * 2,
                'Version': [*[None] * 4, '1.2.3'] * 2,
                'Application': [None, None, None, 'weblogic', 'weblogic'] * 2,
                'Metric': [None, None, None, 'stasis', 'stasis'] * 2,
                'Environment Designation': ['nimbus', None, 'qonos', 'zimja', 'zimja'] * 2,
                'Tags': [
                    *[
                        'business_unit: bajoran',
                        None,
                        'business_unit: spatial',
                        None,
                        None,
                    ]
                    * 2,
                ],
            },
        )

    # Oracle Linux KVM sub capacity machines tests
    def test_hardware_oracle_linux_kvm_machine_infrastructure(self):
        """Hardwarware only - oracle linux kvm machine infrastructure."""
        kvm_machine, kvm_hosts = self.generate_oracle_linux_kvm_machine_infrastructure()
        for machine in [kvm_machine, *kvm_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Business Unit': ['bajoran, spatial', 'spatial'],
                'Physical Machine': ['sun.gamma', 'sun.gamma'],
                'Machine Model': ['julian', 'julian'],
                'Number of Sockets': [123, 123],
                'Number of Processors': [456, 456],
                'CPU Model': ['beverly', 'beverly'],
                'CPU Speed': [789, 789],
                'Cores per CPU': [2, 2],
                'Threads per Core': [3, 3],
                'Virtual Machine L1': [None, 'venus'],
                'Virtualization Technology': [None, Virtualization.OLKVM],
                'Operating System': ['oracle linux', 'discovery'],
                'Assigned Threads': [11, None],
                'OVM vCPUs': [None, 222],
                'OVM cpu affinity': [None, '2'],
                'Total Cores': [2 * 456, 1],
                'Core Factor': [0.5, 0.5],  # default value
                'Oracle Processors': [0, 15],
                'Oracle Standard Edition Processors': [1, 16],
                'Environment Designation': ['nimbus', 'qonos'],
                'Tags': ['business_unit: bajoran', 'business_unit: spatial'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_oracle_linux_kvm_with_non_multitenant_database(self):
        """Oracle linux kvm with two non-multitenant databases - one enterprise and one standard."""
        kvm_machine, _ = self.generate_oracle_linux_kvm_machine_infrastructure()
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            kvm_machine,
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(kvm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Database Instance', 'Database Instance'],
                'Business Unit': ['bajoran, spatial, xindus', 'spatial, xindus', 'xindus', 'xindus'],
                'Warnings': [*[None] * 2, ee_warning, None],
                'Physical Machine': ['sun.gamma'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['venus'] * 3],
                'Virtualization Technology': [None, *[Virtualization.OLKVM] * 3],
                'Operating System': ['oracle linux', *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 3],
                'OVM vCPUs': [None, 222, 222, 222],
                'OVM cpu affinity': [
                    None,
                    *['2'] * 3,
                ],  # TODO: kvm_configuration.cpu_affinity is a string in the model. Is that correct?
                'Total Cores': [2 * 456, 1, None, None],
                'Core Factor': [0.5, 0.5, None, None],  # default value
                'Product Type': [*[None] * 2, 'DB_SE', 'DB_EE'],
                'Instance Name': [*[None] * 2, 'kirk', 'kirk'],
                'Version': [*[None] * 2, '1.0.0', '1.0.0'],
                'Instance Reliability': [*[None] * 2, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [*[None] * 2, 'Yes', 'Yes'],
                'Advanced Security Used': [*[None] * 2, 'Yes', 'Yes'],
                'Application': [*[None] * 2, 'lcars', 'lcars'],
                'Metric': [*[None] * 2, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'qonos', 'altair', 'altair'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xindus',
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_oracle_linux_kvm_with_database_and_web_logic_server(self):
        """Oracle linux kvm with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        kvm_machine, _ = self.generate_oracle_linux_kvm_machine_infrastructure()
        self.generate_app_on_weblogic_server(kvm_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(kvm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2, *['Component'] * 2],
                'Business Unit': ['bajoran, spatial, xahea', 'spatial, xahea', 'xahea', 'xahea', None, None],
                'Physical Machine': [*['sun.gamma'] * 6],
                'Machine Model': [*['julian'] * 6],
                'Number of Sockets': [*[123] * 6],
                'Number of Processors': [*[456] * 6],
                'CPU Model': [*['beverly'] * 6],
                'CPU Speed': [*[789] * 6],
                'Cores per CPU': [*[2] * 6],
                'Threads per Core': [*[3] * 6],
                'Virtual Machine L1': [None, *['venus'] * 5],
                'Virtualization Technology': [None, *[Virtualization.OLKVM] * 5],
                'Operating System': ['oracle linux', *['discovery'] * 5],
                'Assigned Threads': [11, *[None] * 5],
                'OVM vCPUs': [None, *[222] * 5],
                'OVM cpu affinity': [None, *['2'] * 5],
                'Total Cores': [2 * 456, 1, *[None] * 4],
                'Core Factor': [0.5, 0.5, *[None] * 4],  # default value
                'Product Type': [*[None] * 2, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 4, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 2, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 2, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [*[None] * 2, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 2, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 2, 'Yes', 'Yes', None, None],
                'Application': [None, None, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [None, None, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'qonos', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, spatial, xahea', 'spatial, xahea', 'xahea', 'xahea'],
                'Physical Machine': [*['sun.gamma'] * 4],
                'Machine Model': [*['julian'] * 4],
                'Number of Sockets': [*[123] * 4],
                'Number of Processors': [*[456] * 4],
                'CPU Model': [*['beverly'] * 4],
                'CPU Speed': [*[789] * 4],
                'Cores per CPU': [*[2] * 4],
                'Threads per Core': [*[3] * 4],
                'Virtual Machine L1': [None, *['venus'] * 3],
                'Virtualization Technology': [None, *[Virtualization.OLKVM] * 3],
                'Operating System': ['oracle linux', *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 3],
                'OVM vCPUs': [None, *[222] * 3],
                'OVM cpu affinity': [None, *['2'] * 3],
                'Total Cores': [2 * 456, 1, *[None] * 2],
                'Core Factor': [0.5, 0.5, *[None] * 2],  # default value
                'Product Type': [*[None] * 2, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 2, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 2, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 2, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 2, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 2, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'qonos', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, spatial', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 4],
                'Machine Model': [*['julian'] * 4],
                'Number of Sockets': [*[123] * 4],
                'Number of Processors': [*[456] * 4],
                'CPU Model': [*['beverly'] * 4],
                'CPU Speed': [*[789] * 4],
                'Cores per CPU': [*[2] * 4],
                'Threads per Core': [*[3] * 4],
                'Virtual Machine L1': [None, *['venus'] * 3],
                'Virtualization Technology': [None, *[Virtualization.OLKVM] * 3],
                'Operating System': ['oracle linux', *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 3],
                'OVM vCPUs': [None, *[222] * 3],
                'OVM cpu affinity': [None, *['2'] * 3],
                'Total Cores': [2 * 456, 1, *[None] * 2],
                'Core Factor': [0.5, 0.5, *[None] * 2],  # default value
                'Product Type': [*[None] * 2, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 2, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    def test_oracle_linux_kvm_with_database_and_web_logic_server_on_physical_server(self):
        """Oracle linux kvm with multitenant database and web logic server with app on kvm host (physical server)."""
        kvm_machine, kvm_hosts = self.generate_oracle_linux_kvm_machine_infrastructure()
        self.generate_app_on_weblogic_server(kvm_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(kvm_hosts[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', *['Database Instance'] * 2, 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, spatial, xahea', 'xahea', 'xahea', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 6],
                'Machine Model': [*['julian'] * 6],
                'Number of Sockets': [*[123] * 6],
                'Number of Processors': [*[456] * 6],
                'CPU Model': [*['beverly'] * 6],
                'CPU Speed': [*[789] * 6],
                'Cores per CPU': [*[2] * 6],
                'Threads per Core': [*[3] * 6],
                'Virtual Machine L1': [*[None] * 3, *['venus'] * 3],
                'Virtualization Technology': [*[None] * 3, *[Virtualization.OLKVM] * 3],
                'Operating System': ['oracle linux', *[None] * 2, *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 5],
                'OVM vCPUs': [*[None] * 3, *[222] * 3],
                'OVM cpu affinity': [*[None] * 3, *['2'] * 3],
                'Total Cores': [2 * 456, None, None, 1, None, None],
                'Core Factor': [0.5, None, None, 0.5, None, None],  # default value
                'Product Type': [None, 'DB_EE', 'DB_EE', None, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 4, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human', *[None] * 3],
                'Version': [None, '9.9.9', '9.9.9', *[None] * 2, '1.2.3'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2, *[None] * 3],
                'Olap Used': [None, 'Yes*', 'Yes*', *[None] * 3],
                'Partitioning Used': [None, 'Yes', 'Yes', *[None] * 3],
                'Application': [None, 'lcars', 'lcars', None, 'weblogic', 'weblogic'],
                'Metric': [None, 'nup', 'nup', None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'tellar', 'tellar', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, xahea', 'xahea', 'xahea'],
                'Physical Machine': [*['sun.gamma'] * 3],
                'Machine Model': [*['julian'] * 3],
                'Number of Sockets': [*[123] * 3],
                'Number of Processors': [*[456] * 3],
                'CPU Model': [*['beverly'] * 3],
                'CPU Speed': [*[789] * 3],
                'Cores per CPU': [*[2] * 3],
                'Threads per Core': [*[3] * 3],
                'Operating System': ['oracle linux', None, None],
                'Assigned Threads': [11, None, None],
                'Total Cores': [2 * 456, None, None],
                'Core Factor': [0.5, None, None],  # default value
                'Product Type': [None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, *[db_instance._reliability] * 2],
                'Olap Used': [None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, 'Yes', 'Yes'],
                'Application': [None, 'lcars', 'lcars'],
                'Metric': [None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, spatial', 'spatial', None, None],
                'Physical Machine': [*['sun.gamma'] * 4],
                'Machine Model': [*['julian'] * 4],
                'Number of Sockets': [*[123] * 4],
                'Number of Processors': [*[456] * 4],
                'CPU Model': [*['beverly'] * 4],
                'CPU Speed': [*[789] * 4],
                'Cores per CPU': [*[2] * 4],
                'Threads per Core': [*[3] * 4],
                'Virtual Machine L1': [None, *['venus'] * 3],
                'Virtualization Technology': [None, *[Virtualization.OLKVM] * 3],
                'Operating System': ['oracle linux', *['discovery'] * 3],
                'Assigned Threads': [11, *[None] * 3],
                'OVM vCPUs': [None, *[222] * 3],
                'OVM cpu affinity': [None, *['2'] * 3],
                'Total Cores': [2 * 456, 1, None, None],
                'Core Factor': [0.5, 0.5, None, None],  # default value
                'Product Type': [*[None] * 2, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 2, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [*[None] * 2, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 2, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    # Ovm sparc (ldom) machines tests
    def test_hardware_ldom_machine_infrastructure(self):
        """Hardwarware only - ovm sparc (ldom) machine infrastructure."""
        ldom_machines, ldom_host = self.generate_ldom_machine_infrastructure()
        for ldom_machine in [*ldom_machines, ldom_host]:
            self.add_licensable_unit(ldom_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', *['Virtual Machine L1'] * 3],
                'Physical Machine': ['sun.lambda'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, 'sun.lambda', 'earth', 'moon'],
                'Virtualization Technology': [None, *[Virtualization.LDOM] * 3],
                'Operating System': ['defiant', 'defiant', 'pasteur earth', 'pasteur moon'],
                'Assigned Threads': [11, *[None] * 3],
                'LDOM Manager Version': ['1.0', *[None] * 3],
                'LDOM Max Cores': [9, 9, 10, 10],
                'OVM vCPUs': [None, 11, 12, 12],
                'Total Cores': [2 * 456, 9, 10, 10],
                'Core Factor': [0.5, 0.5, None, None],  # default value
                'Oracle Processors': [0, 48, 48, 48],
                'Oracle Standard Edition Processors': [1, 49, 49, 49],
                'Environment Designation': ['nimbus', 'nimbus', 'pahvos', 'pahvos'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: barrier',
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_ldom_with_database_and_web_logic_server(self):
        """Ovm sparc (ldom) with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        ldom_machines, _ = self.generate_ldom_machine_infrastructure()
        self.generate_app_on_weblogic_server(ldom_machines[0])
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(ldom_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Virtual Machine L1'] * 2,
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                    'Virtual Machine L1',
                ],
                'Physical Machine': ['sun.lambda'] * 8,
                'Machine Model': ['julian'] * 8,
                'Number of Sockets': [123] * 8,
                'Number of Processors': [456] * 8,
                'CPU Model': ['beverly'] * 8,
                'CPU Speed': [789] * 8,
                'Cores per CPU': [2] * 8,
                'Threads per Core': [3] * 8,
                'Virtual Machine L1': [None, 'sun.lambda', *['earth'] * 5, 'moon'],
                'Virtualization Technology': [
                    None,
                    Virtualization.LDOM,
                    Virtualization.LDOM,
                    *[None] * 4,
                    Virtualization.LDOM,
                ],
                'Operating System': ['defiant', 'defiant', 'pasteur earth', *[None] * 4, 'pasteur moon'],
                'Assigned Threads': [11, *[None] * 7],
                'LDOM Manager Version': ['1.0', *[None] * 7],
                'LDOM Max Cores': [9, 9, 10, *[None] * 4, 10],
                'OVM vCPUs': [None, 11, 12, *[None] * 4, 12],
                'Total Cores': [2 * 456, 9, 10, *[None] * 4, 10],
                'Core Factor': [0.5, 0.5, *[None] * 6],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST', None],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server', None],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human', *[None] * 3],
                'Version': [*[None] * 3, '9.9.9', '9.9.9', None, '1.2.3', None],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2, *[None] * 3],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*', *[None] * 3],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes', *[None] * 3],
                'Application': [*[None] * 3, 'lcars', 'lcars', 'weblogic', 'weblogic', None],
                'Metric': [*[None] * 3, 'nup', 'nup', 'stasis', 'stasis', None],
                'Environment Designation': [
                    'nimbus',
                    'nimbus',
                    'pahvos',
                    'tellar',
                    'tellar',
                    'zimja',
                    'zimja',
                    'pahvos',
                ],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                    'business_unit: barrier',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Physical Machine': ['sun.lambda'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['earth'] * 3],
                'Virtualization Technology': [None, Virtualization.LDOM, None, None],
                'Operating System': ['defiant', 'pasteur earth', None, None],
                'Assigned Threads': [11, *[None] * 3],
                'LDOM Manager Version': ['1.0', *[None] * 3],
                'LDOM Max Cores': [9, 10, None, None],
                'OVM vCPUs': [None, 12, None, None],
                'Total Cores': [2 * 456, 10, None, None],
                'Core Factor': [0.5, *[None] * 3],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'pahvos', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Physical Machine': ['sun.lambda'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['earth'] * 3],
                'Virtualization Technology': [None, Virtualization.LDOM, None, None],
                'Operating System': ['defiant', 'pasteur earth', None, None],
                'Assigned Threads': [11, *[None] * 3],
                'LDOM Manager Version': ['1.0', *[None] * 3],
                'LDOM Max Cores': [9, 10, None, None],
                'OVM vCPUs': [None, 12, None, None],
                'Total Cores': [2 * 456, 10, None, None],
                'Core Factor': [0.5, *[None] * 3],  # default value
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'pahvos', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    None,
                    None,
                ],
            },
        )

    # Solaris zone capped machines tests
    def test_hardware_solaris_zone_capped_machine_infrastructure(self):
        """Hardwarware only - solaris zone capped machine infrastructure."""
        solaris_zone_machines, solaris_zone_host = self.generate_solaris_zone_machine_infrastructure()
        for solaris_zone_machine in [*solaris_zone_machines, solaris_zone_host]:
            self.add_licensable_unit(solaris_zone_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', *['Virtual Machine L1'] * 3],
                'Business Unit': ['bajoran, klingon', 'bajoran', 'klingon', 'klingon'],
                'Internal Warnings': [None, capped_global_warning, None, None],
                'Physical Machine': ['sun.mu'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, 'global', 'celestial mars', 'celestial phobos'],
                'Virtualization Technology': [None, *[Virtualization.SOLARIS_ZONE] * 3],
                'Operating System': ['sunos', 'sunos', 'friendship mars', 'friendship phobos'],
                'Assigned Threads': [11, *[None] * 3],
                'Capped Cpus ncpu': [None, 444, 333, 333],
                'Total Cores': [2 * 456, 148.0, 111.0, 111.0],
                'Core Factor': [0.5, 0.5, 0.5, 0.5],  # default value
                'Oracle Processors': [0, 54, 54, 54],
                'Oracle Standard Edition Processors': [1, 55, 55, 55],
                'Environment Designation': ['nimbus', 'nimbus', 'pentraus', 'pentraus'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    'business_unit: klingon',
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_solaris_zone_capped_with_database_and_web_logic_server(self):
        """Solaris zone capped with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        solaris_zone_machines, _ = self.generate_solaris_zone_machine_infrastructure()
        self.generate_app_on_weblogic_server(solaris_zone_machines[0])
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(solaris_zone_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Virtual Machine L1'] * 2,
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                    'Virtual Machine L1',
                ],
                'Internal Warnings': [None, capped_global_warning, *[None] * 6],
                'Business Unit': [
                    'bajoran, klingon, xahea',
                    'bajoran',
                    'klingon, xahea',
                    'xahea',
                    'xahea',
                    None,
                    None,
                    'klingon',
                ],
                'Physical Machine': ['sun.mu'] * 8,
                'Machine Model': ['julian'] * 8,
                'Number of Sockets': [123] * 8,
                'Number of Processors': [456] * 8,
                'CPU Model': ['beverly'] * 8,
                'CPU Speed': [789] * 8,
                'Cores per CPU': [2] * 8,
                'Threads per Core': [3] * 8,
                'Virtual Machine L1': [None, 'global', *['celestial mars'] * 5, 'celestial phobos'],
                'Virtualization Technology': [
                    None,
                    *[Virtualization.SOLARIS_ZONE] * 2,
                    *[None] * 4,
                    Virtualization.SOLARIS_ZONE,
                ],
                'Operating System': ['sunos', 'sunos', 'friendship mars', *[None] * 4, 'friendship phobos'],
                'Assigned Threads': [11, *[None] * 7],
                'Capped Cpus ncpu': [None, 444, 333, *[None] * 4, 333],
                'Total Cores': [2 * 456, 148.0, 111, *[None] * 4, 111],
                'Core Factor': [*[0.5] * 3, *[None] * 4, 0.5],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST', None],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server', None],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human', *[None] * 3],
                'Version': [*[None] * 3, '9.9.9', '9.9.9', None, '1.2.3', None],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2, *[None] * 3],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*', *[None] * 3],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes', *[None] * 3],
                'Application': [*[None] * 3, 'lcars', 'lcars', 'weblogic', 'weblogic', None],
                'Metric': [*[None] * 3, 'nup', 'nup', 'stasis', 'stasis', None],
                'Environment Designation': [
                    'nimbus',
                    'nimbus',
                    'pentraus',
                    'tellar',
                    'tellar',
                    'zimja',
                    'zimja',
                    'pentraus',
                ],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                    'business_unit: klingon',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, klingon, xahea', 'klingon, xahea', 'xahea', 'xahea'],
                'Physical Machine': ['sun.mu'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['celestial mars'] * 3],
                'Virtualization Technology': [None, Virtualization.SOLARIS_ZONE, None, None],
                'Operating System': ['sunos', 'friendship mars', None, None],
                'Assigned Threads': [11, *[None] * 3],
                'Capped Cpus ncpu': [None, 333, None, None],
                'Total Cores': [2 * 456, 111.0, None, None],
                'Core Factor': [*[0.5] * 2, *[None] * 2],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'pentraus', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran, klingon', 'klingon', None, None],
                'Physical Machine': ['sun.mu'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['celestial mars'] * 3],
                'Virtualization Technology': [None, Virtualization.SOLARIS_ZONE, None, None],
                'Operating System': ['sunos', 'friendship mars', None, None],
                'Assigned Threads': [11, *[None] * 3],
                'Capped Cpus ncpu': [None, 333, None, None],
                'Total Cores': [2 * 456, 111.0, None, None],
                'Core Factor': [*[0.5] * 2, *[None] * 2],  # default value
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'pentraus', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    None,
                    None,
                ],
            },
        )

    # Solaris zone pset machines tests
    def test_hardware_solaris_zone_pset_machine_infrastructure(self):
        """Hardwarware only - solaris zone pset machine infrastructure."""
        solaris_zone_machines, solaris_zone_host = self.generate_solaris_zone_machine_infrastructure(pset=True)
        for solaris_zone_machine in [*solaris_zone_machines, solaris_zone_host]:
            self.add_licensable_unit(solaris_zone_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    'CPU Pool 2',
                    'Virtual Machine L1',
                    'CPU Pool 2',
                    'Virtual Machine L1',
                ],
                'Business Unit': ['bajoran, klingon', 'bajoran', 'klingon', 'klingon', 'klingon', 'klingon'],
                'Internal Warnings': [None, capped_global_warning, *[None] * 4],
                'Physical Machine': ['sun.mu'] * 6,
                'Machine Model': ['julian'] * 6,
                'Number of Sockets': [123] * 6,
                'Number of Processors': [456] * 6,
                'CPU Model': ['beverly'] * 6,
                'CPU Speed': [789] * 6,
                'Cores per CPU': [2] * 6,
                'Threads per Core': [3] * 6,
                'CPU Pool': [None, None, *['celestial pool mars'] * 2, *['celestial pool phobos'] * 2],
                'Active CPUs in Pool': [None, None, 3, 3, 3, 3],
                'Virtual Machine L1': [None, 'global', None, 'celestial mars', None, 'celestial phobos'],
                'Virtualization Technology': [
                    None,
                    Virtualization.SOLARIS_ZONE,
                    None,
                    Virtualization.SOLARIS_ZONE,
                    None,
                    Virtualization.SOLARIS_ZONE,
                ],
                'Operating System': ['sunos', 'sunos', None, 'friendship mars', None, 'friendship phobos'],
                'Assigned Threads': [11, None, None, 3, None, 3],
                'Capped Cpus ncpu': [None, 444, None, 22, None, 22],
                'Total Cores': [912, 148.0, None, 7.333333333333333, None, 7.333333333333333],
                'Core Factor': [0.5, 0.5, None, 0.5, None, 0.5],  # default value
                'Oracle Processors': [0, 54, 57, 54, 57, 54],
                'Oracle Standard Edition Processors': [1, 55, 58, 55, 58, 55],
                'Environment Designation': ['nimbus', 'nimbus', *[None, 'pentraus'] * 2],
                'Tags': ['business_unit: bajoran', 'business_unit: bajoran', *[None, 'business_unit: klingon'] * 2],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_solaris_zone_pset_with_database_and_web_logic_server(self):
        """Solaris zone pset with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        solaris_zone_machines, host = self.generate_solaris_zone_machine_infrastructure(pset=True)
        self.generate_app_on_weblogic_server(host)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(solaris_zone_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Component'] * 2,
                    'CPU Pool 2',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    'CPU Pool 2',
                    'Virtual Machine L1',
                ],
                'Business Unit': [
                    'bajoran, klingon, xahea',
                    'bajoran',
                    None,
                    None,
                    'klingon, xahea',
                    'klingon, xahea',
                    'xahea',
                    'xahea',
                    'klingon',
                    'klingon',
                ],
                'Internal Warnings': [None, capped_global_warning, *[None] * 8],
                'Physical Machine': ['sun.mu'] * 10,
                'Machine Model': ['julian'] * 10,
                'Number of Sockets': [123] * 10,
                'Number of Processors': [456] * 10,
                'CPU Model': ['beverly'] * 10,
                'CPU Speed': [789] * 10,
                'Cores per CPU': [2] * 10,
                'Threads per Core': [3] * 10,
                'CPU Pool': [*[None] * 4, *['celestial pool mars'] * 4, *['celestial pool phobos'] * 2],
                'Active CPUs in Pool': [*[None] * 4, 3, *[3] * 3, 3, 3],
                'Virtual Machine L1': [None, *['global'] * 3, None, *['celestial mars'] * 3, None, 'celestial phobos'],
                'Virtualization Technology': [
                    None,
                    Virtualization.SOLARIS_ZONE,
                    *[None] * 3,
                    Virtualization.SOLARIS_ZONE,
                    *[None] * 3,
                    Virtualization.SOLARIS_ZONE,
                ],
                'Operating System': [*['sunos'] * 2, *[None] * 3, 'friendship mars', *[None] * 3, 'friendship phobos'],
                'Assigned Threads': [11, *[None] * 4, 3, *[None] * 3, 3],
                'Capped Cpus ncpu': [None, 444, *[None] * 3, 22, *[None] * 3, 22],
                'Total Cores': [2 * 456, 148.0, *[None] * 3, 7.333333333333333, *[None] * 3, 7.333333333333333],
                'Core Factor': [0.5, 0.5, *[None] * 3, 0.5, *[None] * 3, 0.5],  # default value
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST', None, None, 'DB_EE', 'DB_EE', None, None],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server', *[None] * 6],
                'Instance Name': [*[None] * 6, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 3, '1.2.3', None, None, *['9.9.9'] * 2, None, None],
                'Instance Reliability': [*[None] * 6, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 6, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 6, 'Yes', 'Yes', None, None],
                'Application': [None, None, 'weblogic', 'weblogic', None, None, 'lcars', 'lcars', None, None],
                'Metric': [None, None, 'stasis', 'stasis', None, None, 'nup', 'nup', None, None],
                'Environment Designation': [
                    'nimbus',
                    'nimbus',
                    'zimja',
                    'zimja',
                    None,
                    'pentraus',
                    'tellar',
                    'tellar',
                    None,
                    'pentraus',
                ],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    *[None] * 3,
                    'business_unit: klingon',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    'business_unit: klingon',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'CPU Pool 2', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Business Unit': ['bajoran, klingon, xahea', 'klingon, xahea', 'klingon, xahea', 'xahea', 'xahea'],
                'Physical Machine': ['sun.mu'] * 5,
                'Machine Model': ['julian'] * 5,
                'Number of Sockets': [123] * 5,
                'Number of Processors': [456] * 5,
                'CPU Model': ['beverly'] * 5,
                'CPU Speed': [789] * 5,
                'Cores per CPU': [2] * 5,
                'Threads per Core': [3] * 5,
                'CPU Pool': [None, *['celestial pool mars'] * 4],
                'Active CPUs in Pool': [None, 3, *[3] * 3],
                'Virtual Machine L1': [None, None, *['celestial mars'] * 3],
                'Virtualization Technology': [None, None, Virtualization.SOLARIS_ZONE, None, None],
                'Operating System': ['sunos', None, 'friendship mars', None, None],
                'Assigned Threads': [11, None, 3, None, None],
                'Capped Cpus ncpu': [None, None, 22, None, None],
                'Total Cores': [2 * 456, None, 7.333333333333333, None, None],
                'Core Factor': [0.5, None, 0.5, None, None],  # default value
                'Product Type': [*[None] * 3, *['DB_EE'] * 2],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 3, *['9.9.9'] * 2],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': ['nimbus', None, 'pentraus', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    'business_unit: klingon',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Business Unit': ['bajoran', 'bajoran', None, None],
                'Physical Machine': ['sun.mu'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['global'] * 3],
                'Virtualization Technology': [None, Virtualization.SOLARIS_ZONE, None, None],
                'Operating System': [*['sunos'] * 2, None, None],
                'Assigned Threads': [11, *[None] * 3],
                'Capped Cpus ncpu': [None, 444, None, None],
                'Total Cores': [2 * 456, 148.0, None, None],
                'Core Factor': [0.5, 0.5, None, None],  # default value
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'nimbus', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    *[None] * 2,
                ],
            },
        )

    # Solaris zone machine on ldom machine test
    def test_solaris_zone_on_ldom_machine_infrastructure(self):
        """Solaris zone machine on ovm sparc (ldom) machine."""
        ldom_machines, _ = self.generate_ldom_machine_infrastructure()
        self.generate_solaris_zone_machine_infrastructure(host_machine=ldom_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        sparc_machine_warning = ReportWarning.LDOM
        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Virtual Machine L1'] * 2,
                    *['Virtual Machine L2'] * 3,
                    'Virtual Machine L1',
                ],
                'Business Unit': [
                    'bajoran, barrier, klingon',
                    'bajoran',
                    'barrier, klingon',
                    'barrier',
                    'klingon',
                    'klingon',
                    'barrier',
                ],
                'Internal Warnings': [sparc_machine_warning, None, None, capped_global_warning, None, None, None],
                'Physical Machine': ['sun.lambda'] * 7,
                'Machine Model': ['julian'] * 7,
                'Number of Sockets': [123] * 7,
                'Number of Processors': [456] * 7,
                'CPU Model': ['beverly'] * 7,
                'CPU Speed': [789] * 7,
                'Cores per CPU': [2] * 7,
                'Threads per Core': [3] * 7,
                'Virtual Machine L1': [None, 'sun.lambda', *['earth'] * 4, 'moon'],
                'Virtual Machine L2': [*[None] * 3, 'global', 'celestial mars', 'celestial phobos', None],
                'Virtualization Technology': [
                    None,
                    Virtualization.LDOM,
                    Virtualization.LDOM,
                    *[Virtualization.SOLARIS_ZONE] * 3,
                    Virtualization.LDOM,
                ],
                'Operating System': [
                    'defiant',
                    'defiant',
                    'pasteur sunos',
                    'pasteur sunos',
                    'friendship mars',
                    'friendship phobos',
                    'pasteur moon',
                ],
                'Assigned Threads': [11, *[None] * 6],
                'Capped Cpus ncpu': [*[None] * 3, 444, 333, 333, None],
                'LDOM Manager Version': ['1.0', *[None] * 6],
                'LDOM Max Cores': [9, 9, 10, *[None] * 3, 10],
                'OVM vCPUs': [None, 11, 12, *[None] * 3, 12],
                'Total Cores': [2 * 456, 9, 10, 148.0, 111.0, 111.0, 10],
                'Core Factor': [0.5, 0.5, None, 0.5, 0.5, 0.5, None],  # default value
                'Environment Designation': ['nimbus', 'nimbus', 'pahvos', 'pahvos', 'pentraus', 'pentraus', 'pahvos'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: barrier',
                    'business_unit: klingon',
                    'business_unit: klingon',
                    'business_unit: barrier',
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_solaris_zone_on_ldom_machine_infrastructure_with_db_instance(self):
        """Database instance on solaris zone machine on ovm sparc (ldom) machine."""
        ldom_machines, _ = self.generate_ldom_machine_infrastructure()
        self.generate_solaris_zone_machine_infrastructure(host_machine=ldom_machines[0])
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(ldom_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        sparc_machine_warning = ReportWarning.LDOM
        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Virtual Machine L1'] * 2,
                    'Virtual Machine L2',
                    'Database Instance',
                    *['Virtual Machine L2'] * 2,
                    'Virtual Machine L1',
                ],
                'Business Unit': [
                    'bajoran, barrier, klingon, xindus',
                    'bajoran',
                    'barrier, klingon, xindus',
                    'barrier, xindus',
                    'xindus',
                    'klingon',
                    'klingon',
                    'barrier',
                ],
                'Internal Warnings': [sparc_machine_warning, None, None, capped_global_warning, *[None] * 4],
                'Physical Machine': ['sun.lambda'] * 8,
                'Machine Model': ['julian'] * 8,
                'Number of Sockets': [123] * 8,
                'Number of Processors': [456] * 8,
                'CPU Model': ['beverly'] * 8,
                'CPU Speed': [789] * 8,
                'Cores per CPU': [2] * 8,
                'Threads per Core': [3] * 8,
                'Virtual Machine L1': [None, 'sun.lambda', *['earth'] * 5, 'moon'],
                'Virtual Machine L2': [*[None] * 3, *['global'] * 2, 'celestial mars', 'celestial phobos', None],
                'Virtualization Technology': [
                    None,
                    Virtualization.LDOM,
                    Virtualization.LDOM,
                    Virtualization.SOLARIS_ZONE,
                    None,
                    Virtualization.SOLARIS_ZONE,
                    Virtualization.SOLARIS_ZONE,
                    Virtualization.LDOM,
                ],
                'Operating System': [
                    'defiant',
                    'defiant',
                    'pasteur sunos',
                    'pasteur sunos',
                    None,
                    'friendship mars',
                    'friendship phobos',
                    'pasteur moon',
                ],
                'Assigned Threads': [11, *[None] * 7],
                'Capped Cpus ncpu': [*[None] * 3, 444, None, 333, 333, None],
                'LDOM Manager Version': ['1.0', *[None] * 7],
                'LDOM Max Cores': [9, 9, 10, *[None] * 4, 10],
                'OVM vCPUs': [None, 11, 12, *[None] * 4, 12],
                'Total Cores': [2 * 456, 9, 10, 148.0, None, 111.0, 111.0, 10],
                'Core Factor': [0.5, 0.5, None, 0.5, None, 0.5, 0.5, None],  # default value
                'Product Type': [*[None] * 4, 'DB_EE', *[None] * 3],
                'Instance Name': [*[None] * 4, 'kirk', *[None] * 3],
                'Application': [*[None] * 4, 'lcars', *[None] * 3],
                'Instance Reliability': [*[None] * 4, db_instance._reliability, *[None] * 3],
                'Version': [*[None] * 4, '1.0.0', *[None] * 3],
                'Advanced Security Used': [*[None] * 4, 'Yes', *[None] * 3],
                'Diagnostics Pack Used': [*[None] * 4, 'Yes', *[None] * 3],
                'Metric': [*[None] * 4, 'nup', *[None] * 3],
                'Environment Designation': [
                    'nimbus',
                    'nimbus',
                    'pahvos',
                    'pahvos',
                    'altair',
                    'pentraus',
                    'pentraus',
                    'pahvos',
                ],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: barrier',
                    'business_unit: xindus',
                    'business_unit: klingon',
                    'business_unit: klingon',
                    'business_unit: barrier',
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', 'Virtual Machine L2', 'Database Instance'],
                'Business Unit': ['bajoran, barrier, xindus', 'barrier, xindus', 'barrier, xindus', 'xindus'],
                'Internal Warnings': [sparc_machine_warning, None, capped_global_warning, None],
                'Physical Machine': ['sun.lambda'] * 4,
                'Machine Model': ['julian'] * 4,
                'Number of Sockets': [123] * 4,
                'Number of Processors': [456] * 4,
                'CPU Model': ['beverly'] * 4,
                'CPU Speed': [789] * 4,
                'Cores per CPU': [2] * 4,
                'Threads per Core': [3] * 4,
                'Virtual Machine L1': [None, *['earth'] * 3],
                'Virtual Machine L2': [None, None, *['global'] * 2],
                'Virtualization Technology': [None, Virtualization.LDOM, Virtualization.SOLARIS_ZONE, None],
                'Operating System': ['defiant', 'pasteur sunos', 'pasteur sunos', None],
                'Assigned Threads': [11, *[None] * 3],
                'Capped Cpus ncpu': [None, None, 444, None],
                'LDOM Manager Version': ['1.0', *[None] * 3],
                'LDOM Max Cores': [9, 10, None, None],
                'OVM vCPUs': [None, 12, None, None],
                'Total Cores': [2 * 456, 10, 148.0, None],
                'Core Factor': [0.5, None, 0.5, None],  # default value
                'Product Type': [*[None] * 3, 'DB_EE'],
                'Instance Name': [*[None] * 3, 'kirk'],
                'Instance Reliability': [*[None] * 3, db_instance._reliability],
                'Version': [*[None] * 3, '1.0.0'],
                'Advanced Security Used': [*[None] * 3, 'Yes'],
                'Diagnostics Pack Used': [*[None] * 3, 'Yes'],
                'Application': [*[None] * 3, 'lcars'],
                'Metric': [*[None] * 3, 'nup'],
                'Environment Designation': ['nimbus', 'pahvos', 'pahvos', 'altair'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: barrier',
                    'business_unit: barrier',
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual([], middleware_sheet['data'])

    # test solaris zone and ldom on the same host machine
    def test_solaris_zone_and_ldom_machines_infrastructures_on_the_same_host(self):
        """Solaris zone machine and ldom machine on the same host machine."""
        _, ldom_host = self.generate_ldom_machine_infrastructure()
        self.generate_solaris_zone_machine_infrastructure(host_machine=ldom_host)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        sparc_machine_warning = ReportWarning.LDOM
        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Virtual Machine L2'] * 3,
                    'Virtual Machine L1',
                    'Virtual Machine L1',
                ],
                'Business Unit': [
                    'bajoran, barrier, klingon',
                    'bajoran, klingon',
                    'bajoran',
                    'klingon',
                    'klingon',
                    'barrier',
                    'barrier',
                ],
                'Internal Warnings': [sparc_machine_warning, None, capped_global_warning, *[None] * 4],
                'Physical Machine': ['sun.lambda'] * 7,
                'Machine Model': ['julian'] * 7,
                'Number of Sockets': [123] * 7,
                'Number of Processors': [456] * 7,
                'CPU Model': ['beverly'] * 7,
                'CPU Speed': [789] * 7,
                'Cores per CPU': [2] * 7,
                'Threads per Core': [3] * 7,
                'Virtual Machine L1': [None, *['sun.lambda'] * 4, 'earth', 'moon'],
                'Virtual Machine L2': [None, None, 'global', 'celestial mars', 'celestial phobos', None, None],
                'Virtualization Technology': [
                    None,
                    Virtualization.LDOM,
                    *[Virtualization.SOLARIS_ZONE] * 3,
                    Virtualization.LDOM,
                    Virtualization.LDOM,
                ],
                'Operating System': [
                    'defiant sunos',
                    'defiant sunos',
                    'defiant sunos',
                    'friendship mars',
                    'friendship phobos',
                    'pasteur earth',
                    'pasteur moon',
                ],
                'Assigned Threads': [11, *[None] * 6],
                'Capped Cpus ncpu': [None, None, 444, 333, 333, None, None],
                'LDOM Manager Version': ['1.0', *[None] * 6],
                'LDOM Max Cores': [9, 9, *[None] * 3, 10, 10],
                'OVM vCPUs': [None, 11, *[None] * 3, 12, 12],
                'Total Cores': [2 * 456, 9, 148.0, 111.0, 111.0, 10, 10],
                'Core Factor': [0.5, 0.5, 0.5, 0.5, 0.5, None, None],  # default value
                'Environment Designation': ['nimbus', 'nimbus', 'nimbus', 'pentraus', 'pentraus', 'pahvos', 'pahvos'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    'business_unit: klingon',
                    'business_unit: barrier',
                    'business_unit: barrier',
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    # test solaris zone and ldom on the same host machine with solaris zone on ldom machine
    def test_solaris_zone_and_ldom_machines_infrastructures_combinations_on_the_same_host(self):
        """Solaris zone machine and ldom machine on the same host machine with solaris zone on ldom machine."""
        ldom_machines, ldom_host = self.generate_ldom_machine_infrastructure()
        self.generate_solaris_zone_machine_infrastructure(host_machine=ldom_host)
        self.generate_solaris_zone_machine_infrastructure(host_machine=ldom_machines[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        sparc_machine_warning = ReportWarning.LDOM
        capped_global_warning = ReportWarning.GLOBAL_ZONE_CAPPING

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Physical Machine',
                    *['Virtual Machine L1', *['Virtual Machine L2'] * 3] * 2,
                    'Virtual Machine L1',
                ],
                'Internal Warnings': [
                    sparc_machine_warning,
                    None,
                    capped_global_warning,
                    *[None] * 3,
                    capped_global_warning,
                    *[None] * 3,
                ],
                'Business Unit': [
                    'bajoran, barrier, klingon',
                    'bajoran, klingon',
                    'bajoran',
                    'klingon',
                    'klingon',
                    'barrier, klingon',
                    'barrier',
                    'klingon',
                    'klingon',
                    'barrier',
                ],
                'Physical Machine': ['sun.lambda'] * 10,
                'Machine Model': ['julian'] * 10,
                'Number of Sockets': [123] * 10,
                'Number of Processors': [456] * 10,
                'CPU Model': ['beverly'] * 10,
                'CPU Speed': [789] * 10,
                'Cores per CPU': [2] * 10,
                'Threads per Core': [3] * 10,
                'Virtual Machine L1': [None, *['sun.lambda'] * 4, *['earth'] * 4, 'moon'],
                'Virtual Machine L2': [None, *[None, 'global', 'celestial mars', 'celestial phobos'] * 2, None],
                'Virtualization Technology': [
                    None,
                    *[Virtualization.LDOM, *[Virtualization.SOLARIS_ZONE] * 3] * 2,
                    Virtualization.LDOM,
                ],
                'Operating System': [
                    'defiant sunos',
                    'defiant sunos',
                    'defiant sunos',
                    'friendship mars',
                    'friendship phobos',
                    'pasteur sunos',
                    'pasteur sunos',
                    'friendship mars',
                    'friendship phobos',
                    'pasteur moon',
                ],
                'Assigned Threads': [11, *[None] * 9],
                'Capped Cpus ncpu': [None, *[None, 444, 333, 333] * 2, None],
                'LDOM Manager Version': ['1.0', *[None] * 9],
                'LDOM Max Cores': [9, 9, *[None] * 3, 10, *[None] * 3, 10],
                'OVM vCPUs': [None, 11, *[None] * 3, 12, *[None] * 3, 12],
                'Total Cores': [2 * 456, 9, 148.0, 111.0, 111.0, 10, 148.0, 111.0, 111.0, 10],
                'Core Factor': [*[0.5] * 5, None, *[0.5] * 3, None],  # default value
                'Environment Designation': [
                    'nimbus',
                    'nimbus',
                    'nimbus',
                    'pentraus',
                    'pentraus',
                    'pahvos',
                    'pahvos',
                    'pentraus',
                    'pentraus',
                    'pahvos',
                ],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: klingon',
                    'business_unit: klingon',
                    'business_unit: barrier',
                    'business_unit: barrier',
                    'business_unit: klingon',
                    'business_unit: klingon',
                    'business_unit: barrier',
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    # VMware non vcenter machines tests
    def test_hardware_vmware_machine_infrastructure(self):
        """Hardwarware only - vmware non vcenter standalone machine infrastructure without datacenter."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure()
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Physical Machine': ['sun.zeta', 'sun'],
                'Machine Model': ['julian', None],
                'Number of Sockets': [123, None],
                'Number of Processors': [456, None],
                'CPU Model': ['beverly', None],
                'CPU Speed': [789, None],
                'Cores per CPU': [2, None],
                'Threads per Core': [3, None],
                'Virtual Machine L1': [None, 'jupiter'],
                'Virtualization Technology': [None, Virtualization.VMWARE],
                'Operating System': ['vmware esxi', 'galileo'],
                'Total Cores': [2 * 456, None],
                'Core Factor': [0.5, None],  # default value
                'Oracle Processors': [0, None],
                'Oracle Standard Edition Processors': [1, None],
                'Environment Designation': ['nimbus', 'pyris'],
                'Tags': ['business_unit: bajoran', 'business_unit: expanse'],
                'Business Unit': ['bajoran, expanse', 'expanse'],
                'Server Manufacturer': ['julian', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_hardware_vmware_machine_infrastructure_with_vmware_host(self):
        """Hardwarware only - vmware non vcenter standalone machine infrastructure without datacenter."""
        self.generate_vmware_machine_infrastructure(is_host_vmware=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Physical Machine': ['sun.zeta', 'sun'],
                'Machine Model': ['vmware virtual platform', None],
                'Number of Sockets': [0, None],
                'Number of Processors': [0, None],
                'Cores per CPU': [0, None],
                'Threads per Core': [0, None],
                'Virtual Machine L1': [None, 'jupiter'],
                'Virtualization Technology': [None, Virtualization.VMWARE],
                'Operating System': ['vmware esxi', 'galileo'],
                'Environment Designation': ['nimbus', 'pyris'],
                'Tags': ['business_unit: bajoran', 'business_unit: expanse'],
                'Business Unit': ['bajoran, expanse', 'expanse'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_vmware_with_database_and_web_logic_server(self):
        """VMware non vcenter with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        vmware_machine, _ = self.generate_vmware_machine_infrastructure()
        self.generate_app_on_weblogic_server(vmware_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(vmware_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2, *['Component'] * 2],
                'Physical Machine': ['sun.zeta', *['sun'] * 5],
                'Machine Model': ['julian', *[None] * 5],
                'Number of Sockets': [123, *[None] * 5],
                'Number of Processors': [456, *[None] * 5],
                'CPU Model': ['beverly', *[None] * 5],
                'CPU Speed': [789, *[None] * 5],
                'Cores per CPU': [2, *[None] * 5],
                'Threads per Core': [3, *[None] * 5],
                'Virtual Machine L1': [None, *['jupiter'] * 5],
                'Virtualization Technology': [None, *[Virtualization.VMWARE] * 5],
                'Operating System': ['vmware esxi', *['galileo'] * 5],
                'Total Cores': [2 * 456, *[None] * 5],
                'Core Factor': [0.5, *[None] * 5],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 4, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [None, None, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [None, None, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [None, None, 'Yes', 'Yes', None, None],
                'Application': [None, None, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [None, None, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'pyris', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
                'Business Unit': ['bajoran, expanse, xahea', 'expanse, xahea', 'xahea', 'xahea', None, None],
                'Server Manufacturer': ['julian', *[None] * 5],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Physical Machine': ['sun.zeta', *['sun'] * 3],
                'Machine Model': ['julian', *[None] * 3],
                'Number of Sockets': [123, *[None] * 3],
                'Number of Processors': [456, *[None] * 3],
                'CPU Model': ['beverly', *[None] * 3],
                'CPU Speed': [789, *[None] * 3],
                'Cores per CPU': [2, *[None] * 3],
                'Threads per Core': [3, *[None] * 3],
                'Virtual Machine L1': [None, *['jupiter'] * 3],
                'Virtualization Technology': [None, *[Virtualization.VMWARE] * 3],
                'Operating System': ['vmware esxi', *['galileo'] * 3],
                'Total Cores': [2 * 456, *[None] * 3],
                'Core Factor': [0.5, *[None] * 3],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'pyris', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
                'Business Unit': ['bajoran, expanse, xahea', 'expanse, xahea', 'xahea', 'xahea'],
                'Server Manufacturer': ['julian', None, None, None],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Physical Machine': ['sun.zeta', *['sun'] * 3],
                'Machine Model': ['julian', *[None] * 3],
                'Number of Sockets': [123, *[None] * 3],
                'Number of Processors': [456, *[None] * 3],
                'CPU Model': ['beverly', *[None] * 3],
                'CPU Speed': [789, *[None] * 3],
                'Cores per CPU': [2, *[None] * 3],
                'Threads per Core': [3, *[None] * 3],
                'Virtual Machine L1': [None, *['jupiter'] * 3],
                'Virtualization Technology': [None, *[Virtualization.VMWARE] * 3],
                'Operating System': ['vmware esxi', *['galileo'] * 3],
                'Total Cores': [2 * 456, *[None] * 3],
                'Core Factor': [0.5, *[None] * 3],  # default value
                'Product Type': [None, None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, None, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 3, '1.2.3'],
                'Application': [None, None, 'weblogic', 'weblogic'],
                'Metric': [None, None, 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'pyris', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    None,
                    None,
                ],
                'Business Unit': ['bajoran, expanse', 'expanse', None, None],
                'Server Manufacturer': ['julian', None, None, None],
            },
        )

    def test_vmware_with_database_and_web_logic_server_on_host(self):
        """VMware non vcenter with multitenant database on vmware machine and web logic server with app on the host machine."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure()
        self.generate_app_on_weblogic_server(vmware_hosts[0])
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(vmware_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', *['Component'] * 2, 'Virtual Machine L1', *['Database Instance'] * 2],
                'Physical Machine': [*['sun.zeta'] * 3, *['sun'] * 3],
                'Machine Model': [*['julian'] * 3, *[None] * 3],
                'Number of Sockets': [*[123] * 3, *[None] * 3],
                'Number of Processors': [*[456] * 3, *[None] * 3],
                'CPU Model': [*['beverly'] * 3, *[None] * 3],
                'CPU Speed': [*[789] * 3, *[None] * 3],
                'Cores per CPU': [*[2] * 3, *[None] * 3],
                'Threads per Core': [*[3] * 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 3, *['jupiter'] * 3],
                'Virtualization Technology': [*[None] * 3, *[Virtualization.VMWARE] * 3],
                'Operating System': ['vmware esxi', None, None, *['galileo'] * 3],
                'Total Cores': [2 * 456, *[None] * 5],
                'Core Factor': [0.5, *[None] * 5],  # default value
                'Product Type': [None, 'SOA_RU', 'WBL_ST', None, 'DB_EE', 'DB_EE'],
                'Component': [None, 'weblogic server clustering', 'weblogic server', *[None] * 3],
                'Instance Name': [*[None] * 4, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '1.2.3', None, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 4, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 4, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 4, 'Yes', 'Yes'],
                'Application': [None, 'weblogic', 'weblogic', None, 'lcars', 'lcars'],
                'Metric': ['stasis', 'stasis', 'stasis', None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'zimja', 'zimja', 'pyris', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    None,
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
                'Business Unit': ['bajoran, expanse, xahea', None, None, 'expanse, xahea', 'xahea', 'xahea'],
                'Server Manufacturer': ['julian', 'julian', 'julian', None, None, None],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1', *['Database Instance'] * 2],
                'Physical Machine': ['sun.zeta', *['sun'] * 3],
                'Machine Model': ['julian', *[None] * 3],
                'Number of Sockets': [123, *[None] * 3],
                'Number of Processors': [456, *[None] * 3],
                'CPU Model': ['beverly', *[None] * 3],
                'CPU Speed': [789, *[None] * 3],
                'Cores per CPU': [2, *[None] * 3],
                'Threads per Core': [3, *[None] * 3],
                'Virtual Machine L1': [None, *['jupiter'] * 3],
                'Virtualization Technology': [None, *[Virtualization.VMWARE] * 3],
                'Operating System': ['vmware esxi', *['galileo'] * 3],
                'Total Cores': [2 * 456, *[None] * 3],
                'Core Factor': [0.5, *[None] * 3],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': ['stasis', None, 'nup', 'nup'],
                'Environment Designation': ['nimbus', 'pyris', 'tellar', 'tellar'],
                'Tags': [
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
                'Business Unit': ['bajoran, expanse, xahea', 'expanse, xahea', 'xahea', 'xahea'],
                'Server Manufacturer': ['julian', None, None, None],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Physical Machine', *['Component'] * 2],
                'Physical Machine': [*['sun.zeta'] * 3],
                'Machine Model': [*['julian'] * 3],
                'Number of Sockets': [*[123] * 3],
                'Number of Processors': [*[456] * 3],
                'CPU Model': [*['beverly'] * 3],
                'CPU Speed': [*[789] * 3],
                'Cores per CPU': [*[2] * 3],
                'Threads per Core': [*[3] * 3],
                'Operating System': ['vmware esxi', None, None],
                'Total Cores': [2 * 456, *[None] * 2],
                'Core Factor': [0.5, *[None] * 2],  # default value
                'Product Type': [None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, 'weblogic server clustering', 'weblogic server'],
                'Version': [None, None, '1.2.3'],
                'Application': [None, 'weblogic', 'weblogic'],
                'Metric': ['stasis', 'stasis', 'stasis'],
                'Environment Designation': ['nimbus', 'zimja', 'zimja'],
                'Tags': [
                    'business_unit: bajoran',
                    None,
                    None,
                ],
                'Business Unit': ['bajoran', None, None],
                'Server Manufacturer': ['julian', 'julian', 'julian'],
            },
        )

    def test_multiple_vmware_vcenter_infrastructures_with_datacenters(self):
        """Multiple separate vmware vcenter infrastructures with datacenters.

        Both infrastructure have their own vcenter therefore even though datacenters names are the same,
        datacenters should be considered as separate.

        """
        self.generate_vmware_machine_infrastructure(vcenter=True, datacenters_names=['stars'])
        self.generate_vmware_machine_infrastructure(vcenter=True, datacenters_names=['stars'])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['vCenter', 'Datacenter', 'Physical Machine', 'Virtual Machine L1'] * 2,
                'Source': [None, 'star_trek.xml', None, None] * 2,
                'vCenter': ['neptune'] * 8,
                'vCenter Version': ['5.1'] * 8,
                'Datacenter': [None, *['stars'] * 3] * 2,
                'Physical Machine': [None, None, 'sun.zeta', 'sun'] * 2,
                'Machine Model': [None, None, 'julian', None] * 2,
                'Number of Sockets': [None, None, 123, None] * 2,
                'Number of Processors': [None, None, 456, None] * 2,
                'CPU Model': [None, None, 'beverly', None] * 2,
                'CPU Speed': [None, None, 789, None] * 2,
                'Cores per CPU': [None, None, 2, None] * 2,
                'Threads per Core': [None, None, 3, None] * 2,
                'Virtual Machine L1': [None, None, None, 'jupiter'] * 2,
                'Virtualization Technology': [None, None, None, Virtualization.VMWARE] * 2,
                'Operating System': [None, None, 'vmware esxi', 'galileo'] * 2,
                'Total Cores': [None, None, 912, None] * 2,
                'Core Factor': [None, None, 0.5, None] * 2,
                'Environment Designation': [None, None, 'nimbus', 'pyris'] * 2,
                'Tags': [None, None, 'business_unit: bajoran', 'business_unit: expanse'] * 2,
                'Business Unit': [
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                ],
                'Server Manufacturer': [None, None, 'julian', None] * 2,
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_multiple_vmware_infrastructures_with_datacenters(self):
        """Multiple separate vmware infrastructures with datacenters.

        Since vcenter is not present, infrastructures with the same datacenter name should be
        considered a part of the same datacenter.

        """
        self.generate_vmware_machine_infrastructure(datacenters_names=['stars'])
        self.generate_vmware_machine_infrastructure(datacenters_names=['stars'])
        self.generate_vmware_machine_infrastructure(datacenters_names=['planets'])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Datacenter',
                    *['Physical Machine', 'Virtual Machine L1'] * 2,
                    'Datacenter',
                    'Physical Machine',
                    'Virtual Machine L1',
                ],
                'Source': ['star_trek.xml', *[None] * 4, 'star_trek.xml', None, None],
                'Datacenter': [*['stars'] * 5, *['planets'] * 3],
                'Physical Machine': [None, 'sun.zeta', 'sun', 'sun.zeta', 'sun', None, 'sun.zeta', 'sun'],
                'Machine Model': [*[None, 'julian'] * 2, None, None, 'julian', None],
                'Number of Sockets': [*[None, 123] * 2, None, None, 123, None],
                'Number of Processors': [*[None, 456] * 2, None, None, 456, None],
                'CPU Model': [*[None, 'beverly'] * 2, None, None, 'beverly', None],
                'CPU Speed': [*[None, 789] * 2, None, None, 789, None],
                'Cores per CPU': [*[None, 2] * 2, None, None, 2, None],
                'Threads per Core': [*[None, 3] * 2, None, None, 3, None],
                'Virtual Machine L1': [None, *[None, 'jupiter'] * 2, None, None, 'jupiter'],
                'Virtualization Technology': [
                    None,
                    *[None, Virtualization.VMWARE] * 2,
                    None,
                    None,
                    Virtualization.VMWARE,
                ],
                'Operating System': [None, *['vmware esxi', 'galileo'] * 2, None, 'vmware esxi', 'galileo'],
                'Total Cores': [None, *[912, None] * 2, None, 912, None],
                'Core Factor': [None, *[0.5, None] * 2, None, 0.5, None],
                'Environment Designation': [None, *['nimbus', 'pyris'] * 2, None, 'nimbus', 'pyris'],
                'Tags': [
                    None,
                    *['business_unit: bajoran', 'business_unit: expanse'] * 2,
                    None,
                    'business_unit: bajoran',
                    'business_unit: expanse',
                ],
                'Business Unit': [
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                ],
                'Server Manufacturer': [None, 'julian', None, 'julian', None, None, 'julian', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_multiple_vmware_infrastructures_with_clusters_in_datacenters(self):
        """Multiple separate vmware infrastructures with clusters in datacenters.

        Since vcenter is not present, clusters inside datacenter with the same name should be
        considered a part of the same datacenter.

        """
        self.generate_vmware_machine_infrastructure(datacenters_names=['stars'], clusters_names=['uss'])
        self.generate_vmware_machine_infrastructure(datacenters_names=['stars'], clusters_names=['enterprise'])
        self.generate_vmware_machine_infrastructure(datacenters_names=['planets'], clusters_names=['uss'])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Datacenter',
                    *['Cluster', 'Physical Machine', 'Physical Machine', 'Virtual Machine L1'] * 2,
                    'Datacenter',
                    'Cluster',
                    'Physical Machine',
                    'Physical Machine',
                    'Virtual Machine L1',
                ],
                'Source': [
                    'star_trek.xml',
                    *['star_trek.xml', *[None] * 3] * 2,
                    'star_trek.xml',
                    'star_trek.xml',
                    *[None] * 3,
                ],
                'Datacenter': [*['stars'] * 9, *['planets'] * 5],
                'Cluster': [None, *['uss'] * 4, *['enterprise'] * 4, None, *['uss'] * 4],
                'Physical Machine': [
                    None,
                    *[None, 'sun.delta', 'sun.epsilon', 'sun'] * 2,
                    None,
                    None,
                    'sun.delta',
                    'sun.epsilon',
                    'sun',
                ],
                'Machine Model': [*[None, None, 'julian', 'julian'] * 2, *[None] * 3, 'julian', 'julian', None],
                'Number of Sockets': [*[None, None, 123, 123] * 2, *[None] * 3, 123, 123, None],
                'Number of Processors': [*[None, None, 456, 456] * 2, *[None] * 3, 456, 456, None],
                'CPU Model': [*[None, None, 'beverly', 'beverly'] * 2, *[None] * 3, 'beverly', 'beverly', None],
                'CPU Speed': [*[None, None, 789, 789] * 2, *[None] * 3, 789, 789, None],
                'Cores per CPU': [*[None, None, 2, 2] * 2, *[None] * 3, 2, 2, None],
                'Threads per Core': [*[None, None, 3, 3] * 2, *[None] * 3, 3, 3, None],
                'Virtual Machine L1': [None, *[*[None] * 3, 'jupiter'] * 2, *[None] * 4, 'jupiter'],
                'Virtualization Technology': [
                    None,
                    *[*[None] * 3, Virtualization.VMWARE] * 2,
                    *[None] * 4,
                    Virtualization.VMWARE,
                ],
                'Operating System': [
                    None,
                    *[None, 'vmware esxi', 'vmware esxi', 'galileo'] * 2,
                    None,
                    None,
                    'vmware esxi',
                    'vmware esxi',
                    'galileo',
                ],
                'Total Cores': [*[None, None, 912, 912] * 2, *[None] * 3, 912, 912, None],
                'Core Factor': [*[None, None, 0.5, 0.5] * 2, *[None] * 3, 0.5, 0.5, None],
                'Environment Designation': [
                    None,
                    *[None, 'nimbus', 'nimbus', 'pyris'] * 2,
                    None,
                    None,
                    'nimbus',
                    'nimbus',
                    'pyris',
                ],
                'Tags': [
                    None,
                    *[
                        None,
                        'business_unit: bajoran',
                        'business_unit: bajoran',
                        'business_unit: expanse',
                    ]
                    * 2,
                    None,
                    None,
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: expanse',
                ],
                'Business Unit': [
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                ],
                'Server Manufacturer': [
                    None,
                    None,
                    'julian',
                    'julian',
                    None,
                    None,
                    'julian',
                    'julian',
                    None,
                    None,
                    None,
                    'julian',
                    'julian',
                    None,
                ],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_hardware_vmware_cluster_machine_infrastructure(self):
        """Hardwarware only - vmware non vcenter standalone cluster machine infrastructure without datacenter."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(clusters_names=['uss'])
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Datacenter', 'Cluster', 'Physical Machine', 'Physical Machine', 'Virtual Machine L1'],
                'Source': ['star_trek.xml', 'star_trek.xml', *[None] * 3],
                'Cluster': [None, *['uss'] * 4],
                'Physical Machine': [None, None, 'sun.delta', 'sun.epsilon', 'sun'],
                'Machine Model': [None, None, 'julian', 'julian', None],
                'Number of Sockets': [None, None, 123, 123, None],
                'Number of Processors': [None, None, 456, 456, None],
                'CPU Model': [None, None, 'beverly', 'beverly', None],
                'CPU Speed': [None, None, 789, 789, None],
                'Cores per CPU': [None, None, 2, 2, None],
                'Threads per Core': [None, None, 3, 3, None],
                'Virtual Machine L1': [None, None, None, None, 'jupiter'],
                'Virtualization Technology': [None, None, None, None, Virtualization.VMWARE],
                'Operating System': [None, None, 'vmware esxi', 'vmware esxi', 'galileo'],
                'Total Cores': [None, None, 2 * 456, 2 * 456, None],
                'Core Factor': [None, None, 0.5, 0.5, None],  # default values
                'Oracle Processors': [None, 36, 0, 0, None],
                'Oracle Standard Edition Processors': [None, 37, 1, 1, None],
                'Environment Designation': [None, None, 'nimbus', 'nimbus', 'pyris'],
                'Tags': [
                    None,
                    None,
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: expanse',
                ],
                'Business Unit': [None, 'bajoran, expanse', 'bajoran, expanse', 'bajoran, expanse', 'expanse'],
                'Server Manufacturer': [None, None, 'julian', 'julian', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_vmware_cluster_machine_shows_the_host_it_runs_on(self):
        """The vmware machine shows its own host, not the first host of the cluster."""
        _vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(
            clusters_names=['uss'],
            vm_host_index=1,
        )
        self.db.update(vmware_hosts[1]._id, {'name': 'moya'})
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()

        self.assert_valid_report(complete_sheet)
        vmware_machine_row = self.get_vmware_machine_row(complete_sheet)
        self.assertEqual('moya', vmware_machine_row['Physical Machine'].value)
        self.assertFalse(vmware_machine_row['Physical Machine'].conflicted)

    def test_vmware_machine_on_multiple_hosts_has_conflicted_physical_machine(self):
        """A vmware machine linked to more than one host does not show an arbitrary host."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(clusters_names=['uss'])
        vmware_configuration = self.db.get_one_related(
            vmware_machine,
            paths.ConsolidatedAbstractMachine.to_vmware_config_from_virtual,
        )
        second_esxi_component = self.db.get_one_related(
            vmware_hosts[1],
            paths.ConsolidatedAbstractMachine.to_software_component,
        )
        self.db.save_relation(second_esxi_component, relations.Has(), vmware_configuration)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()

        self.assert_valid_report(complete_sheet)
        vmware_machine_row = self.get_vmware_machine_row(complete_sheet)
        self.assertIsNone(vmware_machine_row['Physical Machine'].value)
        self.assertTrue(vmware_machine_row['Physical Machine'].conflicted)

    @staticmethod
    def get_vmware_machine_row(report):
        """Get the fields (by header) of the report row of the vmware machine 'jupiter'."""
        for row in get_report_rows(report['data']):
            fields = {field.header: field for field in reversed(row)}
            if 'Virtual Machine L1' in fields and fields['Virtual Machine L1'].value == 'jupiter':
                return fields
        raise AssertionError("No report row found for vmware machine 'jupiter'")

    def test_vmware_cluster_with_database_and_web_logic_server(self):
        """VMware non vcenter cluster with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        vmware_machine, _ = self.generate_vmware_machine_infrastructure(clusters_names=['uss'])
        self.generate_app_on_weblogic_server(vmware_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(vmware_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Datacenter',
                    'Cluster',
                    'Physical Machine',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                ],
                'Source': ['star_trek.xml', 'star_trek.xml', *[None] * 7],
                'Cluster': [None, *['uss'] * 8],
                'Physical Machine': [None, None, 'sun.delta', 'sun.epsilon', *['sun'] * 5],
                'Machine Model': [None, None, 'julian', 'julian', *[None] * 5],
                'Number of Sockets': [None, None, 123, 123, *[None] * 5],
                'Number of Processors': [None, None, 456, 456, *[None] * 5],
                'CPU Model': [None, None, 'beverly', 'beverly', *[None] * 5],
                'CPU Speed': [None, None, 789, 789, *[None] * 5],
                'Cores per CPU': [None, None, 2, 2, *[None] * 5],
                'Threads per Core': [None, None, 3, 3, *[None] * 5],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 5],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 5],
                'Operating System': [None, None, 'vmware esxi', 'vmware esxi', *['galileo'] * 5],
                'Total Cores': [None, None, 2 * 456, 2 * 456, *[None] * 5],
                'Core Factor': [None, None, 0.5, 0.5, *[None] * 5],  # default values
                'Product Type': [*[None] * 5, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 7, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 5, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 5, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [*[None] * 5, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 5, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 5, 'Yes', 'Yes', None, None],
                'Application': [*[None] * 5, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [*[None] * 5, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': [
                    None,
                    None,
                    'nimbus',
                    'nimbus',
                    'pyris',
                    'tellar',
                    'tellar',
                    'zimja',
                    'zimja',
                ],
                'Tags': [
                    None,
                    None,
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Datacenter',
                    'Cluster',
                    'Physical Machine',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                ],
                'Source': ['star_trek.xml', 'star_trek.xml', *[None] * 5],
                'Cluster': [None, *['uss'] * 6],
                'Physical Machine': [None, None, 'sun.delta', 'sun.epsilon', *['sun'] * 3],
                'Machine Model': [None, None, 'julian', 'julian', *[None] * 3],
                'Number of Sockets': [None, None, 123, 123, *[None] * 3],
                'Number of Processors': [None, None, 456, 456, *[None] * 3],
                'CPU Model': [None, None, 'beverly', 'beverly', *[None] * 3],
                'CPU Speed': [None, None, 789, 789, *[None] * 3],
                'Cores per CPU': [None, None, 2, 2, *[None] * 3],
                'Threads per Core': [None, None, 3, 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 3],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 3],
                'Operating System': [None, None, 'vmware esxi', 'vmware esxi', *['galileo'] * 3],
                'Total Cores': [None, None, 2 * 456, 2 * 456, *[None] * 3],
                'Core Factor': [None, None, 0.5, 0.5, *[None] * 3],  # default values
                'Product Type': [*[None] * 5, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 5, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 5, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 5, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 5, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 5, 'Yes', 'Yes'],
                'Application': [*[None] * 5, 'lcars', 'lcars'],
                'Metric': [*[None] * 5, 'nup', 'nup'],
                'Environment Designation': [None, None, 'nimbus', 'nimbus', 'pyris', 'tellar', 'tellar'],
                'Tags': [
                    None,
                    None,
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': [
                    'Datacenter',
                    'Cluster',
                    'Physical Machine',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Component'] * 2,
                ],
                'Source': ['star_trek.xml', 'star_trek.xml', *[None] * 5],
                'Cluster': [None, *['uss'] * 6],
                'Physical Machine': [None, None, 'sun.delta', 'sun.epsilon', *['sun'] * 3],
                'Machine Model': [None, None, 'julian', 'julian', *[None] * 3],
                'Number of Sockets': [None, None, 123, 123, *[None] * 3],
                'Number of Processors': [None, None, 456, 456, *[None] * 3],
                'CPU Model': [None, None, 'beverly', 'beverly', *[None] * 3],
                'CPU Speed': [None, None, 789, 789, *[None] * 3],
                'Cores per CPU': [None, None, 2, 2, *[None] * 3],
                'Threads per Core': [None, None, 3, 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 3],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 3],
                'Operating System': [None, None, 'vmware esxi', 'vmware esxi', *['galileo'] * 3],
                'Total Cores': [None, None, 2 * 456, 2 * 456, *[None] * 3],
                'Core Factor': [None, None, 0.5, 0.5, *[None] * 3],  # default values
                'Product Type': [*[None] * 5, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 6, '1.2.3'],
                'Application': [*[None] * 5, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 5, 'stasis', 'stasis'],
                'Environment Designation': [None, None, 'nimbus', 'nimbus', 'pyris', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    None,
                    'business_unit: bajoran',
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    None,
                    None,
                ],
                'Business Unit': [
                    None,
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    None,
                    None,
                ],
                'Server Manufacturer': [None, None, 'julian', 'julian', None, None, None],
            },
        )

    # VMware vcenter machines tests
    def test_hardware_vmware_vcenter_machine_infrastructure(self):
        """Hardwarware only - vmware vcenter standalone machine infrastructure without datacenter."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(vcenter=True)
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['vCenter', 'Physical Machine', 'Virtual Machine L1'],
                'vCenter': ['neptune'] * 3,
                'vCenter Version': ['5.1'] * 3,
                'Physical Machine': [None, 'sun.zeta', 'sun'],
                'Machine Model': [None, 'julian', None],
                'Number of Sockets': [None, 123, None],
                'Number of Processors': [None, 456, None],
                'CPU Model': [None, 'beverly', None],
                'CPU Speed': [None, 789, None],
                'Cores per CPU': [None, 2, None],
                'Threads per Core': [None, 3, None],
                'Virtual Machine L1': [None, None, 'jupiter'],
                'Virtualization Technology': [None, None, Virtualization.VMWARE],
                'Operating System': [None, 'vmware esxi', 'galileo'],
                'Total Cores': [None, 2 * 456, None],
                'Core Factor': [None, 0.5, None],
                'Oracle Processors': [39, 0, None],
                'Oracle Standard Edition Processors': [40, 1, None],
                'Environment Designation': [None, 'nimbus', 'pyris'],
                'Tags': [None, 'business_unit: bajoran', 'business_unit: expanse'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    # VMware all vcenters machines tests
    def test_hardware_vmware_all_vcenters_machine_infrastructure(self):
        """Vmware all vcenters standalone machine infrastructure without datacenter."""
        vmware_machine, vmware_hosts = self.generate_vmware_machine_infrastructure(all_vcenters=True)
        for machine in [vmware_machine, *vmware_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['All vCenters', 'vCenter', 'Physical Machine', 'Virtual Machine L1'],
                'All vCenters': ['all vCenters'] * 4,
                'vCenter': [None, *['neptune'] * 3],
                'vCenter Version': [None, *['7.0.0'] * 3],
                'Physical Machine': [None, None, 'sun.zeta', 'sun'],
                'Machine Model': [None, None, 'julian', None],
                'Number of Sockets': [None, None, 123, None],
                'Number of Processors': [None, None, 456, None],
                'CPU Model': [None, None, 'beverly', None],
                'CPU Speed': [None, None, 789, None],
                'Cores per CPU': [None, None, 2, None],
                'Threads per Core': [None, None, 3, None],
                'Virtual Machine L1': [*[None] * 3, 'jupiter'],
                'Virtualization Technology': [*[None] * 3, Virtualization.VMWARE],
                'Operating System': [None, None, 'vmware esxi', 'galileo'],
                'Total Cores': [None, None, 2 * 456, None],
                'Core Factor': [None, None, 0.5, None],
                'Oracle Processors': [42, 39, 0, None],
                'Oracle Standard Edition Processors': [43, 40, 1, None],
                'Environment Designation': [None, None, 'nimbus', 'pyris'],
                'Tags': [None, None, 'business_unit: bajoran', 'business_unit: expanse'],
                'Business Unit': [
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'expanse',
                ],
                'Server Manufacturer': [None, None, 'julian', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_vmware_all_vcenters_with_database_and_web_logic_server_and_datacenter(self):
        """VMware all vcenters with multitenant database and web logic server with app and datacenter.

        This test is mainly to check the order of rows.

        """
        vmware_machine, _ = self.generate_vmware_machine_infrastructure(all_vcenters=True, datacenters_names=['stars'])
        self.generate_app_on_weblogic_server(vmware_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(vmware_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'All vCenters',
                    'vCenter',
                    'Datacenter',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                ],
                'Source': [None, None, 'star_trek.xml', *[None] * 6],
                'All vCenters': ['all vCenters'] * 9,
                'vCenter': [None, *['neptune'] * 8],
                'vCenter Version': [None, *['7.0.0'] * 8],
                'Datacenter': [None, None, *['stars'] * 7],
                'Physical Machine': [*[None] * 3, 'sun.zeta', *['sun'] * 5],
                'Machine Model': [*[None] * 3, 'julian', *[None] * 5],
                'Number of Sockets': [*[None] * 3, 123, *[None] * 5],
                'Number of Processors': [*[None] * 3, 456, *[None] * 5],
                'CPU Model': [*[None] * 3, 'beverly', *[None] * 5],
                'CPU Speed': [*[None] * 3, 789, *[None] * 5],
                'Cores per CPU': [*[None] * 3, 2, *[None] * 5],
                'Threads per Core': [*[None] * 3, 3, *[None] * 5],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 5],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 5],
                'Operating System': [*[None] * 3, 'vmware esxi', *['galileo'] * 5],
                'Total Cores': [*[None] * 3, 2 * 456, *[None] * 5],
                'Core Factor': [*[None] * 3, 0.5, *[None] * 5],  # default values
                'Product Type': [*[None] * 5, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 7, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 5, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 5, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [*[None] * 5, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 5, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 5, 'Yes', 'Yes', None, None],
                'Application': [*[None] * 5, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [*[None] * 5, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': [*[None] * 3, 'nimbus', 'pyris', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    *[None] * 3,
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
                'Business Unit': [
                    'bajoran, expanse, quadrant, xahea',
                    'bajoran, expanse, quadrant, xahea',
                    'bajoran, expanse, xahea',
                    'bajoran, expanse, xahea',
                    'expanse, xahea',
                    'xahea',
                    'xahea',
                    None,
                    None,
                ],
                'Server Manufacturer': [None, None, None, 'julian', None, None, None, None, None],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'All vCenters',
                    'vCenter',
                    'Datacenter',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                ],
                'Source': [None, None, 'star_trek.xml', *[None] * 4],
                'All vCenters': ['all vCenters'] * 7,
                'vCenter': [None, *['neptune'] * 6],
                'vCenter Version': [None, *['7.0.0'] * 6],
                'Datacenter': [None, None, *['stars'] * 5],
                'Physical Machine': [*[None] * 3, 'sun.zeta', *['sun'] * 3],
                'Machine Model': [*[None] * 3, 'julian', *[None] * 3],
                'Number of Sockets': [*[None] * 3, 123, *[None] * 3],
                'Number of Processors': [*[None] * 3, 456, *[None] * 3],
                'CPU Model': [*[None] * 3, 'beverly', *[None] * 3],
                'CPU Speed': [*[None] * 3, 789, *[None] * 3],
                'Cores per CPU': [*[None] * 3, 2, *[None] * 3],
                'Threads per Core': [*[None] * 3, 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 3],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 3],
                'Operating System': [*[None] * 3, 'vmware esxi', *['galileo'] * 3],
                'Total Cores': [*[None] * 3, 2 * 456, *[None] * 3],
                'Core Factor': [*[None] * 3, 0.5, *[None] * 3],  # default values
                'Product Type': [*[None] * 5, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 5, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 5, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 5, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 5, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 5, 'Yes', 'Yes'],
                'Application': [*[None] * 5, 'lcars', 'lcars'],
                'Metric': [*[None] * 5, 'nup', 'nup'],
                'Environment Designation': [*[None] * 3, 'nimbus', 'pyris', 'tellar', 'tellar'],
                'Tags': [
                    *[None] * 3,
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
                'Business Unit': [
                    'bajoran, expanse, quadrant, xahea',
                    'bajoran, expanse, quadrant, xahea',
                    'bajoran, expanse, xahea',
                    'bajoran, expanse, xahea',
                    'expanse, xahea',
                    'xahea',
                    'xahea',
                ],
                'Server Manufacturer': [None, None, None, 'julian', None, None, None],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': [
                    'All vCenters',
                    'vCenter',
                    'Datacenter',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Component'] * 2,
                ],
                'Source': [None, None, 'star_trek.xml', *[None] * 4],
                'All vCenters': ['all vCenters'] * 7,
                'vCenter': [None, *['neptune'] * 6],
                'vCenter Version': [None, *['7.0.0'] * 6],
                'Datacenter': [None, None, *['stars'] * 5],
                'Physical Machine': [*[None] * 3, 'sun.zeta', *['sun'] * 3],
                'Machine Model': [*[None] * 3, 'julian', *[None] * 3],
                'Number of Sockets': [*[None] * 3, 123, *[None] * 3],
                'Number of Processors': [*[None] * 3, 456, *[None] * 3],
                'CPU Model': [*[None] * 3, 'beverly', *[None] * 3],
                'CPU Speed': [*[None] * 3, 789, *[None] * 3],
                'Cores per CPU': [*[None] * 3, 2, *[None] * 3],
                'Threads per Core': [*[None] * 3, 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 4, *['jupiter'] * 3],
                'Virtualization Technology': [*[None] * 4, *[Virtualization.VMWARE] * 3],
                'Operating System': [*[None] * 3, 'vmware esxi', *['galileo'] * 3],
                'Total Cores': [*[None] * 3, 2 * 456, *[None] * 3],
                'Core Factor': [*[None] * 3, 0.5, *[None] * 3],  # default values
                'Product Type': [*[None] * 5, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 6, '1.2.3'],
                'Application': [*[None] * 5, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 5, 'stasis', 'stasis'],
                'Environment Designation': [*[None] * 3, 'nimbus', 'pyris', 'zimja', 'zimja'],
                'Tags': [
                    *[None] * 3,
                    'business_unit: bajoran',
                    'business_unit: expanse',
                    None,
                    None,
                ],
                'Business Unit': [
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'bajoran, expanse',
                    'expanse',
                    None,
                    None,
                ],
                'Server Manufacturer': [None, None, None, 'julian', None, None, None],
            },
        )

    def test_vmware_multiple_all_vcenters_machines(self):
        """VMware multiple all vcenters machines."""
        self.generate_vmware_machine_infrastructure(all_vcenters=True)
        self.generate_vmware_machine_infrastructure(all_vcenters=True)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['All vCenters', *['vCenter', 'Physical Machine', 'Virtual Machine L1'] * 2],
                'All vCenters': ['all vCenters'] * 7,
                'vCenter': [None, *['neptune'] * 6],
                'vCenter Version': [None, *['7.0.0'] * 6],
                'Physical Machine': [None, None, 'sun.zeta', 'sun', None, 'sun.zeta', 'sun'],
                'Machine Model': [None, None, 'julian', None, None, 'julian', None],
                'Number of Sockets': [None, None, 123, None, None, 123, None],
                'Number of Processors': [None, None, 456, None, None, 456, None],
                'CPU Model': [None, None, 'beverly', None, None, 'beverly', None],
                'CPU Speed': [None, None, 789, None, None, 789, None],
                'Cores per CPU': [None, None, 2, None, None, 2, None],
                'Threads per Core': [None, None, 3, None, None, 3, None],
                'Virtual Machine L1': [*[None] * 3, 'jupiter', None, None, 'jupiter'],
                'Virtualization Technology': [*[None] * 3, Virtualization.VMWARE, None, None, Virtualization.VMWARE],
                'Operating System': [None, None, 'vmware esxi', 'galileo', None, 'vmware esxi', 'galileo'],
                'Total Cores': [None, None, 2 * 456, None, None, 2 * 456, None],
                'Core Factor': [None, None, 0.5, None, None, 0.5, None],  # default values
                'Environment Designation': [None, *[None, 'nimbus', 'pyris'] * 2],
                'Tags': [None, *[None, 'business_unit: bajoran', 'business_unit: expanse'] * 2],
                'Business Unit': [
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'expanse',
                    'bajoran, expanse, quadrant',
                    'bajoran, expanse',
                    'expanse',
                ],
                'Server Manufacturer': [None, None, 'julian', None, None, 'julian', None],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    # Hyper-V machines tests
    def test_hardware_hyper_v_machine_infrastructure(self):
        """Hardwarware only - Hyper-V machine infrastructure."""
        hyper_v_machine, hyper_v_hosts = self.generate_hyper_v_machine_infrastructure()
        for machine in [hyper_v_machine, *hyper_v_hosts]:
            self.add_licensable_unit(machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Cluster', 'Physical Machine', 'Virtual Machine L1'],
                'Physical Machine': [None, 'sun.gamma', None],
                'Machine Model': [None, 'julian', None],
                'Number of Sockets': [None, 123, None],
                'Number of Processors': [None, 456, None],
                'CPU Model': [None, 'beverly', None],
                'CPU Speed': [None, 789, None],
                'Cores per CPU': [None, 2, None],
                'Threads per Core': [None, 3, None],
                'Virtual Machine L1': [None, None, 'venus'],
                'Virtualization Technology': [None, None, Virtualization.HYPER_V],
                'Operating System': [None, 'defiant', 'discovery'],
                'Total Cores': [None, 2 * 456, None],
                'Core Factor': [None, 0.5, None],  # default value
                'Oracle Processors': [36, 0, None],
                'Oracle Standard Edition Processors': [37, 1, None],
                'Environment Designation': [None, 'nimbus', 'qonos'],
                'Tags': [None, 'business_unit: bajoran', 'business_unit: spatial'],
            },
        )
        self.assertEqual([], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_hyper_v_with_non_multitenant_database(self):
        """Hyper-V with two non-multitenant databases - one enterprise and one standard."""
        hyper_v_machine, _ = self.generate_hyper_v_machine_infrastructure()
        _, db_instance_se = self.generate_standalone_non_multitenant_database_with_db_features(
            hyper_v_machine,
            edition='standard',
        )
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(hyper_v_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        ee_warning = 'Enterprise Edition options/packs used on Standard Edition (2)'
        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Cluster',
                    'Physical Machine',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                ],
                'Warnings': [*[None] * 3, ee_warning, None],
                'Physical Machine': [None, 'sun.gamma', *[None] * 3],
                'Machine Model': [None, 'julian', *[None] * 3],
                'Number of Sockets': [None, 123, *[None] * 3],
                'Number of Processors': [None, 456, *[None] * 3],
                'CPU Model': [None, 'beverly', *[None] * 3],
                'CPU Speed': [None, 789, *[None] * 3],
                'Cores per CPU': [None, 2, *[None] * 3],
                'Threads per Core': [None, 3, *[None] * 3],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.HYPER_V] * 3],
                'Operating System': [None, 'defiant', *['discovery'] * 3],
                'Total Cores': [None, 2 * 456, *[None] * 3],
                'Core Factor': [None, 0.5, *[None] * 3],  # default value
                'Product Type': [*[None] * 3, 'DB_SE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'kirk', 'kirk'],
                'Version': [*[None] * 3, '1.0.0', '1.0.0'],
                'Instance Reliability': [*[None] * 3, db_instance_se._reliability, db_instance._reliability],
                'Diagnostics Pack Used': [*[None] * 3, 'Yes', 'Yes'],
                'Advanced Security Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': [None, 'nimbus', 'qonos', 'altair', 'altair'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xindus',
                    'business_unit: xindus',
                ],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_hyper_v_with_database_and_web_logic_server(self):
        """Hyper V with multitenant database and web logic server with app.

        This test is mainly to check the order of rows.

        """
        hyper_v_machine, _ = self.generate_hyper_v_machine_infrastructure()
        self.generate_app_on_weblogic_server(hyper_v_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(hyper_v_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Cluster',
                    'Physical Machine',
                    'Virtual Machine L1',
                    *['Database Instance'] * 2,
                    *['Component'] * 2,
                ],
                'Physical Machine': [None, 'sun.gamma', *[None] * 5],
                'Machine Model': [None, 'julian', *[None] * 5],
                'Number of Sockets': [None, 123, *[None] * 5],
                'Number of Processors': [None, 456, *[None] * 5],
                'CPU Model': [None, 'beverly', *[None] * 5],
                'CPU Speed': [None, 789, *[None] * 5],
                'Cores per CPU': [None, 2, *[None] * 5],
                'Threads per Core': [None, 3, *[None] * 5],
                'Virtual Machine L1': [None, None, *['venus'] * 5],
                'Virtualization Technology': [None, None, *[Virtualization.HYPER_V] * 5],
                'Operating System': [None, 'defiant', *['discovery'] * 5],
                'Total Cores': [None, 2 * 456, *[None] * 5],
                'Core Factor': [None, 0.5, *[None] * 5],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE', 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human', None, None],
                'Version': [*[None] * 3, '9.9.9', '9.9.9', None, '1.2.3'],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2, None, None],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*', None, None],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes', None, None],
                'Application': [*[None] * 3, 'lcars', 'lcars', 'weblogic', 'weblogic'],
                'Metric': [*[None] * 3, 'nup', 'nup', 'stasis', 'stasis'],
                'Environment Designation': [None, 'nimbus', 'qonos', 'tellar', 'tellar', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': [
                    'Cluster',
                    'Physical Machine',
                    'Virtual Machine L1',
                    'Database Instance',
                    'Database Instance',
                ],
                'Physical Machine': [None, 'sun.gamma', *[None] * 3],
                'Machine Model': [None, 'julian', *[None] * 3],
                'Number of Sockets': [None, 123, *[None] * 3],
                'Number of Processors': [None, 456, *[None] * 3],
                'CPU Model': [None, 'beverly', *[None] * 3],
                'CPU Speed': [None, 789, *[None] * 3],
                'Cores per CPU': [None, 2, *[None] * 3],
                'Threads per Core': [None, 3, *[None] * 3],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.HYPER_V] * 3],
                'Operating System': [None, 'defiant', *['discovery'] * 3],
                'Total Cores': [None, 2 * 456, *[None] * 3],
                'Core Factor': [None, 0.5, *[None] * 3],  # default value
                'Product Type': [*[None] * 3, 'DB_EE', 'DB_EE'],
                'Instance Name': [*[None] * 3, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [*[None] * 3, '9.9.9', '9.9.9'],
                'Instance Reliability': [*[None] * 3, *[db_instance._reliability] * 2],
                'Olap Used': [*[None] * 3, 'Yes*', 'Yes*'],
                'Partitioning Used': [*[None] * 3, 'Yes', 'Yes'],
                'Application': [*[None] * 3, 'lcars', 'lcars'],
                'Metric': [*[None] * 3, 'nup', 'nup'],
                'Environment Designation': [None, 'nimbus', 'qonos', 'tellar', 'tellar'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Cluster', 'Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Physical Machine': [None, 'sun.gamma', *[None] * 3],
                'Machine Model': [None, 'julian', *[None] * 3],
                'Number of Sockets': [None, 123, *[None] * 3],
                'Number of Processors': [None, 456, *[None] * 3],
                'CPU Model': [None, 'beverly', *[None] * 3],
                'CPU Speed': [None, 789, *[None] * 3],
                'Cores per CPU': [None, 2, *[None] * 3],
                'Threads per Core': [None, 3, *[None] * 3],
                'Virtual Machine L1': [*[None] * 2, *['venus'] * 3],
                'Virtualization Technology': [*[None] * 2, *[Virtualization.HYPER_V] * 3],
                'Operating System': [None, 'defiant', *['discovery'] * 3],
                'Total Cores': [None, 2 * 456, *[None] * 3],
                'Core Factor': [None, 0.5, *[None] * 3],  # default value
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 4, '1.2.3'],
                'Application': [*[None] * 3, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 3, 'stasis', 'stasis'],
                'Environment Designation': [None, 'nimbus', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    def test_hyper_v_with_database_and_web_logic_server_on_physical_server(self):
        """Hyper-V with multitenant database and web logic server with app on Hyper-V host (physical server)."""
        hyper_v_machine, hyper_v_hosts = self.generate_hyper_v_machine_infrastructure()
        self.generate_app_on_weblogic_server(hyper_v_machine)
        _, db_instance = self.generate_standalone_multitenant_database_with_db_features(hyper_v_hosts[0])
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [
                    'Cluster',
                    'Physical Machine',
                    *['Database Instance'] * 2,
                    'Virtual Machine L1',
                    *['Component'] * 2,
                ],
                'Physical Machine': [None, *['sun.gamma'] * 3, *[None] * 3],
                'Machine Model': [None, *['julian'] * 3, *[None] * 3],
                'Number of Sockets': [None, *[123] * 3, *[None] * 3],
                'Number of Processors': [None, *[456] * 3, *[None] * 3],
                'CPU Model': [None, *['beverly'] * 3, *[None] * 3],
                'CPU Speed': [None, *[789] * 3, *[None] * 3],
                'Cores per CPU': [None, *[2] * 3, *[None] * 3],
                'Threads per Core': [None, *[3] * 3, *[None] * 3],
                'Virtual Machine L1': [None, *[None] * 3, *['venus'] * 3],
                'Virtualization Technology': [None, *[None] * 3, *[Virtualization.HYPER_V] * 3],
                'Operating System': [None, 'defiant', *[None] * 2, *['discovery'] * 3],
                'Total Cores': [None, 2 * 456, *[None] * 5],
                'Core Factor': [None, 0.5, *[None] * 5],  # default value
                'Product Type': [*[None] * 2, 'DB_EE', 'DB_EE', None, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 5, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [*[None] * 2, 'spock~cdb_root', 'spock~vulcan_human', *[None] * 3],
                'Version': [*[None] * 2, '9.9.9', '9.9.9', *[None] * 2, '1.2.3'],
                'Instance Reliability': [*[None] * 2, *[db_instance._reliability] * 2, *[None] * 3],
                'Olap Used': [*[None] * 2, 'Yes*', 'Yes*', *[None] * 3],
                'Partitioning Used': [*[None] * 2, 'Yes', 'Yes', *[None] * 3],
                'Application': [*[None] * 2, 'lcars', 'lcars', None, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 2, 'nup', 'nup', None, 'stasis', 'stasis'],
                'Environment Designation': [None, 'nimbus', 'tellar', 'tellar', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Cluster', 'Physical Machine', *['Database Instance'] * 2],
                'Physical Machine': [None, *['sun.gamma'] * 3],
                'Machine Model': [None, *['julian'] * 3],
                'Number of Sockets': [None, *[123] * 3],
                'Number of Processors': [None, *[456] * 3],
                'CPU Model': [None, *['beverly'] * 3],
                'CPU Speed': [None, *[789] * 3],
                'Cores per CPU': [None, *[2] * 3],
                'Threads per Core': [None, *[3] * 3],
                'Operating System': [None, 'defiant', None, None],
                'Total Cores': [None, 2 * 456, None, None],
                'Core Factor': [None, 0.5, None, None],  # default value
                'Product Type': [None, None, 'DB_EE', 'DB_EE'],
                'Instance Name': [None, None, 'spock~cdb_root', 'spock~vulcan_human'],
                'Version': [None, None, '9.9.9', '9.9.9'],
                'Instance Reliability': [None, None, *[db_instance._reliability] * 2],
                'Olap Used': [None, None, 'Yes*', 'Yes*'],
                'Partitioning Used': [None, None, 'Yes', 'Yes'],
                'Application': [None, None, 'lcars', 'lcars'],
                'Metric': [None, None, 'nup', 'nup'],
                'Environment Designation': [None, 'nimbus', 'tellar', 'tellar'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: xahea',
                    'business_unit: xahea',
                ],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Cluster', 'Physical Machine', 'Virtual Machine L1', *['Component'] * 2],
                'Physical Machine': [None, 'sun.gamma', *[None] * 3],
                'Machine Model': [None, 'julian', *[None] * 3],
                'Number of Sockets': [None, 123, *[None] * 3],
                'Number of Processors': [None, 456, *[None] * 3],
                'CPU Model': [None, 'beverly', *[None] * 3],
                'CPU Speed': [None, 789, *[None] * 3],
                'Cores per CPU': [None, 2, *[None] * 3],
                'Threads per Core': [None, 3, *[None] * 3],
                'Virtual Machine L1': [None, None, *['venus'] * 3],
                'Virtualization Technology': [None, None, *[Virtualization.HYPER_V] * 3],
                'Operating System': [None, 'defiant', *['discovery'] * 3],
                'Total Cores': [None, 2 * 456, *[None] * 3],
                'Core Factor': [None, 0.5, *[None] * 3],  # default value
                'Product Type': [*[None] * 3, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Version': [*[None] * 4, '1.2.3'],
                'Application': [*[None] * 3, 'weblogic', 'weblogic'],
                'Metric': [*[None] * 3, 'stasis', 'stasis'],
                'Environment Designation': [None, 'nimbus', 'qonos', 'zimja', 'zimja'],
                'Tags': [
                    None,
                    'business_unit: bajoran',
                    'business_unit: spatial',
                    None,
                    None,
                ],
            },
        )

    # Unclassified machines test
    def test_hardware_ovm_x86_machine_on_unclassfied_host_infrastructure(self):
        """Hardwarware only - ovm x86 machine infrastructure on unclassified host.

        Since unclassified host is not on physical machine, ovm machine is added to the report by method
        which handles unclassified virtual machines. Then the host is added to report by method
        which handles unclassified NOT virtual machines.

        NOTE: Values for Oracle Processors depend on the METRICS catalog.
        See LicensableUnitMixin for details.

        """
        unclassified_host = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='horta',
            domain_name=None,
            number_of_logical_processors=43770,
        )
        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            publisher='mush',
            type=SoftwareComponentType.OPERATING_SYSTEM,
            name=unclassified_host.name,
            edition=None,
            version=None,
        )
        self.db.save_relation(operating_system, relations.IsOn(), unclassified_host)
        self.add_licensable_unit(unclassified_host)

        ovm_machine, _ = self.generate_ovm_x86_machine_infrastructure(ovm_hosts=[unclassified_host])
        self.add_licensable_unit(ovm_machine)
        self.generate_app_on_weblogic_server(unclassified_host)
        _, db_instance = self.generate_standalone_non_multitenant_database_with_db_features(ovm_machine)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Database Instance', 'Unclassified', 'Component', 'Component'],
                'Business Unit': ['spatial, xindus', 'xindus', None, None, None],
                'Physical Machine': [None, None, *['horta'] * 3],
                'Virtual Machine L1': ['venus', 'venus', *[None] * 3],
                'Virtualization Technology': [Virtualization.OVM_X86, Virtualization.OVM_X86, *[None] * 3],
                'Operating System': ['discovery', 'discovery', *['mush horta'] * 3],
                'OVM vCPUs': [222, 222, *[None] * 3],
                'Oracle Processors': [109, None, 109, None, None],
                'Oracle Standard Edition Processors': [110, None, 110, None, None],
                'Product Type': [None, 'DB_EE', None, 'SOA_RU', 'WBL_ST'],
                'Component': [*[None] * 3, 'weblogic server clustering', 'weblogic server'],
                'Instance Name': [None, 'kirk', *[None] * 3],
                'Version': [None, '1.0.0', None, None, '1.2.3'],
                'Instance Reliability': [None, db_instance._reliability, *[None] * 3],
                'Diagnostics Pack Used': [None, 'Yes', *[None] * 3],
                'Advanced Security Used': [None, 'Yes', *[None] * 3],
                'Application': [None, 'lcars', None, 'weblogic', 'weblogic'],
                'Metric': [None, 'nup', None, 'stasis', 'stasis'],
                'Environment Designation': ['qonos', 'altair', None, 'zimja', 'zimja'],
                'Tags': ['business_unit: spatial', 'business_unit: xindus', *[None] * 3],
            },
        )
        self.assert_equal_fields(
            database_sheet,
            **{
                'Line Type': ['Virtual Machine L1', 'Database Instance'],
                'Business Unit': ['spatial, xindus', 'xindus'],
                'Virtual Machine L1': ['venus', 'venus'],
                'Virtualization Technology': [Virtualization.OVM_X86, Virtualization.OVM_X86],
                'Operating System': ['discovery', 'discovery'],
                'OVM vCPUs': [222, 222],
                'Oracle Processors': [109, None],
                'Oracle Standard Edition Processors': [110, None],
                'Product Type': [None, 'DB_EE'],
                'Instance Name': [None, 'kirk'],
                'Version': [None, '1.0.0'],
                'Instance Reliability': [None, db_instance._reliability],
                'Diagnostics Pack Used': [None, 'Yes'],
                'Advanced Security Used': [None, 'Yes'],
                'Application': [None, 'lcars'],
                'Metric': [None, 'nup'],
                'Environment Designation': ['qonos', 'altair'],
                'Tags': ['business_unit: spatial', 'business_unit: xindus'],
            },
        )
        self.assert_equal_fields(
            middleware_sheet,
            **{
                'Line Type': ['Unclassified', 'Component', 'Component'],
                'Physical Machine': ['horta'] * 3,
                'Operating System': ['mush horta'] * 3,
                'Oracle Processors': [109, None, None],
                'Oracle Standard Edition Processors': [110, None, None],
                'Product Type': [None, 'SOA_RU', 'WBL_ST'],
                'Component': [None, 'weblogic server clustering', 'weblogic server'],
                'Version': [None, None, '1.2.3'],
                'Application': [None, 'weblogic', 'weblogic'],
                'Metric': [None, 'stasis', 'stasis'],
                'Environment Designation': [None, 'zimja', 'zimja'],
            },
        )

    def test_generic_virtualization_with_soft_partitioning(self):
        self.generate_generic_virtualization_machine_infrastructure()
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Business Unit': ['bajoran', None],
                'Physical Machine': ['sun'] * 2,
                'Machine Model': ['julian'] * 2,
                'Number of Sockets': [123] * 2,
                'Number of Processors': [456] * 2,
                'CPU Model': ['beverly'] * 2,
                'CPU Speed': [789] * 2,
                'Cores per CPU': [2] * 2,
                'Threads per Core': [3] * 2,
                'Virtual Machine L1': [None, 'virtual1'],
                'Virtualization Technology': [None, Virtualization.UNKNOWN],
                'Assigned Threads': [11, None],
                'Total Cores': [912, None],
                'Core Factor': [0.5, None],
                'Environment Designation': ['nimbus', None],
                'Tags': ['business_unit: bajoran', None],
            },
        )

    def test_generic_virtualization_with_hard_partitioning(self):
        self.generate_generic_virtualization_machine_infrastructure(oracle_classification='hard', allocated_cores=6)
        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Physical Machine', 'Virtual Machine L1'],
                'Business Unit': ['bajoran', None],
                'Physical Machine': ['sun'] * 2,
                'Machine Model': ['julian'] * 2,
                'Number of Sockets': [123] * 2,
                'Number of Processors': [456] * 2,
                'CPU Model': ['beverly'] * 2,
                'CPU Speed': [789] * 2,
                'Cores per CPU': [2] * 2,
                'Threads per Core': [3] * 2,
                'Virtual Machine L1': [None, 'virtual1'],
                'Virtualization Technology': [None, Virtualization.UNKNOWN],
                'Assigned Threads': [11, None],
                'Total Cores': [912, 6],
                'Core Factor': [0.5, None],
                'Environment Designation': ['nimbus', None],
                'Tags': ['business_unit: bajoran', None],
            },
        )

    def test_unclassified_machine_with_database_and_dr_instance_with_db_features(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='bashir',
            domain_name=None,
        )
        self.generate_standalone_non_multitenant_database_with_db_features(
            abstract_machine,
            add_recovery_instance=True,
        )

        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': [*['Unclassified', 'Database Instance'] * 2],
                'Physical Machine': ['bashir', 'bashir', 'crusher', 'crusher'],
                'Instance Name': [None, 'kirk', None, 'kirk_dr'],
                'Instance Reliability': [None, NotNone(), None, NotNone()],
                'Product Type': [None, 'DB_EE', None, 'DB_EE'],
                'Application': [None, 'lcars', None, 'lcars'],
                'Version': [None, '1.0.0', None, '1.0.0'],
                'Diagnostics Pack Used': [None, 'Yes', None, None],
                'Advanced Security Used': [None, 'Yes', None, None],
                'Active Data Guard Used': [None, 'Yes', None, 'Yes'],
                'Tuning Pack Used': [None, 'Yes', None, 'Yes'],
                'Metric': [None, 'nup', None, 'proc'],
                'Environment Designation': [None, 'altair', 'valakis', 'unefra'],
                'Tags': [None, 'business_unit: xindus', 'business_unit: edos', 'business_unit: eden'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_dr_related_instances_formatting_variations(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='bashir',
            domain_name=None,
        )
        self.generate_standalone_non_multitenant_database_with_db_features(abstract_machine)
        db_completeness = self.db.get(provided.DatabaseCompleteness, machine_name=abstract_machine.name)

        for dr_machine, dr_container, dr_instance, expected_value in [
            ('crusher', None, None, 'crusher'),
            ('crusher', None, 'kirk_dr', 'crusher/kirk_dr'),
            ('crusher', 'orclcdb_dr', 'kirk_dr', 'crusher/orclcdb_dr~kirk_dr'),
        ]:
            with self.subTest(
                disaster_recovery_machine=dr_machine,
                disaster_recovery_container=dr_container,
                disaster_recovery_instance=dr_instance,
            ):
                self.db.update(
                    db_completeness._id,
                    {
                        'disaster_recovery_machine': dr_machine,
                        'disaster_recovery_container': dr_container,
                        'disaster_recovery_instance': dr_instance,
                    },
                )

                complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()

                self.assert_equal_fields(
                    complete_sheet,
                    **{
                        'Line Type': ['Unclassified', 'Database Instance'],
                        'DR Related Instances': [None, expected_value],
                    },
                )

    def test_unclassified_machine_with_database_without_software_product(self):
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            name='mariposa',
            domain_name=None,
        )
        self.generate_standalone_non_multitenant_database_with_db_features(
            abstract_machine,
            add_products=False,
        )

        complete_sheet = software_deployment_details.SddReport(sheet_type='Complete').get_report()
        database_sheet = software_deployment_details.SddReport(sheet_type='Database').get_report()
        middleware_sheet = software_deployment_details.SddReport(sheet_type='Middleware').get_report()

        self.assert_valid_report(complete_sheet)
        self.assert_valid_report(database_sheet)
        self.assert_valid_report(middleware_sheet)
        self.assert_equal_fields(
            complete_sheet,
            **{
                'Line Type': ['Unclassified', 'Database Instance'],
                'Physical Machine': ['mariposa'] * 2,
                'Instance Name': [None, 'kirk'],
                'Version': [None, '1.0.0'],
                'Instance Reliability': [None, NotNone()],
                'Application': [None, 'lcars'],
                'Metric': [None, 'nup'],
                'Environment Designation': [None, 'altair'],
                'Tags': [None, 'business_unit: xindus'],
            },
        )
        self.assertEqual(complete_sheet['data'], database_sheet['data'])
        self.assertEqual([], middleware_sheet['data'])

    def test_get_middleware_products_lines(self):
        with self.subTest('No licensable products causes empty list of lines to be returned'):
            self.assertEqual(
                [],
                software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines([], None),
            )

        licensable_product = products_factories.SoftwareProductFactory(name=License.WBL_EE.name)
        with self.subTest('Licensable product with no covered products returns no lines'):
            self.assertEqual(
                [],
                software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines([], None),
            )

        product1 = products_factories.SoftwareProductFactory(name=ProductName.WEBLOGIC_SERVER.value)
        self.db.save_relation(licensable_product, relations.Covers(), product1)
        with self.subTest(
            'Licensable product with covered product but no software components results in normalized component name and blank version on lines returned',
        ):
            lines = software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines(
                [licensable_product],
                None,
            )
            rows = get_report_rows(lines)
            self.assertEqual(1, len(rows))

            component_fields = [field for row in rows for field in row if field.header == 'Component']
            self.assertEqual(1, len(component_fields))

            component_field = component_fields[0]
            self.assertIsNotNone(component_field.model_id)
            self.assertEqual('weblogic server', component_field.value)

            version_fields = [field for row in rows for field in row if field.header == 'Version']
            self.assertEqual(1, len(version_fields))

            version_field = version_fields[0]
            self.assertIsNone(version_field.model_id)
            self.assertIsNone(version_field.value)

        software_component1 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='1.3.10')
        self.db.save_relation(product1, relations.Covers(), software_component1)
        with self.subTest(
            'Licensable product with covered product that covers a software component results in lines with version from software component',
        ):
            lines = software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines(
                [licensable_product],
                None,
            )
            rows = get_report_rows(lines)
            self.assertEqual(1, len(rows))
            version_fields = [field for row in rows for field in row if field.header == 'Version']
            version_field = version_fields[0]
            self.assertIsNotNone(version_field.model_id)
            self.assertIsNotNone(version_field.value)

        licensable_product2 = products_factories.SoftwareProductFactory(name='WBL_EE')
        product2 = products_factories.SoftwareProductFactory(name='weblogic serverino')
        self.db.save_relation(licensable_product2, relations.Covers(), product2)
        software_component2 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version=None)
        self.db.save_relation(product2, relations.Covers(), software_component2)

        with self.subTest(
            'Licensable product with covered products that covers a software component with no version results in normalized component name and blank version in subline',
        ):
            lines = software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines(
                [licensable_product2],
                None,
            )
            rows = get_report_rows(lines)
            self.assertEqual(1, len(rows))

            component_fields = [field for row in rows for field in row if field.header == 'Component']
            self.assertEqual(1, len(component_fields))

            component_field = component_fields[0]
            self.assertIsNotNone(component_field.model_id)
            self.assertEqual('weblogic serverino', component_field.value)

            version_fields = [field for row in rows for field in row if field.header == 'Version']
            self.assertEqual(1, len(version_fields))

            version_field = version_fields[0]
            self.assertIsNone(version_field.model_id)
            self.assertIsNone(version_field.value)

        software_component3 = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='1.3.10')
        self.db.save_relation(product2, relations.Covers(), software_component3)

        with self.subTest(
            'Licensable product with covered products that cover multiple software components (one with a version) results in lines with version from software component that has a version',
        ):
            lines = software_deployment_details.SddReport(sheet_type='Complete').get_middleware_products_lines(
                [licensable_product],
                None,
            )
            rows = get_report_rows(lines)
            self.assertEqual(1, len(rows))
            version_fields = [field for row in rows for field in row if field.header == 'Version']
            version_field = version_fields[0]
            self.assertIsNotNone(version_field.model_id)
            self.assertIsNotNone(version_field.value)

    def test_get_core_factor_for_report(self):
        cpu = None
        with self.subTest('Cpu does not exist, cannot determine core factor'):
            self.assertEqual(
                software_deployment_details.get_core_factor_for_report(cpu),
                {'value': None, 'conflicted': False, 'default': False},
            )

        cpu = tangible_factories.ConsolidatedCpuFactory(family=None, number_of_cores=1)
        with self.subTest('Cpu without a family, but is single core'):
            self.assertEqual(
                software_deployment_details.get_core_factor_for_report(cpu),
                {'value': 1, 'conflicted': False, 'default': False},
            )

        cpu = tangible_factories.ConsolidatedCpuFactory(family=None, number_of_cores=None)
        with self.subTest('Cpu without family and unknown number of cores, results in default core factor'):
            self.assertEqual(
                software_deployment_details.get_core_factor_for_report(cpu),
                {'value': 0.5, 'conflicted': False, 'default': True},
            )

        cpu = tangible_factories.ConsolidatedCpuFactory(_conflicts=['number_of_cores'], number_of_cores=None)
        with self.subTest('Cpu with unresolved conflict for number of cores, can not determine core factor'):
            self.assertEqual(
                software_deployment_details.get_core_factor_for_report(cpu),
                {'value': None, 'conflicted': True, 'default': False},
            )

    def assert_valid_report(self, report):
        """Assert if the generated report is valid."""
        with ExcelReport('test_report.xlsx', use_defaults=False) as test_report:
            test_report.add_styled_nested_data_sheet(**report, name='test_sheet')

    def assert_equal_fields(self, report, **kwargs):
        """Assert if the fields generated in the report are as expected.

        Args:
            report (dict): dictionary with 'data' and 'header' keys with ReportField and ReportGroup objects generated via
                get_software_deployment_details_report() function.
            kwargs (dict): dictionary of field names and expected values.

        Raises:
            ValueError: raised when a key (column header name) used in kwargs is not found in the report.
            AssertionError: raised when the value of the field is not equal to expected value.

        """
        columns_headers = set(get_report_headers(report['header']))

        for key in kwargs:
            if key not in columns_headers:
                raise ValueError(f'{key} is not a valid column header')

        report_rows = get_report_rows(report['data'])
        self.maxDiff = None

        expected_rows = [
            {key: value for key, value in zip(kwargs.keys(), row, strict=True)}
            for row in zip(*kwargs.values(), strict=True)
        ]
        actual_rows = get_rows_as_dicts(report_rows, list(kwargs.keys()))

        row_mapping = {}

        try:
            # Check if everything is equal
            self.assertEqual(expected_rows, actual_rows)
        except AssertionError:
            try:
                # Check if the expected rows are there, but perhaps in a different order
                self.assertCountEqual(expected_rows, actual_rows)
            except AssertionError:
                for column_header in columns_headers:
                    expected_cells = kwargs.get(column_header)
                    report_cells = get_fields_values(report_rows, column_header)

                    with self.subTest(column_header=column_header):
                        try:
                            self.assertEqual(expected_cells, report_cells)
                        except AssertionError as error:
                            # Catch and raise again without causes to keep the error focused and clear
                            raise error from None
            else:
                # Do not report lines already in correct location
                correct_location = [
                    line_number
                    for line_number, (expected_row, actual_row) in enumerate(
                        zip(expected_rows, actual_rows, strict=True),
                    )
                    if expected_row == actual_row
                ]
                for expected_row_number, expected_row in enumerate(expected_rows):
                    if expected_row_number in correct_location:
                        continue
                    actual_row_number = next(
                        actual_row_number
                        for actual_row_number, actual_row in enumerate(actual_rows)
                        if (
                            actual_row_number not in [*correct_location, *row_mapping.values()]
                            and expected_row == actual_row
                        )
                    )
                    row_mapping[expected_row_number] = actual_row_number

        if row_mapping:
            self.fail(f'All expected rows exist, but in a different order, expected - actual mapping: {row_mapping}')


def get_report_headers(report_headers):
    """Gets all ReportFields headers.

    Args:
        report_headers (list): list of ReportFields and ReportGroups with headers in the report

    Returns:
        list: all header names for all ReportFields

    """
    report_field_headers = []
    for item in report_headers:
        if isinstance(item, ReportField):
            report_field_headers.append(item.header)
        elif isinstance(item, ReportGroup):
            report_field_headers.extend(get_report_headers(item.fields))

    return report_field_headers


def get_report_rows(lines, row=None, rows=None):
    """Get flattened report rows from list of lines (each line is dictionary, which by it structure, can contain multiple rows).

    Args:
        lines (list): list of lines (dictionaries) with report data.
        row (list, optional): list of ReportFields. Used recuresively to save ReportFields in case of nested data.
            Defaults to None.
        rows (list, optional): list of multiple rows. Used recuresively to save ReportFields in case of nested data.
            Defaults to None.

    Returns:
        list: list of all rows from software deployment details report. Each row contains ReportFields with values.
            Empty cells are ignored.

    """
    if row is None:
        row = []
    if rows is None:
        rows = []

    for line in lines:
        current_row = [*flatten_report_groups(line['data']), *row]

        # FIXME: For now ignore subtotal lines in tests
        if any(field.header == 'Line Type' and field.value == 'Subtotal' for field in current_row):
            continue

        if line.get('children', []):
            get_report_rows(line['children'], current_row, rows)
        else:
            rows.append(current_row)

    return rows


def get_rows_as_dicts(rows, requested_header):
    """Get all ReportField values for requested software deployment details report column header.

    Args:
        rows (list): list of all rows with ReportField objects from software doployment details report.
        requested_header (list[str]): requested column header names for which we want to get fields values.

    Returns:
        list[dict]: list of dicts with headers as keys and corresponding field values as values.

    """
    return [
        {
            header: next((field.value for field in row if field.header == header and field.value != ''), None)
            for header in requested_header
        }
        for row in rows
    ]


def get_fields_values(rows, requested_header):
    """Get all ReportField values for requested software deployment details report column header.

    Args:
        rows (list): list of all rows with ReportField objects from software doployment details report.
        requested_header (str): requested column header name for which we want to get fields values.

    Returns:
        list: list of all values for chosen header.
        None: if list is empty or if it contains only None values.

    """
    values = [
        next((field.value for field in row if field.header == requested_header and field.value != ''), None)
        for row in rows
    ]

    if values and set(values) != {None}:
        return values
