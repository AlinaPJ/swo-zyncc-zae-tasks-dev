# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.test.factories import infrastructure_factories, tangible_factories
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies.ibm_lpar import IbmLparTechnology
from shared import consolidated_paths as paths

MODULE = 'identification.reporting_utils.technologies.ibm_lpar'


class FakeMicrosoftReport:
    is_microsoft_variant = True
    sheet_name = 'Windows'


class FakeStandardReport:
    pass


def _build_machine(_id):
    machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
    machine._id = _id
    return machine


def _build_cpu_pool(_id, **fields):
    cpu_pool = infrastructure_factories.ConsolidatedCpuPoolConfigurationFactory.build(**fields)
    cpu_pool._id = _id
    return cpu_pool


def _build_physical_machine(_id, **fields):
    physical_machine = tangible_factories.ConsolidatedPhysicalMachineFactory.build(**fields)
    physical_machine._id = _id
    return physical_machine


def _build_cpu(_id, **fields):
    cpu = tangible_factories.ConsolidatedCpuFactory.build(**fields)
    cpu._id = _id
    return cpu


def _build_lpar_config(_id, **fields):
    lpar_config = infrastructure_factories.ConsolidatedLparConfigurationFactory.build(**fields)
    lpar_config._id = _id
    return lpar_config


def _fake_report(is_microsoft=False, sheet_type='Complete', sheet_name='Windows', sheet_related=None):
    """Build a minimal report context with the helper methods the line builders need."""
    return SimpleNamespace(
        is_microsoft_variant=is_microsoft,
        sheet_type=sheet_type,
        sheet_name=sheet_name,
        encountered_abstract_machines=set(),
        get_linetype_line=mock.MagicMock(return_value=[{'data': [], 'children': []}]),
        get_metric_columns=mock.MagicMock(return_value=[]),
        get_oracle_processors_fields=mock.MagicMock(return_value=[]),
        get_sheet_related_lines=mock.MagicMock(return_value=sheet_related if sheet_related is not None else []),
        get_software_component_counts=mock.MagicMock(return_value=[]),
    )


def _fake_variant_module():
    """Build a fake variant module whose dict-returning helpers are safe to unpack with **."""
    module = mock.MagicMock()
    empty_metric_data = {'value': None, 'conflicted': False, 'default': False}
    module.get_operating_system.return_value = None
    module.get_full_operating_system_name.return_value = None
    module.get_full_cpu_model_name.return_value = None
    module.get_core_factor_for_report.return_value = empty_metric_data
    module.get_minimum_number_of_licensable_physical_cores.return_value = empty_metric_data
    module.get_product_type.return_value = None
    module.get_count_in_review.return_value = None
    module.get_last_successful_discovery.return_value = None
    module.get_ad_ou.return_value = None
    module.tags_have_conflicts.return_value = False
    return module


def _standard_report_module(report):
    """Stand in for get_report_module, since fake reports are not defined in a report module."""
    from identification.reports import software_deployment_details

    return software_deployment_details


class StandardReportModuleTestCase(ZaeTestCase):
    def setUp(self):
        super().setUp()
        self.enterContext(mock.patch(f'{MODULE}.get_report_module', new=_standard_report_module))


class TestIsMicrosoftVariant(ZaeTestCase):
    def test_true_for_microsoft_variant_report(self):
        self.assertTrue(IbmLparTechnology._is_microsoft_variant(FakeMicrosoftReport()))

    def test_false_for_standard_variant_report(self):
        self.assertFalse(IbmLparTechnology._is_microsoft_variant(FakeStandardReport()))


class TestGroupByCpuPoolConfiguration(ZaeTestCase):
    PATH = paths.ConsolidatedAbstractMachine.to_lpar_cpu_pool_configuration

    def test_groups_machines_by_cpu_pool_configuration(self):
        cpu_pool_1 = _build_cpu_pool('cpu_pool_configuration/1', id=1)
        cpu_pool_2 = _build_cpu_pool('cpu_pool_configuration/2', id=2)

        machine_a = _build_machine('consolidated_abstract_machine/a')
        machine_a._related[self.PATH] = [cpu_pool_1]
        machine_b = _build_machine('consolidated_abstract_machine/b')
        machine_b._related[self.PATH] = [cpu_pool_2]
        machine_c = _build_machine('consolidated_abstract_machine/c')
        machine_c._related[self.PATH] = [cpu_pool_1]

        grouped = {
            pool.id: list(machines)
            for pool, machines in IbmLparTechnology.group_by_cpu_pool_configuration(
                [machine_a, machine_b, machine_c],
            )
        }

        self.assertEqual(2, len(grouped))
        self.assertEqual([machine_a, machine_c], grouped[cpu_pool_1.id])
        self.assertEqual([machine_b], grouped[cpu_pool_2.id])

    def test_machines_without_cpu_pool_grouped_together(self):
        machine_a = _build_machine('consolidated_abstract_machine/a')
        machine_a._related[self.PATH] = []
        machine_b = _build_machine('consolidated_abstract_machine/b')
        machine_b._related[self.PATH] = []

        grouped = [
            (pool, list(machines))
            for pool, machines in IbmLparTechnology.group_by_cpu_pool_configuration(
                [machine_a, machine_b],
            )
        ]

        self.assertEqual(1, len(grouped))
        pool, machines = grouped[0]
        self.assertIsNone(pool)
        self.assertEqual([machine_a, machine_b], machines)


