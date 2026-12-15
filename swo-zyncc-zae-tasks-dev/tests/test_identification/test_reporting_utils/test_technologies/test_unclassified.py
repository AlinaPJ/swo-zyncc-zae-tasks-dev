# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.unclassified import UnclassifiedMachineTechnology


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


class TestGetUnclassifiedVirtualTechnologyMachinesLines(ZaeTestCase):
    @mock.patch(
        'identification.reporting_utils.technologies.unclassified.UnclassifiedMachineTechnology.'
        'get_unclassified_virtual_technology_machine_line',
    )
    @mock.patch('identification.reporting_utils.technologies.unclassified.db')
    def test_collects_lines_and_tracks_encountered_machines(self, mock_db, mock_get_line):
        machine_with_line = SimpleNamespace(_id='machine-with-line')
        machine_without_line = SimpleNamespace(_id='machine-without-line')
        report = SimpleNamespace(encountered_abstract_machines=set())

        mock_db.filter_iter.return_value = [machine_with_line, machine_without_line]
        mock_get_line.side_effect = [{'data': ['line']}, None]

        result = UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machines_lines(report)

        self.assertEqual([{'data': ['line']}], result)
        self.assertEqual({'machine-with-line', 'machine-without-line'}, report.encountered_abstract_machines)


class TestGetUnclassifiedMachinesLines(ZaeTestCase):
    @mock.patch(
        'identification.reporting_utils.technologies.unclassified.UnclassifiedMachineTechnology.'
        'get_unclassified_machine_line',
    )
    @mock.patch('identification.reporting_utils.technologies.unclassified.db')
    def test_collects_lines(self, mock_db, mock_get_line):
        machine_with_line = SimpleNamespace(_id='machine-with-line')
        machine_without_line = SimpleNamespace(_id='machine-without-line')
        report = SimpleNamespace(encountered_abstract_machines=set())

        mock_db.filter_iter.return_value = [machine_with_line, machine_without_line]
        mock_get_line.side_effect = [{'data': ['line']}, None]

        result = UnclassifiedMachineTechnology.get_unclassified_machines_lines(report)

        self.assertEqual([{'data': ['line']}], result)


class TestGetUnclassifiedVirtualTechnologyMachineLine(ZaeTestCase):
    @mock.patch(
        'identification.reporting_utils.technologies.unclassified.UnclassifiedMachineTechnology.'
        '_get_unclassified_virtual_technology_machine_line_microsoft',
    )
    def test_delegates_to_microsoft_implementation_for_microsoft_variant(self, mock_microsoft_impl):
        report = FakeMicrosoftReport()
        machine = SimpleNamespace()
        mock_microsoft_impl.return_value = {'data': ['microsoft-line']}

        result = UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machine_line(report, machine)

        self.assertEqual({'data': ['microsoft-line']}, result)
        mock_microsoft_impl.assert_called_once_with(report, machine)

    def test_returns_none_for_standard_variant_when_sheet_incomplete_and_no_related_lines(self):
        report = SimpleNamespace(
            is_microsoft_variant=False,
            sheet_type='Summary',
            get_sheet_related_lines=mock.Mock(return_value=[]),
        )
        machine = SimpleNamespace()

        result = UnclassifiedMachineTechnology.get_unclassified_virtual_technology_machine_line(report, machine)

        self.assertIsNone(result)
        report.get_sheet_related_lines.assert_called_once_with(machine)


class TestGetUnclassifiedMachineLine(ZaeTestCase):
    @mock.patch(
        'identification.reporting_utils.technologies.unclassified.UnclassifiedMachineTechnology.'
        '_get_unclassified_machine_line_microsoft',
    )
    def test_delegates_to_microsoft_implementation_for_microsoft_variant(self, mock_microsoft_impl):
        report = FakeMicrosoftReport()
        machine = SimpleNamespace()
        mock_microsoft_impl.return_value = {'data': ['microsoft-line']}

        result = UnclassifiedMachineTechnology.get_unclassified_machine_line(report, machine)

        self.assertEqual({'data': ['microsoft-line']}, result)
        mock_microsoft_impl.assert_called_once_with(report, machine)

    def test_returns_none_for_standard_variant_when_report_is_licensing_and_no_related_lines(self):
        report = SimpleNamespace(
            is_microsoft_variant=False,
            sheet_type='Complete',
            report='licensing',
            get_sheet_related_lines=mock.Mock(return_value=[]),
        )
        machine = SimpleNamespace()

        result = UnclassifiedMachineTechnology.get_unclassified_machine_line(report, machine)

        self.assertIsNone(result)

    def test_returns_none_for_standard_variant_when_sheet_incomplete_and_no_related_lines(self):
        report = SimpleNamespace(
            is_microsoft_variant=False,
            sheet_type='Summary',
            report=None,
            get_sheet_related_lines=mock.Mock(return_value=[]),
        )
        machine = SimpleNamespace()

        result = UnclassifiedMachineTechnology.get_unclassified_machine_line(report, machine)

        self.assertIsNone(result)
