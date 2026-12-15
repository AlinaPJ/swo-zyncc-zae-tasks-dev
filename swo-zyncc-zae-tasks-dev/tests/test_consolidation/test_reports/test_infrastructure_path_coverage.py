# %%
from unittest import mock

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import ZaeTestCase

from consolidation.reports import hardware_infrastructure


class InfrastructurePathCoverageTest(ZaeTestCase):
    def test_hardware_view_covers_path_lookups_when_there_are_no_machines(self):
        report = hardware_infrastructure.HardwareInfrastructureReport()
        with (
            mock.patch.object(hardware_infrastructure, 'create_machine_type_map', return_value={}),
            mock.patch.object(hardware_infrastructure.db, 'all_iter', return_value=iter(())),
        ):
            self.assertEqual(report.get_hardware_infrastructure_view(), [])

    def test_consecutive_numbers_in_list_splits_on_gaps(self):
        result = hardware_infrastructure.consecutive_numbers_in_list([0, 1, 2, 5, 6, 9])

        self.assertEqual([[0, 1, 2], [5, 6], [9]], [list(chunk) for chunk in result])

    def test_reconstruct_numa_nodes_field_formats_ranges_and_single_values(self):
        numa_nodes = [
            mock.Mock(node_number=0, core_affinities=[0, 1, 2], thread_affinities=[6]),
            mock.Mock(node_number=1, core_affinities=[3, 4, 5], thread_affinities=[]),
        ]

        result = hardware_infrastructure.reconstruct_numa_nodes_field(numa_nodes)

        self.assertEqual('0: 0-2,6, 1: 3-5,', result)

    def test_related_lookups_with_no_database_rows(self):
        machine = mock.Mock()
        with mock.patch.object(hardware_infrastructure.db, 'get_related', return_value=[]):
            self.assertIsNone(hardware_infrastructure.get_operating_system(machine))
            self.assertIsNone(hardware_infrastructure.get_numa_nodes(None))
            self.assertEqual(hardware_infrastructure.get_numa_nodes(mock.Mock()), [])

        missing = ObjectDoesNotExist('missing', None)
        with mock.patch.object(hardware_infrastructure.db, 'get_one_related', side_effect=missing):
            self.assertIsNone(hardware_infrastructure.get_cpu(mock.Mock()))
            self.assertEqual(
                hardware_infrastructure.get_vcenter_server(machine, is_vmware_host=True),
                (None, None),
            )
            self.assertEqual(
                hardware_infrastructure.get_vcenter_server(machine, is_vmware_host=False),
                (None, None),
            )
