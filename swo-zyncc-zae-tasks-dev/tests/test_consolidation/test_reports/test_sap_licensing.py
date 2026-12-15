# %%
from unittest import mock

from taskrunner.test.utils import SimpleArangoZaeTestCase

from consolidation.reports.sap_licensing import generate_sap_licensing_report


class TestSapLicensingReport(SimpleArangoZaeTestCase):
    @mock.patch('consolidation.reports.sap_licensing.ExcelReport')
    @mock.patch('consolidation.reports.sap_licensing.get_sap_systems_overview')
    @mock.patch('consolidation.reports.sap_licensing.get_sap_licensing_overview')
    def test_generate_sap_licensing_report(self, mock_licensing, mock_systems, mock_excel):
        mock_licensing.return_value = {'data': [], 'header': []}
        mock_systems.return_value = {'data': [], 'header': []}
        mock_report = mock_excel.return_value.__enter__.return_value

        generate_sap_licensing_report()

        mock_excel.assert_called_once_with('4_sap_licensing.xlsx', use_cell_variants=False)
        mock_report.add_cover_sheet.assert_called_once_with(show_index=True)
        sheets = mock_report.add_styled_data_sheet.call_args_list
        self.assertEqual([call.kwargs['name'] for call in sheets], ['Overview', 'SAP Systems'])
        for call in sheets:
            self.assertFalse(call.kwargs['show_branding'])
            self.assertTrue(call.kwargs['row_height_20'])
            self.assertTrue(call.kwargs['index_description'])
