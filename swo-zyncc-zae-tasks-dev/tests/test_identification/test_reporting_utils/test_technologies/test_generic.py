# %%
from types import SimpleNamespace
from unittest import mock

from zae_data_models import infrastructure

from taskrunner.task_utils.reporting import ReportField
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.generic import GenericMachineTechnology
from shared import consolidated_paths as paths


class TestGenericVirtualizationMachinesLines(ZaeTestCase):
    @mock.patch('identification.reporting_utils.technologies.generic.db')
    def test_returns_no_lines_without_generic_configuration(self, mock_db):
        report = SimpleNamespace(encountered_abstract_machines=set())
        virtual_configuration = SimpleNamespace()
        mock_db.get_related_iter.return_value = []

        result = GenericMachineTechnology.get_generic_virtualization_machines_lines(
            report,
            [],
            virtual_configuration,
        )

        self.assertEqual([], result)
        mock_db.get_related_iter.assert_called_once()

    @mock.patch(
        'identification.reporting_utils.technologies.generic.GenericMachineTechnology.'
        'get_generic_virtualization_machine_line',
    )
    @mock.patch(
        'identification.reporting_utils.technologies.physical_machine.PhysicalMachineTechnology.get_physical_server_line',
    )
    @mock.patch('identification.reporting_utils.technologies.generic.db')
    def test_groups_rendered_guests_under_their_physical_host(
        self,
        mock_db,
        mock_get_physical_server_line,
        mock_get_generic_machine_line,
    ):
        host = SimpleNamespace(_id='host-id')
        guest = SimpleNamespace(_id='guest-id')
        report = SimpleNamespace(encountered_abstract_machines=set())
        virtual_configuration = SimpleNamespace()
        host_line = {'children': []}
        guest_line = {'data': ['guest']}

        mock_db.get_related_iter.side_effect = [[SimpleNamespace()], [guest]]
        mock_get_physical_server_line.return_value = host_line
        mock_get_generic_machine_line.return_value = guest_line

        result = GenericMachineTechnology.get_generic_virtualization_machines_lines(
            report,
            [host],
            virtual_configuration,
        )

        self.assertEqual([host_line], result)
        self.assertEqual([guest_line], host_line['children'])
        self.assertEqual({'host-id', 'guest-id'}, report.encountered_abstract_machines)
        mock_get_physical_server_line.assert_called_once_with(report, host, virtual_configuration)
        mock_get_generic_machine_line.assert_called_once_with(report, guest)

    @mock.patch(
        'identification.reporting_utils.technologies.generic.GenericMachineTechnology.'
        'get_generic_virtualization_machine_line',
    )
    @mock.patch(
        'identification.reporting_utils.technologies.physical_machine.PhysicalMachineTechnology.get_physical_server_line',
    )
    @mock.patch('identification.reporting_utils.technologies.generic.db')
    def test_keeps_host_when_no_guest_line_is_rendered(
        self,
        mock_db,
        mock_get_physical_server_line,
        mock_get_generic_machine_line,
    ):
        host = SimpleNamespace(_id='host-id')
        guest = SimpleNamespace(_id='guest-id')
        report = SimpleNamespace(encountered_abstract_machines=set())
        virtual_configuration = SimpleNamespace()
        host_line = {'children': []}

        mock_db.get_related_iter.side_effect = [[SimpleNamespace()], [guest]]
        mock_get_physical_server_line.return_value = host_line
        mock_get_generic_machine_line.return_value = None

        result = GenericMachineTechnology.get_generic_virtualization_machines_lines(
            report,
            [host],
            virtual_configuration,
        )

        self.assertEqual([host_line], result)
        self.assertEqual([], host_line['children'])
        self.assertEqual({'host-id'}, report.encountered_abstract_machines)

    @mock.patch(
        'identification.reporting_utils.technologies.generic.GenericMachineTechnology.'
        'get_generic_virtualization_machine_line',
    )
    @mock.patch(
        'identification.reporting_utils.technologies.physical_machine.PhysicalMachineTechnology.'
        'get_physical_machine_line',
    )
    @mock.patch('identification.reporting_utils.technologies.generic.db')
    def test_uses_microsoft_physical_machine_line(self, mock_db, mock_get_physical_machine_line, mock_get_guest_line):
        host = SimpleNamespace(_id='host-id')
        guest = SimpleNamespace(_id='guest-id')
        report = SimpleNamespace(is_microsoft_variant=True, encountered_abstract_machines=set())
        virtual_configuration = SimpleNamespace()
        host_line = {'children': []}
        guest_line = {'data': ['guest']}

        mock_db.get_related_iter.side_effect = [[SimpleNamespace()], [guest]]
        mock_get_physical_machine_line.return_value = host_line
        mock_get_guest_line.return_value = guest_line

        result = GenericMachineTechnology.get_generic_virtualization_machines_lines(
            report,
            [host],
            virtual_configuration,
        )

        self.assertEqual([host_line], result)
        self.assertEqual([guest_line], host_line['children'])
        mock_get_physical_machine_line.assert_called_once_with(
            report,
            host,
            include_without_sheet_lines=True,
        )


