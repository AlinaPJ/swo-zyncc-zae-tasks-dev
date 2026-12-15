# %%
import math

from zae_data_models import (
    relations,
)
from zae_data_models.licensing import QuantificationLevel

from taskrunner.task_utils.reporting import (
    extract_excluded_columns_from_header,
)
from taskrunner.test.factories import infrastructure_factories, licensing_factories, products_factories, tag_factories
from taskrunner.test.utils import ArangoZaeTestCase

from licensing.metrics import Metric, MetricCategory
from licensing.quantifiers import Quantifier
from licensing.reports import software_compliance_overview
from shared import consolidated_paths as paths

from tests.test_identification.test_reports.test_software_deployment_details import get_report_rows, get_rows_as_dicts


def get_sco_report_actual_rows(report, expected_headers):
    header, _ = extract_excluded_columns_from_header(report['header'])

    # Get the sub-headers from the headers for this report
    header_fields = [item.fields for item in header]
    sub_headers = [subfield.header for field in header_fields for subfield in field]

    if not set(expected_headers).issubset(set(sub_headers)):
        raise ValueError(f'Expected headers {expected_headers} not found in SCO report')

    ignored_rows = ['Total List Values', 'E-Business Discount 0%', 'Total Net Values']
    report_rows = get_report_rows(report['data'])
    rows = get_rows_as_dicts(report_rows, expected_headers)

    return [row for row in rows if row['Product Group'] not in ignored_rows]


