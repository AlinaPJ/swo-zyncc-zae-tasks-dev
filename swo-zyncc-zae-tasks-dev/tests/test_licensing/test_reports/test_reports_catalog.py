# %%
from functools import partial
from unittest import mock

from zae_data_models import licensing

from taskrunner.task_utils.reporting import (
    extract_excluded_columns_from_header,
    make_all_header_rows,
    make_column_indexes,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from identification.reports.software_deployment_details import SddReport
from licensing.metrics import LICENSABLE_UNIT_TYPES
from licensing.reports import business_units_overview, required_licenses
from licensing.reports.reports_catalog import REPORTS_CATALOG, SHEET_COLUMNS
from licensing.reports.software_compliance_overview import SoftwareComplianceOverviewReport


def get_sco_header(sheet_type):
    with mock.patch.object(SoftwareComplianceOverviewReport, 'get_line_items', return_value=[]):
        return SoftwareComplianceOverviewReport(sheet_type=sheet_type).get_report()['header']


def get_sdd_complete_header():
    return SddReport(
        sheet_type='Complete',
        level=licensing.QuantificationLevel.VCENTER,
        report='licensing',
    ).get_report()['header']


def get_header(get_sheet, data):
    return get_sheet(data)['header']


# Header of each SHEET_COLUMNS entry, built by the code that generates the report sheet
HEADERS_WITHOUT_DATABASE = {
    ('6_software_compliance_overview', 'SCO - Business Units'): partial(get_sco_header, 'SCO - Business Units'),
    ('6_software_compliance_overview', 'Software Compliance Overview'): partial(
        get_sco_header,
        'Software Compliance Overview',
    ),
    ('7_required_licenses', 'Required Licenses Details'): partial(
        get_header,
        required_licenses.get_required_license_details,
        {},
    ),
    ('7_required_licenses', 'Required Licenses by LU Type'): partial(
        get_header,
        required_licenses.get_required_license_by_licensable_unit_type,
        {},
    ),
    ('7_business_units_overview', 'Business Units Details'): partial(
        get_header,
        business_units_overview.get_business_units_details,
        [],
    ),
}
HEADERS_WITH_DATABASE = {
    ('6_software_deployment_details', 'Complete'): get_sdd_complete_header,
}


def get_catalog_sheets():
    for report in REPORTS_CATALOG['reports']:
        for sheet in report['sheets']:
            yield report['report_name'], sheet


def get_sheet_columns_key(report_name):
    """Return the SHEET_COLUMNS report a catalog report (or its variant) takes its columns from."""
    return max((key for key in SHEET_COLUMNS if report_name.startswith(key)), key=len, default=None)


class ReportsCatalogHeaderMixin:
    def assert_catalog_columns_match_report_header(self, headers):
        for (report_name, sheet_name), get_header in headers.items():
            with self.subTest(report=report_name, sheet=sheet_name):
                header, _ = extract_excluded_columns_from_header(get_header())
                # Same naming as the publishing mechanism uses when reading the Excel headers
                report_columns = {' | '.join(key) for key in make_column_indexes(header)}

                missing_columns = [
                    column for column in SHEET_COLUMNS[report_name][sheet_name] if column not in report_columns
                ]
                self.assertEqual(
                    [],
                    missing_columns,
                    f'Columns in licensing/reports/reports_catalog.py that the {report_name} report does not '
                    f'generate on sheet "{sheet_name}"',
                )

                header_row_counts = {
                    len(sheet['header_rows'])
                    for catalog_report_name, sheet in get_catalog_sheets()
                    if get_sheet_columns_key(catalog_report_name) == report_name and sheet['sheet_name'] == sheet_name
                }
                self.assertEqual({len(make_all_header_rows(header))}, header_row_counts)


class ReportsCatalogTest(ReportsCatalogHeaderMixin, ZaeTestCase):
    def test_reports_and_variants_use_sheet_columns(self):
        for report_name, sheet in get_catalog_sheets():
            if not sheet['columns']:
                continue
            with self.subTest(report=report_name, sheet=sheet['sheet_name']):
                sheet_columns_key = get_sheet_columns_key(report_name)
                self.assertIsNotNone(sheet_columns_key)
                self.assertEqual(SHEET_COLUMNS[sheet_columns_key][sheet['sheet_name']], sheet['columns'])

    def test_every_sheet_columns_entry_is_published_and_checked(self):
        published = {
            (get_sheet_columns_key(report_name), sheet['sheet_name'])
            for report_name, sheet in get_catalog_sheets()
            if sheet['columns']
        }
        sheet_columns = {
            (report_name, sheet_name) for report_name, sheets in SHEET_COLUMNS.items() for sheet_name in sheets
        }

        self.assertEqual(sheet_columns, published)
        self.assertEqual(sheet_columns, {*HEADERS_WITHOUT_DATABASE, *HEADERS_WITH_DATABASE})

    def test_catalog_columns_are_generated_by_reports(self):
        self.assert_catalog_columns_match_report_header(HEADERS_WITHOUT_DATABASE)

    def test_licensable_unit_types_list_every_unit_type(self):
        licensable_unit_types = {entry['key']: entry for entry in REPORTS_CATALOG['licensable_unit_types']}

        self.assertEqual([metric.name for metric in LICENSABLE_UNIT_TYPES], list(licensable_unit_types))
        for key, name, refers_to in [
            ('IBM_LPAR_HOST_SE_12', 'IBM lpar Host SE1-2', 'physical host'),
            ('IBM_LPAR_CPU_POOL', 'IBM lpar CPU Pool', 'CPU pool'),
            ('IBM_LPAR_NUP_PROC_25', 'IBM lpar 25 Named User Plus per Processor', 'LPAR'),
        ]:
            with self.subTest(key=key):
                self.assertEqual(
                    {'key': key, 'name': name, 'technology': 'IBM LPARs', 'refers_to': refers_to},
                    licensable_unit_types[key],
                )


class ReportsCatalogDatabaseTest(ReportsCatalogHeaderMixin, ArangoZaeTestCase):
    def test_catalog_columns_are_generated_by_reports(self):
        self.assert_catalog_columns_match_report_header(HEADERS_WITH_DATABASE)
