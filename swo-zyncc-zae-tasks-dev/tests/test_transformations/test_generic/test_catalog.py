# %%
import copy

from types import SimpleNamespace
from unittest import mock

from taskrunner.task_utils.impacts import Impact
from taskrunner.test.utils import ZaeTestCase

from transformations import utils
from transformations.generic.catalog import TRANSFORMATIONS

from tests.test_transformations.utils import CatalogTestMixin


class GenericCatalogTest(CatalogTestMixin, ZaeTestCase):
    def test_catalog(self):
        self.assert_valid_transformations(TRANSFORMATIONS)

    def _process_operating_system_section(self, names):
        section = copy.deepcopy(
            next(
                section
                for section in TRANSFORMATIONS
                if section['name'] == 'SoftwareComponent from RawSoftwareComponentOperatingSystem'
            ),
        )
        with (
            mock.patch('transformations.utils.db') as database,
            mock.patch('transformations.base_loaders.store_transformed_data') as loader,
        ):
            database.filter_iter.return_value = [SimpleNamespace(name=name) for name in names]
            results = utils.process_raw_data([section])

        return results[0], loader, database.filter_iter

    def test_operating_system_blank_names_are_not_extracted(self):
        _, _, filter_iter = self._process_operating_system_section([])

        self.assertEqual(None, filter_iter.call_args.kwargs['name__ne'])

    def test_operating_system_known_name_is_loaded(self):
        result, loader, _ = self._process_operating_system_section(['fortios'])

        self.assertEqual(1, result['counts']['transformed'])
        self.assertEqual(Impact.SUCCESS, result['impact'])
        loader.assert_called_once()
        self.assertEqual('fortios', loader.call_args.args[0]['name'])

    def test_operating_system_unmapped_name_is_reported_as_warning_and_not_stored(self):
        result, store, _ = self._process_operating_system_section(['not in the table'])

        self.assertEqual(0, result['counts']['validation_error'])
        self.assertEqual(1, result['counts']['transformed'])
        self.assertEqual(Impact.WARNING, result['impact'])
        self.assertIn('generic.operating_system.OPERATING_SYSTEMS', result['messages'][0])
        store.assert_not_called()
