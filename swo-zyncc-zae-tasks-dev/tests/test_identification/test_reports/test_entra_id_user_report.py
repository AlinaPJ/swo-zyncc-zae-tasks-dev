# %%
import datetime
import posixpath
import tempfile
import unittest
import zipfile

from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from xml.etree import ElementTree

import openpyxl

from zae_data_models import relations

from taskrunner.task_utils.reporting import ExcelReport, ReportField, ReportGroup
from taskrunner.test.factories import (
    infrastructure_factories,
)
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from identification.reports import entra_id_user_report
from identification.reports.entra_id_user_report import (
    create_power_bi_sheet,
    get_optimization_category_name_formula,
    get_shared_computer_activation_values,
)
from identification.reports.entra_id_user_report_utils.mappings import COLUMN_MAPPINGS, ROW_MAPPINGS, SheetName


class TestGenerateEntraIdUserReport(ZaeTestCase):
    def test_cover_branding_and_shifted_references(self):
        creator_names = (
            'create_optimization_details_sheet',
            'create_ao_accounts_sheet',
            'create_ao_365_distribution_sheet',
            'create_licenses_sheet',
            'create_o365_apps_sheet',
            'create_exo_sheet',
            'create_onedrive_sheet',
            'create_sharepoint_sheet',
            'create_project_sheet',
            'create_visio_sheet',
            'create_phone_sheet',
            'create_power_bi_sheet',
            'create_copilot_sheet',
            'create_optimization_probability_sheet',
            'create_optimization_overview_sheet',
            'create_pricing_sheet',
            'create_license_group_pricing_sheet',
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.xlsx'
            with (
                mock.patch.object(entra_id_user_report, 'ExcelReport', side_effect=lambda _: ExcelReport(str(path))),
                mock.patch.multiple(
                    entra_id_user_report,
                    **{name: mock.DEFAULT for name in creator_names},
                ) as creators,
            ):
                for creator in creators.values():
                    creator.return_value = {
                        'header': [ReportField('Name')],
                        'data': [[ReportField('Name', value='Example')]],
                    }
                creators['create_optimization_details_sheet'].return_value = {
                    'header': [ReportField('Display name'), ReportGroup('Group', ReportField('Detail'))],
                    'data': [
                        [ReportField('Display name', value='Example'), ReportGroup('Group', ReportField('Detail'))],
                    ],
                }
                entra_id_user_report.generate_entra_id_user_report()

            workbook = openpyxl.load_workbook(path)
            self.assertEqual('Cover', workbook.sheetnames[0])
            self.assertEqual(SheetName.OPTIMIZATION_OVERVIEW, workbook.sheetnames[1])
            self.assertEqual('Cover', workbook.active.title)
            self.assertEqual({'Cover', *SheetName}, set(workbook.sheetnames))
            cover = workbook['Cover']
            data_sheet_names = workbook.sheetnames[1:]
            for row, sheet_name in enumerate(data_sheet_names, start=10):
                self.assertEqual(sheet_name, cover[f'B{row}'].value)
                self.assertEqual(f"'{sheet_name}'!A1", cover[f'B{row}'].hyperlink.location)
                self.assertEqual('\u25c4', workbook[sheet_name]['A1'].value)
                self.assertEqual("'Cover'!A1", workbook[sheet_name]['A1'].hyperlink.location)
            self.assertEqual('Customer:', cover['B6'].value)
            self.assertIsNone(cover['D6'].value)
            self.assertEqual('Date:', cover['B7'].value)
            self.assertEqual('Tab', cover['B9'].value)
            for sheet in workbook.worksheets[1:]:
                self.assertEqual(15.0, sheet.row_dimensions[1].height)
                self.assertNotEqual(72, sheet.row_dimensions[2].height)
            self.assertEqual('Display name', workbook[SheetName.OPTIMIZATION_DETAILS]['B2'].value)
            self.assertEqual('Detail', workbook[SheetName.OPTIMIZATION_DETAILS]['C3'].value)
            self.assertEqual('Name', workbook[SheetName.LICENSES]['B2'].value)

            ratio = workbook[SheetName.AO_USER_FUNCTIONAL]
            for label, row in ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL].items():
                self.assertEqual(label, ratio[f'B{row}'].value)
            users_row = ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Users']
            functionals_row = ROW_MAPPINGS[SheetName.AO_USER_FUNCTIONAL]['Functionals']
            self.assertIn(f'C{users_row}', ratio[f'C{functionals_row}'].value)

            parameters = workbook[SheetName.PARAMETERS]
            for key, row in ROW_MAPPINGS[SheetName.PARAMETERS].items():
                label = 'Copilot usage included' if key == 'Copilot Phone usage included' else key
                self.assertEqual(label, parameters[f'B{row}'].value)
                self.assertIsNotNone(
                    parameters[f'{COLUMN_MAPPINGS[SheetName.PARAMETERS]["Parameter value"]}{row}'].value,
                )
            workbook.close()

            with zipfile.ZipFile(path) as archive:
                sheet_relationships = ElementTree.fromstring(  # noqa: S314
                    archive.read('xl/worksheets/_rels/sheet1.xml.rels'),
                )
                drawing_target = next(
                    relation.attrib['Target']
                    for relation in sheet_relationships
                    if relation.attrib['Type'].endswith('/drawing')
                )
                cover_drawing_path = posixpath.normpath(posixpath.join('xl/worksheets', drawing_target)).lstrip('/')
                drawings = [
                    name
                    for name in archive.namelist()
                    if name.startswith('xl/drawings/drawing') and name.endswith('.xml')
                ]
                for drawing_path in drawings:
                    drawing = ElementTree.fromstring(archive.read(drawing_path))  # noqa: S314
                    self.assertEqual(2 if drawing_path == cover_drawing_path else 0, len(drawing.findall('.//{*}pic')))
                chart = ElementTree.fromstring(archive.read('xl/charts/chart1.xml'))  # noqa: S314
                chart_formulas = [element.text.replace('$', '') for element in chart.findall('.//{*}f')]
                self.assertIn(f"'{SheetName.AO_USER_FUNCTIONAL}'!B{users_row}:B{functionals_row}", chart_formulas)
                self.assertIn(f"'{SheetName.AO_USER_FUNCTIONAL}'!C{users_row}:C{functionals_row}", chart_formulas)