class TestSoftwareComplianceOverview(ArangoZaeTestCase):
    def create_consumption_scenario(
        self,
        entitlement_quantity,
        total_consumption_quantity,
        required_license_quantity=10,
        no_of_required_licenses=3,
        business_units=None,
    ):
        """Helper method to create consumptions, required licenses, and potentially business unit related models for testing."""
        entitlement = licensing_factories.EntitlementSummaryFactory(
            level='full use',
            metric_definition=Metric.PHYSICAL_MACHINE_HOST,
            metric_extended=MetricCategory.PROC.value,
            quantity=entitlement_quantity,
            product_category='Oracle Database',
            product_group='Database Products',
            product_name='Database Enterprise Edition',
        )

        # Prepare to return the tags generated if business_units are provided.
        tags = [] if business_units else None

        for i in range(no_of_required_licenses):
            required_license = licensing_factories.RequiredLicenseFactory(
                chosen_metric=Metric.PHYSICAL_MACHINE_HOST,
                level=QuantificationLevel.VCENTER,
                quantifier=Quantifier.PROC.name,
                quantity=required_license_quantity,
                publisher='oracle',
                name='database',
                edition='enterprise',
            )
            consumption = licensing_factories.ConsumptionFactory(
                covered_required_quantity=required_license_quantity,
                total_allocated_entitled_quantity=total_consumption_quantity,
            )

            # Generate the necessary models and relations if business_units are provided.
            if business_units:
                software_product = products_factories.SoftwareProductFactory()
                machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
                tag = tag_factories.ConsolidatedTagFactory(
                    key='business_unit',
                    provided=True,
                    value=business_units[i % len(business_units)],
                )

                self.db.save_relation(required_license, relations.Quantifies(), software_product)
                self.db.save_relation(software_product, relations.BelongsTo(), machine)
                self.db.save_relation(tag, relations.AppliesTo(), machine)
                tags.append(tag)

            self.db.save_relation(entitlement, relations.Covers(), consumption)
            self.db.save_relation(consumption, relations.Covers(), required_license)

        return entitlement, tags

    def assert_equal_fields(self, report, expected_fields):
        expected_headers = list(expected_fields.keys())
        actual_rows = get_sco_report_actual_rows(report, expected_headers)

        # There should be only one row for the entitlement.
        self.assertEqual(len(actual_rows), 1)
        self.assertEqual(actual_rows[0], expected_fields)

    def test_discounts(self):
        keys = software_compliance_overview.DISCOUNTS.keys()
        self.assertEqual(sorted(keys), list(keys))

    def test_determine_discount(self):
        value_discount_combinations = [
            (-10, 0),
            (0, 0),
            (10, 0),
            (50_000, 0.05),
            (50_000.1, 0.1),
            (50_001, 0.1),
            (math.inf, 0.25),
        ]
        for value, discount in value_discount_combinations:
            with self.subTest(value=value):
                self.assertEqual(
                    discount,
                    software_compliance_overview.determine_discount(value),
                )

    def test_get_consumptions_by_entitlement(self):
        with self.subTest('No Entitlement/RequiredLicenses/Consumptions returns empty dict'):
            consumptions_by_entitlement = software_compliance_overview.get_consumptions_by_entitlement()
            self.assertEqual(consumptions_by_entitlement, {})

        entitlement = licensing_factories.EntitlementSummaryFactory(
            metric_definition=Metric.PHYSICAL_MACHINE_HOST,
            metric_extended=MetricCategory.PROC.value,
        )

        saved_consumptions = []

        for _ in range(2):
            required_license = licensing_factories.RequiredLicenseFactory(
                chosen_metric=Metric.PHYSICAL_MACHINE_HOST,
                level=QuantificationLevel.VCENTER,
                quantifier=Quantifier.PROC.name,
            )
            consumption = licensing_factories.ConsumptionFactory(
                covered_required_quantity=1,
                total_allocated_entitled_quantity=2,
            )
            self.db.save_relation(entitlement, relations.Covers(), consumption)
            self.db.save_relation(consumption, relations.Covers(), required_license)

            saved_consumptions.append(consumption)

        with self.subTest('Entitlements and RequiredLicenses linked with Consumptions return valid output'):
            consumptions_by_entitlement = software_compliance_overview.get_consumptions_by_entitlement()
            self.assertEqual(len(consumptions_by_entitlement), 1)

            for consumptions in consumptions_by_entitlement.values():
                self.assertEqual(consumptions, set(saved_consumptions))

        required_license = self.db.get_one_related(
            saved_consumptions[0],
            paths.ConsolidatedConsumption.to_required_license,
        )
        self.db.update(required_license._id, {'level': QuantificationLevel.CLUSTER})

        with self.subTest(
            'Entitlements and RequiredLicenses with only one Consumption at vCenter level returns valid output',
        ):
            consumptions_by_entitlement = software_compliance_overview.get_consumptions_by_entitlement()
            self.assertEqual(len(consumptions_by_entitlement), 1)

            for consumptions in consumptions_by_entitlement.values():
                self.assertEqual(consumptions, set(saved_consumptions[-1:]))

        self.db.bulk_delete([consumption._id for consumption in saved_consumptions])

        with self.subTest('Entitlements and RequiredLicenses not linked together returns empty dict'):
            consumptions_by_entitlement = software_compliance_overview.get_consumptions_by_entitlement()
            self.assertEqual(consumptions_by_entitlement, {})

    def test_business_units(self):
        # RequiredLicenses for multiple different business units consuming the same EntitlementSummary
        business_units = ['abc', 'def', 'ghi']

        _entitlement, tags = self.create_consumption_scenario(
            entitlement_quantity=100,
            total_consumption_quantity=200,
            business_units=business_units,
        )

        with self.subTest('Multiple business units for a single entitlement generates a valid report'):
            software_compliance_overview.SoftwareComplianceOverviewReport(
                sheet_type='SCO - Business Units',
            ).get_report()

        self.db.bulk_delete([tag._id for tag in tags[1:]])

        with self.subTest('Single business unit for a single entitlement generates a valid report'):
            software_compliance_overview.SoftwareComplianceOverviewReport(
                sheet_type='SCO - Business Units',
            ).get_report()

    def create_tagged_consumption(self, *business_units):
        """Create a consumption whose required license has a machine with a tag for each (value, provided) pair."""
        required_license = licensing_factories.RequiredLicenseFactory()
        consumption = licensing_factories.ConsumptionFactory()
        self.db.save_relation(consumption, relations.Covers(), required_license)

        for value, provided in business_units:
            software_product = products_factories.SoftwareProductFactory()
            machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
            tag = tag_factories.ConsolidatedTagFactory(key='business_unit', provided=provided, value=value)
            self.db.save_relation(required_license, relations.Quantifies(), software_product)
            self.db.save_relation(software_product, relations.BelongsTo(), machine)
            self.db.save_relation(tag, relations.AppliesTo(), machine)

        return consumption

    def test_business_units_are_combined(self):
        report = software_compliance_overview.SoftwareComplianceOverviewReport(sheet_type='SCO - Business Units')

        cases = {
            'No business units': ([], ''),
            'Single business unit': ([('abc', True)], 'abc'),
            'Multiple business units are combined': ([('def', True), ('abc', True)], 'abc, def'),
            'Provided business units win over non-provided': ([('abc', True), ('def', False)], 'abc'),
            'Non-provided business units are used without provided': ([('def', False), ('abc', False)], 'abc, def'),
        }
        for name, (business_units, expected) in cases.items():
            with self.subTest(name):
                consumption = self.create_tagged_consumption(*business_units)

                self.assertEqual(report.get_consumptions_by_business_unit({consumption}).keys(), {expected})
                self.assertEqual(report.get_all_business_units_in_consumptions({consumption}), expected)

        with self.subTest('Business units of multiple consumptions are combined'):
            consumptions = {
                self.create_tagged_consumption(('abc', True)),
                self.create_tagged_consumption(('def', True)),
            }

            self.assertEqual(report.get_all_business_units_in_consumptions(consumptions), 'abc, def')

    def test_consuming_less_than_entitled_to(self):
        self.create_consumption_scenario(
            entitlement_quantity=100,
            total_consumption_quantity=10,
        )
        report = software_compliance_overview.SoftwareComplianceOverviewReport(
            sheet_type='Software Compliance Overview',
        ).get_report()

        self.assert_equal_fields(
            report,
            {
                'Product Group': 'Database Products',
                'Quantity': 100,
                'Non-Compliance': 0,
                'Surplus Licenses': 90,
            },
        )

    def test_consuming_exactly_as_entitled_to(self):
        self.create_consumption_scenario(
            entitlement_quantity=100,
            total_consumption_quantity=100,
        )
        report = software_compliance_overview.SoftwareComplianceOverviewReport(
            sheet_type='Software Compliance Overview',
        ).get_report()

        self.assert_equal_fields(
            report,
            {
                'Product Group': 'Database Products',
                'Quantity': 100,
                'Non-Compliance': 0,
                'Surplus Licenses': 0,
            },
        )

    def test_consuming_more_than_entitled_to(self):
        self.create_consumption_scenario(
            entitlement_quantity=100,
            total_consumption_quantity=200,
        )
        report = software_compliance_overview.SoftwareComplianceOverviewReport(
            sheet_type='Software Compliance Overview',
        ).get_report()

        self.assert_equal_fields(
            report,
            {
                'Product Group': 'Database Products',
                'Quantity': 100,
                'Non-Compliance': 100,
                'Surplus Licenses': 0,
            },
        )

    def test_consuming_more_than_related_requiredlicenses(self):
        self.create_consumption_scenario(
            entitlement_quantity=100,
            total_consumption_quantity=100,
            no_of_required_licenses=12,
            required_license_quantity=100,
        )
        report = software_compliance_overview.SoftwareComplianceOverviewReport(
            sheet_type='Software Compliance Overview',
        ).get_report()

        self.assert_equal_fields(
            report,
            {
                'Product Group': 'Database Products',
                'Quantity': 100,
                'Non-Compliance': 0,
                'Surplus Licenses': 0,
            },
        )