class TestGroupByPhysicalMachine(ZaeTestCase):
    PATH = paths.ConsolidatedAbstractMachine.to_lpar_physical_machine

    def test_groups_machines_by_physical_machine(self):
        phys_1 = _build_physical_machine('physical_machine/1', serial_number='sn001')
        phys_2 = _build_physical_machine('physical_machine/2', serial_number='sn002')

        machine_a = _build_machine('consolidated_abstract_machine/a')
        machine_a._related[self.PATH] = [phys_1]
        machine_b = _build_machine('consolidated_abstract_machine/b')
        machine_b._related[self.PATH] = [phys_2]
        machine_c = _build_machine('consolidated_abstract_machine/c')
        machine_c._related[self.PATH] = [phys_1]

        grouped = {
            pm.serial_number: list(machines)
            for pm, machines in IbmLparTechnology.group_by_physical_machine(
                [machine_a, machine_b, machine_c],
            )
        }

        self.assertEqual(2, len(grouped))
        self.assertEqual([machine_a, machine_c], grouped[phys_1.serial_number])
        self.assertEqual([machine_b], grouped[phys_2.serial_number])

    def test_machines_without_physical_machine_grouped_together(self):
        machine_a = _build_machine('consolidated_abstract_machine/a')
        machine_a._related[self.PATH] = []
        machine_b = _build_machine('consolidated_abstract_machine/b')
        machine_b._related[self.PATH] = []

        grouped = [
            (pm, list(machines))
            for pm, machines in IbmLparTechnology.group_by_physical_machine(
                [machine_a, machine_b],
            )
        ]

        self.assertEqual(1, len(grouped))
        pm, machines = grouped[0]
        self.assertIsNone(pm)
        self.assertEqual([machine_a, machine_b], machines)


class TestGetLparPhysicalMachineLine(StandardReportModuleTestCase):
    def _physical_machine(self):
        return _build_physical_machine(
            'physical_machine/1',
            serial_number='sn001',
            manufacturer='ibm',
            family=None,
            model='power9',
            number_of_sockets=2,
            number_of_cpus=4,
        )

    @mock.patch(f'{MODULE}.db')
    def test_standard_variant_builds_physical_server_line(self, mock_db):
        mock_db.get_related_iter.return_value = []
        report = _fake_report()
        machine = _build_machine('consolidated_abstract_machine/a')

        # cpu=None keeps metric/core-factor helpers on their graceful None path.
        result = IbmLparTechnology.get_lpar_physical_machine_line(report, self._physical_machine(), [machine], None)

        data_group = result['data'][0]
        self.assertEqual('Hardware Inventory Details', data_group.header)
        # Standard variant labels the host row 'Physical Machine'.
        self.assertEqual('Physical Machine', data_group.fields[0].header)

    @mock.patch(f'{MODULE}.db')
    def test_standard_variant_shows_lpm_warning_when_errpt_present(self, mock_db):
        mock_db.get_related_iter.return_value = [object()]
        report = _fake_report()
        machine = _build_machine('consolidated_abstract_machine/a')

        IbmLparTechnology.get_lpar_physical_machine_line(report, self._physical_machine(), [machine], None)

        warnings_field = report.get_linetype_line.call_args[0][2]
        self.assertEqual('IBM LPM is used on this machine.', warnings_field.value)

    @mock.patch(f'{MODULE}.db')
    def test_standard_variant_no_warning_without_errpt(self, mock_db):
        mock_db.get_related_iter.return_value = []
        report = _fake_report()
        machine = _build_machine('consolidated_abstract_machine/a')

        IbmLparTechnology.get_lpar_physical_machine_line(report, self._physical_machine(), [machine], None)

        warnings_field = report.get_linetype_line.call_args[0][2]
        self.assertIsNone(warnings_field.value)

    @mock.patch(f'{MODULE}.get_report_module')
    @mock.patch(f'{MODULE}.db')
    def test_microsoft_variant_labels_host_machine_name(self, mock_db, mock_variant):
        mock_db.get_related_iter.return_value = []
        mock_variant.return_value = _fake_variant_module()
        report = _fake_report(is_microsoft=True)
        machine = _build_machine('consolidated_abstract_machine/a')

        result = IbmLparTechnology.get_lpar_physical_machine_line(report, self._physical_machine(), [machine], None)

        data_group = result['data'][0]
        # Microsoft variant labels the host row 'Machine Name' instead of 'Physical Machine'.
        self.assertEqual('Machine Name', data_group.fields[0].header)