class TestEntraIdUserReport(ArangoZaeTestCase):
    def test_get_shared_computer_activation_values(self):
        entra_id_account = infrastructure_factories.ConsolidatedEntraIdAccountFactory()
        with self.subTest('entra id account with no usage'):
            is_sca, last_activation_date = get_shared_computer_activation_values(
                entra_id_account,
                'the software we want',
            )
            self.assertIsNone(is_sca)
            self.assertIsNone(last_activation_date)

        usage = infrastructure_factories.ConsolidatedUsageFactory(name='random usage')
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='random software',
        )
        self.db.save_relation(entra_id_account, relations.Creates(), usage)
        self.db.save_relation(usage, relations.Accesses(), software)

        with self.subTest('entra id account with usage but not the right kind of usage or software'):
            is_sca, last_activation_date = get_shared_computer_activation_values(
                entra_id_account,
                'the software we want',
            )
            self.assertIsNone(is_sca)
            self.assertIsNone(last_activation_date)

        usage = infrastructure_factories.ConsolidatedUsageFactory(
            name='shared computer activation',
            shared_computer_activation=True,
            last_activation_date=datetime.datetime(
                2020,
                1,
                1,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
        )
        self.db.save_relation(entra_id_account, relations.Creates(), usage)

        with self.subTest('entra id account with the right usage but not the right software'):
            is_sca, last_activation_date = get_shared_computer_activation_values(
                entra_id_account,
                'the software we want',
            )
            self.assertIsNone(is_sca)
            self.assertIsNone(last_activation_date)

        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='the software we want',
        )
        self.db.save_relation(usage, relations.Accesses(), software)

        with self.subTest('entra id account with the right usage and software'):
            is_sca, last_activation_date = get_shared_computer_activation_values(
                entra_id_account,
                'the software we want',
            )
            self.assertTrue(is_sca)
            self.assertIsNotNone(last_activation_date)


class TestCreatePowerBiSheet(unittest.TestCase):
    @mock.patch.object(entra_id_user_report, 'get_max_report_refresh_date', return_value=None)
    @mock.patch.object(entra_id_user_report, 'get_active_license_product_names', return_value=['PwrBi'])
    @mock.patch.object(entra_id_user_report, 'active_license_exists', return_value=True)
    @mock.patch.object(entra_id_user_report, 'get_individual_from_account', return_value=None)
    @mock.patch.object(entra_id_user_report, 'db')
    def test_prefers_power_bi_last_activity_usage_for_activity_count_and_date(
        self,
        mock_db,
        _mock_get_individual,
        _mock_active_license_exists,
        _mock_get_active_license_product_names,
        _mock_get_max_report_refresh_date,
    ):
        audit_usage = SimpleNamespace(
            last_activity_date=datetime.datetime(2026, 9, 24),
            _related={
                entra_id_user_report.paths.TO_RAW_DATA: [
                    type('RawData', (), {'__table__': 'audit_file'})(),
                ],
            },
        )
        last_activity_usage = SimpleNamespace(
            last_activity_date=datetime.datetime(2026, 9, 20),
            _related={
                entra_id_user_report.paths.TO_RAW_DATA: [
                    type(
                        'RawData',
                        (),
                        {'__table__': 'power_bi_last_activity', 'records_sampled': 109},
                    )(),
                ],
            },
        )
        entra_id_account = SimpleNamespace(
            display_name='Power BI User',
            principal_name='powerbi.user@example.com',
            _related={
                entra_id_user_report.path_from_entra_id_to_products: [object()],
            },
        )
        mock_db.all_iter.return_value = [entra_id_account]
        mock_db.get_related.return_value = [audit_usage, last_activity_usage]

        sheet = create_power_bi_sheet()

        self.assertEqual(1, len(sheet['data']))
        row = {field.header: field.value for field in sheet['data'][0]}
        self.assertEqual('standalone', row['License Type'])
        self.assertEqual(109, row['# Activities'])
        self.assertEqual(1, row['Power BI activity'])
        self.assertEqual('20/09/2026', row['Last activity date'])