class TestGenericVirtualizationMachineLine(ZaeTestCase):
    def _make_report(self, **overrides):
        report = SimpleNamespace(
            encountered_abstract_machines=set(),
            is_microsoft_variant=False,
            sheet_type='Complete',
            sheet_name='Complete',
            get_sheet_related_lines=mock.Mock(return_value=['related']),
            get_linetype_line=mock.Mock(return_value=['line']),
            get_metric_columns=mock.Mock(return_value=[]),
            get_oracle_processors_fields=mock.Mock(return_value=[ReportField('Oracle')]),
            get_software_component_counts=mock.Mock(return_value=[]),
        )
        report.__dict__.update(overrides)
        return report

    def _make_machine(self, oracle_classification=None):
        generic_configuration = SimpleNamespace(oracle_classification=oracle_classification)
        return SimpleNamespace(
            _id='generic-machine-id',
            hostname='generic-machine',
            model_config={},
            _related={paths.ConsolidatedAbstractMachine.to_generic_config: [generic_configuration]},
        )

    @mock.patch('identification.reporting_utils.technologies.generic.get_metric')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_metric_function_data')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_full_operating_system_name')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_operating_system')
    def test_renders_standard_soft_partitioned_machine_without_oracle_fields(
        self,
        mock_get_operating_system,
        mock_get_full_os_name,
        mock_get_metric_function_data,
        mock_get_metric,
    ):
        report = self._make_report()
        machine = self._make_machine()
        mock_get_operating_system.return_value = None
        mock_get_full_os_name.return_value = 'Unknown'
        mock_get_metric.return_value = SimpleNamespace(name='SOFT_PARTITIONED_VM')
        mock_get_metric_function_data.return_value = {}

        result = GenericMachineTechnology.get_generic_virtualization_machine_line(report, machine)

        self.assertEqual(['related'], result['children'][-1:])
        report.get_oracle_processors_fields.assert_not_called()
        report.get_linetype_line.assert_called_once()

    @mock.patch('identification.reporting_utils.technologies.generic.get_metric')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_metric_function_data')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_full_operating_system_name')
    @mock.patch('identification.reporting_utils.technologies.generic.BaseTechnology.get_operating_system')
    def test_renders_standard_hard_partitioned_machine_with_oracle_fields(
        self,
        mock_get_operating_system,
        mock_get_full_os_name,
        mock_get_metric_function_data,
        mock_get_metric,
    ):
        report = self._make_report()
        machine = self._make_machine(infrastructure.OracleClassification.HARD)
        mock_get_operating_system.return_value = None
        mock_get_full_os_name.return_value = 'Unknown'
        mock_get_metric.return_value = SimpleNamespace(name='HARD_PARTITIONED_VM')
        mock_get_metric_function_data.return_value = {}

        GenericMachineTechnology.get_generic_virtualization_machine_line(report, machine)

        report.get_oracle_processors_fields.assert_called_once_with(machine, 'HARD_PARTITIONED_VM')

    def test_returns_none_for_standard_incomplete_sheet_without_related_lines(self):
        report = self._make_report(sheet_type='Database', get_sheet_related_lines=mock.Mock(return_value=[]))

        result = GenericMachineTechnology.get_generic_virtualization_machine_line(report, SimpleNamespace())

        self.assertIsNone(result)

    @mock.patch(
        'identification.reporting_utils.technologies.generic.GenericMachineTechnology._get_generic_virtualization_machine_line_microsoft',
    )
    def test_delegates_to_microsoft_implementation(self, mock_microsoft_line):
        report = self._make_report(is_microsoft_variant=True)
        machine = SimpleNamespace()
        mock_microsoft_line.return_value = {'data': ['microsoft']}

        result = GenericMachineTechnology.get_generic_virtualization_machine_line(report, machine)

        self.assertEqual({'data': ['microsoft']}, result)
        mock_microsoft_line.assert_called_once_with(report, machine)

    def test_returns_none_for_microsoft_non_windows_sheet_without_related_lines(self):
        report = self._make_report(
            is_microsoft_variant=True,
            sheet_name='SQL Server',
            get_sheet_related_lines=mock.Mock(return_value=[]),
        )

        with mock.patch(
            'identification.reporting_utils.technologies.generic.get_report_module',
            return_value=SimpleNamespace(get_operating_system=mock.Mock(return_value=None)),
        ):
            result = GenericMachineTechnology._get_generic_virtualization_machine_line_microsoft(
                report,
                SimpleNamespace(),
            )

        self.assertIsNone(result)
