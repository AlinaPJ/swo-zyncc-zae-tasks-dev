# %%
from unittest import mock

from zae_data_models import infrastructure, relations

from taskrunner.test.utils import ZaeTestCase

from transformations.generic import loaders


class LoadersTest(ZaeTestCase):
    def _run_loader(self, software_component):
        with (
            mock.patch.object(loaders.base_loaders, 'store_software_and_related', return_value=software_component),
            mock.patch.object(loaders.base_loaders, 'store_transformed_model') as store_transformed_model,
            mock.patch.object(loaders.base_loaders, 'save_relation_if_models_exist') as save_relation,
        ):
            result = loaders.software_component_with_sql_server_db_instance({}, {}, mock.sentinel.raw_data_model)

        return result, store_transformed_model, save_relation

    def test_sql_server_component_gets_ghost_db_instance(self):
        software_component = infrastructure.SoftwareComponent(
            name='sql server',
            type=infrastructure.SoftwareComponentType.DATABASE,
        )

        result, store_transformed_model, save_relation = self._run_loader(software_component)

        self.assertIs(software_component, result)
        stored_db_instance, stored_raw_data_model = store_transformed_model.call_args.args
        self.assertIs(mock.sentinel.raw_data_model, stored_raw_data_model)
        self.assertIsInstance(stored_db_instance, infrastructure.DbInstance)
        self.assertEqual(0, stored_db_instance._reliability)
        save_relation.assert_called_once()
        from_model, relation, to_model = save_relation.call_args.args
        self.assertIs(software_component, from_model)
        self.assertIsInstance(relation, relations.Has)
        self.assertIs(stored_db_instance, to_model)

    def test_other_component_has_no_db_instance(self):
        software_component = infrastructure.SoftwareComponent(
            name='visual studio',
            type=infrastructure.SoftwareComponentType.APPLICATION,
        )

        result, store_transformed_model, save_relation = self._run_loader(software_component)

        self.assertIs(software_component, result)
        store_transformed_model.assert_not_called()
        save_relation.assert_not_called()

    def test_nothing_stored_when_component_is_not_stored(self):
        result, store_transformed_model, save_relation = self._run_loader(None)

        self.assertIsNone(result)
        store_transformed_model.assert_not_called()
        save_relation.assert_not_called()
