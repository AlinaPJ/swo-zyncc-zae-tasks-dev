# %%
from types import SimpleNamespace
from unittest import mock

from taskrunner.test.utils import ZaeTestCase

from licensing.reports import licensable_units_overview
from shared import consolidated_paths as paths


class TestLicensableUnitsOverview(ZaeTestCase):
    def test_warning_cell_sorts_and_deduplicates_messages(self):
        unit = SimpleNamespace()
        machine = mock.Mock()
        machine._id = 'machine'
        machine.model_config = {'extra': 'allow'}
        machine._related = {paths.ConsolidatedAbstractMachine.to_licensable_unit: [unit]}

        with (
            mock.patch.object(licensable_units_overview.db, 'filter_iter', return_value=[machine]),
            mock.patch.object(licensable_units_overview, 'get_machine_name_field', return_value='name'),
        ):
            for messages in (['zulu', 'alpha', 'alpha'], ['alpha', 'zulu', 'alpha']):
                with mock.patch.object(
                    licensable_units_overview.db,
                    'get_related',
                    return_value=[SimpleNamespace(message=message) for message in messages],
                ):
                    data = licensable_units_overview.get_licensable_units_overview()['data']
                    self.assertEqual(data[0][2].value, 'alpha; zulu')
