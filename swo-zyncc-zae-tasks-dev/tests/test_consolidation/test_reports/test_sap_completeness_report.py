# %%
from unittest import mock

from taskrunner.test.utils import SimpleArangoZaeTestCase

from consolidation.reports.sap_completeness_report import generate_sap_completeness_report, run


class TestSapCompletenessReport(SimpleArangoZaeTestCase):
    @mock.patch('consolidation.reports.sap_completeness_report.ExcelReport')
    @mock.patch('consolidation.reports.sap_completeness_report.get_sap_completeness_stats')
    def test_generate_sap_completeness_report(self, mock_stats, mock_excel):
        mock_stats.return_value = {'data': [], 'header': []}
        mock_report = mock_excel.return_value.__enter__.return_value

        generate_sap_completeness_report()

        mock_excel.assert_called_once_with('1_sap_completeness_report.xlsx')
        mock_report.add_cover_sheet.assert_called_once_with(show_index=True)
        mock_report.add_styled_nested_data_sheet.assert_called_once()
        kwargs = mock_report.add_styled_nested_data_sheet.call_args.kwargs
        self.assertEqual(kwargs['name'], 'SAP ERP Completeness Report')
        self.assertFalse(kwargs['show_branding'])
        self.assertTrue(kwargs['row_height_20'])
        self.assertTrue(kwargs['index_description'])

    @mock.patch('consolidation.reports.sap_completeness_report.generate_sap_completeness_report')
    def test_run(self, mock_generate):
        self.assertEqual(run(), {'file~1_sap_completeness_report.xlsx': True})
        mock_generate.assert_called_once_with()