# Minimal column mapping — column letters only, no database required.
_MOCK_MAPPING = {
    'Disabled': 'A',
    'Created < 90 Days': 'B',
    'Mailbox Type': 'C',
    'Account Category': 'D',
    'Last Entra Login': 'E',
    'O365 Usage': 'F',
    'O365 Downgrade': 'G',
    'Visio': 'H',
    'Project': 'I',
    'Days Since Creation': 'J',
    'Duplicate Licensing': 'K',
}


class TestGetOptimizationCategoryNameFormula(unittest.TestCase):
    def _formula(self):
        return get_optimization_category_name_formula(_MOCK_MAPPING).format(row=2)

    def test_downgrade_branch_uses_mid_wrapping(self):
        formula = self._formula()
        self.assertIn('"Potential downgrade: " & MID(', formula)

    def test_downgrade_branch_no_trailing_separator(self):
        # Old suffix pattern "Visio & " / "Project & " would leave trailing " & "
        formula = self._formula()
        self.assertNotIn('"Visio & "', formula)
        self.assertNotIn('"Project & "', formula)

    def test_downgrade_branch_mid_closing_args_present(self):
        formula = self._formula()
        self.assertIn('4, 1000)', formula)

    def test_else_branch_double_licensed_not_duplicated(self):
        # "Double licensed" must not appear directly adjacent to itself
        formula = self._formula()
        self.assertNotIn('"Double licensed""Double licensed"', formula)

    def test_else_branch_no_outer_trailing_duplicate_append(self):
        # After the fix, the outer-level trailing IF for "Double licensed" must be gone;
        # only the innermost IF branch handles it.
        formula = self._formula()
        # The formula should contain "Double licensed" exactly as many times as there
        # are combination branches (the 3 nested-IF branches + 1 standalone fallthrough).
        self.assertEqual(formula.count('Double licensed'), 4)


class TestCreatePivotTable(unittest.TestCase):
    def _make_sheet(self):
        from types import SimpleNamespace

        sheet = SimpleNamespace()
        sheet._start_row = 1
        sheet._end_row = 100
        sheet._column_offset = 1
        return sheet

    def _single_field(self):
        from identification.reports.entra_id_user_report import PivotTableField, SummarisationMethod

        return [
            PivotTableField(
                source_column_name='Account Type',
                pivot_table_column_name='Total',
                summarise_by=SummarisationMethod.COUNT,
            ),
        ]

    def test_line_count_equals_n_extra_rows_plus_one(self):
        from identification.reports.entra_id_user_report import create_pivot_table

        for n in (5, 10, 25):
            with self.subTest(n=n):
                result = create_pivot_table(
                    self._make_sheet(),
                    'T',
                    ['Account Type'],
                    self._single_field(),
                    n_extra_rows=n,
                )
                self.assertEqual(len(result['data']), n + 1)

    def test_no_spill_formula_in_row_columns(self):
        # Spill formulas block Excel sort; each row must return a scalar via INDEX
        from identification.reports.entra_id_user_report import create_pivot_table

        result = create_pivot_table(
            self._make_sheet(),
            'T',
            ['Account Type'],
            self._single_field(),
        )
        for line in result['data'][1:]:  # skip blank row
            self.assertNotIn('=FILTER(UNIQUE(', repr(line))
            self.assertNotIn('=UNIQUE(', repr(line))

    def test_each_data_row_has_sequential_index_formula(self):
        from identification.reports.entra_id_user_report import create_pivot_table

        n = 5
        result = create_pivot_table(
            self._make_sheet(),
            'T',
            ['Account Type'],
            self._single_field(),
            n_extra_rows=n,
        )
        for expected_row_idx, line in enumerate(result['data'][1:], start=1):
            line_repr = repr(line)
            self.assertIn('IFERROR(INDEX(', line_repr)
            self.assertIn(f',{expected_row_idx},1)', line_repr)

    def test_multi_column_pivot_rows_reference_correct_col_indexes(self):
        from identification.reports.entra_id_user_report import PivotTableField, SummarisationMethod, create_pivot_table

        fields = [
            PivotTableField(
                source_column_name='User Principal Name',
                pivot_table_column_name='Total',
                summarise_by=SummarisationMethod.COUNT,
            ),
        ]
        result = create_pivot_table(
            self._make_sheet(),
            'T',
            ['Optimization Family', 'Probability'],
            fields,
            n_extra_rows=3,
        )
        for line in result['data'][1:]:
            line_repr = repr(line)
            # column index 1 for 'Optimization Family', column index 2 for 'Probability'
            self.assertIn(',1)', line_repr)
            self.assertIn(',2)', line_repr)
