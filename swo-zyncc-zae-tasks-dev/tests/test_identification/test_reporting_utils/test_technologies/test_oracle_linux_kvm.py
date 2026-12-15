# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ZaeTestCase

from identification.reporting_utils.technologies import oracle_linux_kvm
from identification.reporting_utils.technologies.oracle_linux_kvm import OracleLinuxKvmTechnology
from shared import consolidated_paths as paths


class TestGetKvmMachines(ZaeTestCase):
    def test_returns_empty_list_without_kvm_manager_software_component(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()

        with (
            mock.patch.object(oracle_linux_kvm.db, 'get_one_related', side_effect=ObjectDoesNotExist('missing', None)),
            mock.patch.object(oracle_linux_kvm.db, 'get_related') as get_related,
        ):
            result = OracleLinuxKvmTechnology.get_kvm_machines(machine, select_related=[])

        self.assertEqual([], result)
        get_related.assert_not_called()

    def test_returns_machines_managed_by_kvm_manager_software_component(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        kvm_manager = mock.Mock()
        kvm_machines = [infrastructure_factories.ConsolidatedAbstractMachineFactory.build()]
        select_related = [paths.ConsolidatedAbstractMachine.to_kvm_config]

        with (
            mock.patch.object(oracle_linux_kvm.db, 'get_one_related', return_value=kvm_manager),
            mock.patch.object(oracle_linux_kvm.db, 'get_related', return_value=kvm_machines) as get_related,
        ):
            result = OracleLinuxKvmTechnology.get_kvm_machines(machine, select_related=select_related)

        self.assertEqual(kvm_machines, result)
        get_related.assert_called_once_with(
            kvm_manager,
            paths.ConsolidatedSoftwareComponent.to_managed_abstract_machine,
            select_related=select_related,
        )


class TestHasKvmConfiguration(ZaeTestCase):
    def test_true_when_kvm_configuration_present(self):
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory.build()
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = [kvm_config]

        self.assertTrue(OracleLinuxKvmTechnology.has_kvm_configuration(machine))

    def test_false_when_no_kvm_configuration(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = []

        self.assertFalse(OracleLinuxKvmTechnology.has_kvm_configuration(machine))


class TestGetCountInReviewForReport(ZaeTestCase):
    def test_microsoft_report_uses_report_specific_fallback(self):
        machine = object()
        report_module = SimpleNamespace(get_count_in_review=mock.Mock(return_value='fallback formula'))

        result = oracle_linux_kvm.get_count_in_review_for_report(report_module, machine)

        self.assertEqual('fallback formula', result)
        report_module.get_count_in_review.assert_called_once_with(machine)

    def test_standard_report_uses_shared_helper(self):
        machine = object()
        report_module = SimpleNamespace()

        with mock.patch.object(oracle_linux_kvm, 'get_count_in_review', return_value='shared value') as get_count:
            result = oracle_linux_kvm.get_count_in_review_for_report(report_module, machine)

        self.assertEqual('shared value', result)
        get_count.assert_called_once_with(machine)


class TestMarkHostEncounteredIfNoKvm(ZaeTestCase):
    def test_marks_host_without_kvm_configuration(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = []
        report = SimpleNamespace(encountered_abstract_machines=set())

        OracleLinuxKvmTechnology.mark_host_encountered_if_no_kvm(report, machine)

        self.assertIn(machine._id, report.encountered_abstract_machines)

    def test_does_not_mark_host_with_kvm_configuration(self):
        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory.build()
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = [kvm_config]
        report = SimpleNamespace(encountered_abstract_machines=set())

        OracleLinuxKvmTechnology.mark_host_encountered_if_no_kvm(report, machine)

        self.assertEqual(set(), report.encountered_abstract_machines)


class TestGroupByCpuAffinity(ZaeTestCase):
    def test_raises_for_unsupported_machine_type(self):
        with self.assertRaises(ValueError):
            list(OracleLinuxKvmTechnology.group_by_cpu_affinity([], machine_type='bogus'))

    def test_groups_kvm_machines_by_cpu_affinity(self):
        config_a = infrastructure_factories.ConsolidatedKvmConfigurationFactory.build(cpu_affinity='1-4')
        config_b = infrastructure_factories.ConsolidatedKvmConfigurationFactory.build(cpu_affinity='5-8')

        machine_a1 = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_a1._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = [config_a]
        machine_a2 = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_a2._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = [config_a]
        machine_b = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_b._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = [config_b]
        machine_no_config = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine_no_config._related[paths.ConsolidatedAbstractMachine.to_kvm_config] = []

        grouped = {
            cpu_affinity: list(machines)
            for cpu_affinity, machines in OracleLinuxKvmTechnology.group_by_cpu_affinity(
                [machine_a1, machine_a2, machine_b, machine_no_config],
                machine_type='kvm',
            )
        }

        self.assertCountEqual(['', '1-4', '5-8'], grouped.keys())
        self.assertEqual([machine_a1, machine_a2], grouped['1-4'])
        self.assertEqual([machine_b], grouped['5-8'])
        self.assertEqual([machine_no_config], grouped[''])

    def test_groups_ovm_machines_by_cpu_affinity(self):
        config = infrastructure_factories.ConsolidatedOvmConfigurationFactory.build(cpu_affinity='1-4')
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory.build()
        machine._related[paths.ConsolidatedAbstractMachine.to_ovm_config] = [config]

        grouped = {
            cpu_affinity: list(machines)
            for cpu_affinity, machines in OracleLinuxKvmTechnology.group_by_cpu_affinity([machine], machine_type='ovm')
        }

        self.assertCountEqual(['1-4'], grouped.keys())
        self.assertEqual([machine], grouped['1-4'])