class TestGetLparCpuPoolConfigurationLine(StandardReportModuleTestCase):
    @mock.patch(f'{MODULE}.BaseTechnology')
    def test_standard_variant_shows_cpu_pool_fields(self, mock_base):
        mock_base.get_metric_function_data.return_value = {'value': None, 'conflicted': False, 'default': False}
        report = _fake_report()
        cpu_pool = _build_cpu_pool('cpu_pool_configuration/1', id=1, active_cpus=8)
        machine = _build_machine('consolidated_abstract_machine/a')

        result = IbmLparTechnology.get_lpar_cpu_pool_configuration_line(report, cpu_pool, [machine], None)

        data_group = result['data'][0]
        self.assertEqual('CPU Pool', data_group.fields[0].header)
        self.assertEqual('Active CPUs in Pool', data_group.fields[1].header)

    def test_microsoft_variant_has_empty_data_section(self):
        report = _fake_report(is_microsoft=True)
        cpu_pool = _build_cpu_pool('cpu_pool_configuration/1', id=1, active_cpus=8)
        machine = _build_machine('consolidated_abstract_machine/a')

        result = IbmLparTechnology.get_lpar_cpu_pool_configuration_line(report, cpu_pool, [machine], None)

        self.assertEqual([], result['data'])


class TestGetLparMachineLine(StandardReportModuleTestCase):
    def test_standard_variant_returns_none_when_not_complete_and_no_sheet_lines(self):
        report = _fake_report(sheet_type='Database', sheet_related=[])
        machine = _build_machine('consolidated_abstract_machine/a')

        result = IbmLparTechnology.get_lpar_machine_line(report, machine, None)

        self.assertIsNone(result)

    @mock.patch(f'{MODULE}.get_applied_tags_for_model', return_value=[])
    @mock.patch(f'{MODULE}.BaseTechnology')
    def test_standard_variant_hides_sentinel_entitled_capacity(self, mock_base, _mock_tags):
        empty_metric_data = {'value': None, 'conflicted': False, 'default': False}
        mock_base.get_metric_function_data.return_value = empty_metric_data
        mock_base.get_operating_system.return_value = None
        mock_base.join_model_field_values.return_value = None
        report = _fake_report(sheet_type='Complete', sheet_related=[])
        lpar_config = _build_lpar_config(
            'consolidated_lpar_configuration/1',
            online_virtual_cpus=4,
            entitled_capacity=100_000,
            type='shared',
            mode='capped',
        )
        machine = _build_machine('consolidated_abstract_machine/a')
        machine._related[paths.ConsolidatedAbstractMachine.to_lpar_config] = [lpar_config]
        machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness] = []

        result = IbmLparTechnology.get_lpar_machine_line(report, machine, None)

        data_group = result['data'][0]
        entitled_capacity_field = next(field for field in data_group.fields if field.header == 'Entitled Capacity')
        # 100_000 is a sentinel meaning 'unset' and must not be shown.
        self.assertIsNone(entitled_capacity_field.value)

    @mock.patch(f'{MODULE}.get_applied_tags_for_model', return_value=[])
    @mock.patch(f'{MODULE}.BaseTechnology')
    def test_standard_variant_shows_real_entitled_capacity(self, mock_base, _mock_tags):
        empty_metric_data = {'value': None, 'conflicted': False, 'default': False}
        mock_base.get_metric_function_data.return_value = empty_metric_data
        mock_base.get_operating_system.return_value = None
        mock_base.join_model_field_values.return_value = None
        report = _fake_report(sheet_type='Complete', sheet_related=[])
        lpar_config = _build_lpar_config(
            'consolidated_lpar_configuration/1',
            online_virtual_cpus=4,
            entitled_capacity=2.5,
            type='shared',
            mode='capped',
        )
        machine = _build_machine('consolidated_abstract_machine/a')
        machine._related[paths.ConsolidatedAbstractMachine.to_lpar_config] = [lpar_config]
        machine._related[paths.ConsolidatedAbstractMachine.to_machine_completeness] = []

        result = IbmLparTechnology.get_lpar_machine_line(report, machine, None)

        data_group = result['data'][0]
        entitled_capacity_field = next(field for field in data_group.fields if field.header == 'Entitled Capacity')
        self.assertEqual(2.5, entitled_capacity_field.value)

    @mock.patch(f'{MODULE}.get_report_module')
    def test_microsoft_variant_returns_none_when_not_windows_and_no_sheet_lines(self, mock_variant):
        mock_variant.return_value = _fake_variant_module()
        report = _fake_report(is_microsoft=True, sheet_name='SQL Server', sheet_related=[])
        machine = _build_machine('consolidated_abstract_machine/a')

        result = IbmLparTechnology.get_lpar_machine_line(report, machine, None)

        self.assertIsNone(result)


