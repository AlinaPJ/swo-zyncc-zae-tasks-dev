# %%
import datetime

from unittest import mock

from zae_data_models import relations

from taskrunner.task_utils.reporting import ReportField
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation.reports.sap_engine_information import (
    SapReportFields,
    generate_sap_licensing_report,
    get_all_lut_sap_engines_information,
    get_sap_engine_information,
)
from transformations.lookup_tables.sap.engines import SAP_ENGINES
from transformations.utils import IGNORED


class TestSapEngineInformation(ArangoZaeTestCase):
    def test_sap_report_fields_enum(self):
        """Test that SapReportFields enum creates proper ReportField objects."""
        # Test header creation
        header = SapReportFields.APPLICATION.header()
        self.assertIsInstance(header, ReportField)
        self.assertEqual(header.header, 'Software Solutions / Packages')

        # Test cell creation
        cell = SapReportFields.APPLICATION.cell('SAP ERP')
        self.assertIsInstance(cell, ReportField)
        self.assertEqual(cell.header, 'Software Solutions / Packages')
        self.assertEqual(cell.value, 'SAP ERP')
        self.assertEqual(cell.required, False)

    def test_get_all_lut_sap_engines_information(self):
        """Test lookup table information generation."""
        result = get_all_lut_sap_engines_information()

        # Check structure
        self.assertIn('data', result)
        self.assertIn('header', result)

        # Check header
        header = result['header']
        expected_headers = [
            'Engine ID',
            'Name of Metric',
            'Software Solutions / Packages',
            'Description of Metric',
            'Product Description',
            'Relevant Y/N',
            'Threshold Value',
            'SAP Notes',
            'Component',
            'Other Licensing Information',
            'Other Information',
        ]
        actual_headers = [field.header for field in header]
        self.assertEqual(actual_headers, expected_headers)

        # Check data lines
        lines = result['data']
        non_ignored_engines = [k for k, v in SAP_ENGINES.items() if v != IGNORED]
        self.assertEqual(len(lines), len(non_ignored_engines))

        # Check first line structure
        if lines:
            first_line = lines[0]
            self.assertEqual(len(first_line), len(header))
            for field in first_line:
                self.assertIsInstance(field, ReportField)

    def test_get_all_lut_sap_engines_information_ignores_ignored_entries(self):
        """Test that IGNORED entries are filtered out."""
        result = get_all_lut_sap_engines_information()
        lines = result['data']

        # Extract engine IDs from result
        engine_ids = [line[0].value for line in lines]  # First field is ENGINE_ID

        # Check that no IGNORED engines are included
        for engine_id, engine_value in SAP_ENGINES.items():
            if engine_value == IGNORED:
                self.assertNotIn(engine_id, engine_ids)

    def test_get_report_line_with_instance_and_lookup(self):
        """Test report line generation with instance and lookup data."""
        engine = infrastructure_factories.ConsolidatedSapEngineFactory(
            unit='TEST_ENGINE',
            stat_system_generic_id='MEAS001',
        )
        usage1 = infrastructure_factories.ConsolidatedSapUsageFactory(
            counter=100,
            period_start_date=datetime.datetime(
                2023,
                1,
                1,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
            period_end_date=datetime.datetime(
                2023,
                12,
                31,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
        )
        usage2 = infrastructure_factories.ConsolidatedSapUsageFactory(
            counter=150,
            period_start_date=datetime.datetime(
                2023,
                6,
                1,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
            period_end_date=datetime.datetime(
                2023,
                12,
                31,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
        )
        instance = infrastructure_factories.ConsolidatedSapInstanceFactory(
            name='INST001',
        )
        system = infrastructure_factories.ConsolidatedSapSystemFactory(
            id='SYS001',
        )

        self.db.save_relation(
            usage1,
            relations.Accesses(),
            engine,
        )
        self.db.save_relation(
            usage2,
            relations.Accesses(),
            engine,
        )
        self.db.save_relation(
            instance,
            relations.Creates(),
            usage1,
        )
        self.db.save_relation(
            instance,
            relations.Creates(),
            usage2,
        )
        self.db.save_relation(
            system,
            relations.Has(),
            instance,
        )

        # Mock SAP_ENGINES lookup
        test_engine_data = {
            'product_name': 'Test Product',
            'metric': 'Test Metric',
            'metric_count_information': 'Test Description',
            'relevant': 'Y',
            'metric_count': '1000',
            'recommended_sap_notes': 'Note 123456',
            'component': 'TEST-COMP',
            'other_licensing_information': 'License Info',
            'other_information': 'Other Info',
        }

        with mock.patch.dict(SAP_ENGINES, {'TEST_ENGINE': test_engine_data}):
            result = get_sap_engine_information()['data'][0]

        # Verify structure
        self.assertIsInstance(result, list)
        self.assertTrue(len(result) >= 8)  # At least base fields

        # Check some key values
        system_id_field = next(field for field in result if field.header == 'System ID')
        self.assertEqual(system_id_field.value, 'SYS001')

        instance_id_field = next(field for field in result if field.header == 'Client ID')
        self.assertEqual(instance_id_field.value, 'INST001')

        measured_results_field = next(field for field in result if field.header == 'Measurement Count')
        self.assertEqual(measured_results_field.value, 100)

    def test_get_report_line_without_lookup_data(self):
        """Test report line generation without lookup data."""
        engine = infrastructure_factories.ConsolidatedSapEngineFactory(
            unit='UNKNOWN_ENGINE',
        )
        usage = infrastructure_factories.ConsolidatedSapUsageFactory()
        instance = infrastructure_factories.ConsolidatedSapInstanceFactory(
            name='INST001',
        )
        system = infrastructure_factories.ConsolidatedSapSystemFactory()

        self.db.save_relation(
            usage,
            relations.Accesses(),
            engine,
        )
        self.db.save_relation(
            instance,
            relations.Creates(),
            usage,
        )
        self.db.save_relation(
            system,
            relations.Has(),
            instance,
        )

        with mock.patch.dict(SAP_ENGINES, {}, clear=True):
            result = get_sap_engine_information()['data'][0]

        # Should have base fields only (7 fields)
        self.assertEqual(len(result), 7)

    def test_get_report_line_with_empty_usages(self):
        """Test report line generation with empty usages."""
        engine = infrastructure_factories.ConsolidatedSapEngineFactory(
            unit='TEST_ENGINE',
        )
        usage = infrastructure_factories.ConsolidatedSapUsageFactory(
            counter=None,
            period_start_date=datetime.datetime(
                2023,
                1,
                1,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
            period_end_date=datetime.datetime(
                2023,
                12,
                31,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
        )
        instance = infrastructure_factories.ConsolidatedSapInstanceFactory(
            name='INST001',
        )
        system = infrastructure_factories.ConsolidatedSapSystemFactory()

        self.db.save_relation(
            usage,
            relations.Accesses(),
            engine,
        )
        self.db.save_relation(
            instance,
            relations.Creates(),
            usage,
        )
        self.db.save_relation(
            system,
            relations.Has(),
            instance,
        )

        result = get_sap_engine_information()['data'][0]

        # Check that counters are None
        measured_results_field = next(field for field in result if field.header == 'Measurement Count')
        self.assertIsNone(measured_results_field.value)

    @mock.patch('consolidation.reports.sap_engine_information.ExcelReport')
    @mock.patch('consolidation.reports.sap_engine_information.get_sap_engine_information')
    @mock.patch('consolidation.reports.sap_engine_information.get_all_lut_sap_engines_information')
    def test_generate_sap_licensing_report(self, mock_lut, mock_engine_info, mock_excel):
        """Test Excel report generation."""
        # Mock data
        mock_engine_info.return_value = {'instances': {'data': [], 'header': []}, 'engines': {'data': [], 'header': []}}
        mock_lut.return_value = {'data': [], 'header': []}

        # Mock Excel report
        mock_report = mock.Mock()
        mock_excel.return_value.__enter__.return_value = mock_report

        generate_sap_licensing_report()

        # Verify Excel report was created with correct sheets
        self.assertEqual(mock_report.add_styled_data_sheet.call_count, 3)

        # Check sheet names
        call_args = [call[1]['name'] for call in mock_report.add_styled_data_sheet.call_args_list]
        expected_sheets = ['Application Usage Count', 'Sum Application Usage', 'Engines overview']
        self.assertEqual(call_args, expected_sheets)

        mock_report.add_cover_sheet.assert_called_once_with(show_index=True)
        for call in mock_report.add_styled_data_sheet.call_args_list:
            self.assertFalse(call.kwargs['show_branding'])
            self.assertTrue(call.kwargs['row_height_20'])
            self.assertTrue(call.kwargs['index_description'])

    def test_sap_report_fields_completeness(self):
        """Test that all expected report fields are defined."""
        expected_fields = [
            'APPLICATION',
            'COMPONENT',
            'CONSOLIDATED_MEASUREMENT_RESULTS',
            'DEFINITION_OF_OBJECTS',
            'DESCRIPTION_OF_METRIC',
            'END_DATE',
            'ENGINE_ID',
            'ID',
            'INSTANCE_ID',
            'MEASUREMENT_COUNT',
            'MEAS_ID',
            'NAME_OF_METRIC',
            'OTHER_INFORMATION',
            'OTHER_LICENSING_INFORMATION',
            'PRODUCT_DESCRIPTION',
            'RELEVANT',
            'SAP_NOTES',
            'SHORT_DEFINITION',
            'START_DATE',
            'SYSTEM_ID',
            'THRESHOLD',
        ]

        actual_fields = [field.name for field in SapReportFields]
        self.assertEqual(set(actual_fields), set(expected_fields))

    def test_date_handling_in_report_line(self):
        """Test that dates are handled correctly in report line generation."""
        engine = infrastructure_factories.ConsolidatedSapEngineFactory(
            unit='TEST_ENGINE',
        )
        usage = infrastructure_factories.ConsolidatedSapUsageFactory(
            counter=100,
            period_start_date=datetime.datetime(
                2023,
                1,
                1,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
            period_end_date=datetime.datetime(
                2023,
                12,
                31,
                0,
                0,
                0,
                0,
                tzinfo=datetime.timezone(datetime.timedelta(0), 'utc'),
            ),
        )
        instance = infrastructure_factories.ConsolidatedSapInstanceFactory(
            name='INST001',
        )
        system = infrastructure_factories.ConsolidatedSapSystemFactory()

        self.db.save_relation(
            usage,
            relations.Accesses(),
            engine,
        )
        self.db.save_relation(
            instance,
            relations.Creates(),
            usage,
        )
        self.db.save_relation(
            system,
            relations.Has(),
            instance,
        )

        result = get_sap_engine_information()['data'][0]

        # Find date fields
        start_date_field = next(field for field in result if field.header == 'Start Date')
        end_date_field = next(field for field in result if field.header == 'End Date')

        self.assertEqual(start_date_field.value, usage.period_start_date)
        self.assertEqual(end_date_field.value, usage.period_end_date)
