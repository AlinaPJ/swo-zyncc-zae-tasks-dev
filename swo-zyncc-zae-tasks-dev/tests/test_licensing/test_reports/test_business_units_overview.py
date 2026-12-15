# %%
from types import SimpleNamespace
from unittest.mock import patch

from taskrunner.test.utils import ZaeTestCase

from licensing.metrics import MetricCategory
from licensing.reports import business_units_overview, required_licenses


def get_headers(report):
    return [field.header for field in report['header']]


class BusinessUnitsDetailsTest(ZaeTestCase):
    def test_details_has_required_licenses_details_columns(self):
        required_licenses_headers = get_headers(required_licenses.get_required_license_details({}))
        business_units_headers = get_headers(business_units_overview.get_business_units_details([]))

        self.assertEqual(['Business Unit', *required_licenses_headers], business_units_headers)


class AnnotatedRequiredLicensesTest(ZaeTestCase):
    @staticmethod
    def get_business_units(tags_per_machine):
        required_license = SimpleNamespace(
            publisher='oracle',
            chosen_metric='ORACLE_LINUX_KVM_SUB_CAPACITY',
            quantifier='PROC',
            quantity=2,
        )
        licenses_by_product = {
            ('oracle database', 'enterprise', 'grouper'): {
                'allocated_metric': MetricCategory.PROC,
                MetricCategory.PROC: required_license,
                MetricCategory.NUP: None,
            },
        }
        # Tags of all machines of the products quantified by the required license
        tags = [
            SimpleNamespace(key='business_unit', value=value, provided=provided)
            for machine_tags in tags_per_machine
            for value, provided in machine_tags
        ]

        with (
            patch.object(business_units_overview.db, 'get_related', return_value=tags) as get_related,
            patch.object(business_units_overview, 'get_licensable_unit_identifier', return_value='grouper'),
        ):
            (annotated,) = business_units_overview.get_annotated_required_licenses(licenses_by_product)

        get_related.assert_called_once_with(required_license, business_units_overview.path_to_tag)
        return annotated['business_unit']

    def test_business_units_of_all_machines_are_merged(self):
        business_unit = self.get_business_units([[('b', True)], [('a', True)], [('a', True)]])

        self.assertEqual('a, b', business_unit)

    def test_provided_business_units_are_preferred(self):
        business_unit = self.get_business_units([[('a', True), ('b', False)], [('c', False)]])

        self.assertEqual('a', business_unit)

    def test_no_business_unit_is_empty(self):
        self.assertEqual('', self.get_business_units([[]]))