class TestGetLparMachinesLines(ZaeTestCase):
    def _machine_with_relations(self, _id, cpu, physical_machine, cpu_pool):
        machine = _build_machine(_id)
        machine._related[paths.ConsolidatedAbstractMachine.to_cpu] = [cpu] if cpu else []
        machine._related[paths.ConsolidatedAbstractMachine.to_lpar_physical_machine] = [physical_machine]
        machine._related[paths.ConsolidatedAbstractMachine.to_lpar_cpu_pool_configuration] = (
            [cpu_pool] if cpu_pool else []
        )
        return machine

    @mock.patch.object(IbmLparTechnology, 'get_lpar_machine_line')
    @mock.patch.object(IbmLparTechnology, 'get_lpar_cpu_pool_configuration_line')
    @mock.patch.object(IbmLparTechnology, 'get_lpar_physical_machine_line')
    def test_builds_physical_pool_machine_hierarchy(self, mock_physical_line, mock_pool_line, mock_machine_line):
        mock_physical_line.return_value = {'data': [], 'children': [{'header': 'physical'}]}
        pool_line = {'data': [], 'children': [{'header': 'pool'}]}
        mock_pool_line.return_value = pool_line
        mock_machine_line.side_effect = lambda _report, machine, _cpu: {'marker': machine._id}

        physical_machine = _build_physical_machine('physical_machine/1', serial_number='sn001')
        cpu = _build_cpu('cpu/1')
        cpu_pool = _build_cpu_pool('cpu_pool_configuration/1', id=1)
        machine_1 = self._machine_with_relations('consolidated_abstract_machine/1', cpu, physical_machine, cpu_pool)
        machine_2 = self._machine_with_relations('consolidated_abstract_machine/2', cpu, physical_machine, cpu_pool)
        report = _fake_report()

        result = IbmLparTechnology.get_lpar_machines_lines(report, [machine_1, machine_2])

        self.assertEqual(1, len(result))
        physical_line = result[0]
        # The CPU pool line is nested under the physical machine line.
        self.assertIn(pool_line, physical_line['children'])
        # Both LPAR machine lines are nested under the CPU pool line.
        machine_markers = [child['marker'] for child in pool_line['children'] if 'marker' in child]
        self.assertCountEqual([machine_1._id, machine_2._id], machine_markers)
        # Both machines were recorded as encountered.
        self.assertEqual({machine_1._id, machine_2._id}, report.encountered_abstract_machines)

    @mock.patch.object(IbmLparTechnology, 'get_lpar_machine_line', return_value=None)
    @mock.patch.object(IbmLparTechnology, 'get_lpar_cpu_pool_configuration_line')
    @mock.patch.object(IbmLparTechnology, 'get_lpar_physical_machine_line')
    def test_empty_pool_removed_and_no_line_emitted(self, mock_physical_line, mock_pool_line, _mock_machine_line):
        mock_physical_line.return_value = {'data': [], 'children': [{'header': 'physical'}]}
        mock_pool_line.return_value = {'data': [], 'children': [{'header': 'pool'}]}

        physical_machine = _build_physical_machine('physical_machine/1', serial_number='sn001')
        cpu = _build_cpu('cpu/1')
        cpu_pool = _build_cpu_pool('cpu_pool_configuration/1', id=1)
        machine = self._machine_with_relations('consolidated_abstract_machine/1', cpu, physical_machine, cpu_pool)
        report = _fake_report()

        result = IbmLparTechnology.get_lpar_machines_lines(report, [machine])

        # No LPAR machine lines were produced, so the empty CPU pool and physical rows are dropped.
        self.assertEqual([], result)
