# %%
from unittest import mock

from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.utils import ZaeTestCase

from transformations.provided.hardware_infrastructure import loaders


class TestStoreHostAndOs(ZaeTestCase):
    def _store(self, os_kwargs, entry_type=None):
        raw_data_model = mock.Mock(machine_name='host1', domain_name=None, os='some os')
        db_handler = mock.Mock()

        with (
            mock.patch.object(loaders.base_transformers, 'process_host_name', return_value={'name': 'host1'}),
            mock.patch.object(loaders.transformers, 'process_domain', return_value={}),
            mock.patch.object(loaders.transformers, 'lookup_operating_system', return_value=os_kwargs),
            mock.patch.object(loaders.base_loaders, 'store_transformed_model') as store_model,
            mock.patch.object(loaders.base_loaders, 'save_relation_if_models_exist') as save_relation,
        ):
            abstract_machine, operating_system = loaders.store_host_and_os(
                raw_data_model,
                db_handler,
                entry_type=entry_type,
            )

        return abstract_machine, operating_system, store_model, save_relation, raw_data_model, db_handler

    def test_stores_looked_up_operating_system_and_relates_it_to_machine(self):
        os_kwargs = {'name': 'linux', 'publisher': 'oracle', 'type': SoftwareComponentType.OPERATING_SYSTEM}

        machine, os_, store_model, save_relation, raw_data_model, db_handler = self._store(os_kwargs)

        self.assertEqual('linux', os_.name)
        self.assertEqual('oracle', os_.publisher)
        self.assertEqual(2, store_model.call_count)
        store_model.assert_any_call(machine, raw_data_model, db_handler=db_handler)
        store_model.assert_any_call(os_, raw_data_model, db_handler=db_handler)
        args, kwargs = save_relation.call_args
        self.assertIs(os_, args[0])
        self.assertIsInstance(args[1], relations.IsOn)
        self.assertIs(machine, args[2])
        self.assertEqual({'db_handler': db_handler}, kwargs)

    def test_physical_esxi_without_os_name_falls_back_to_esxi(self):
        _, os_, _, _, _, _ = self._store({'name': None}, entry_type='physical_esxi')

        self.assertEqual('esxi', os_.name)
        self.assertEqual('vmware', os_.publisher)
        self.assertEqual(SoftwareComponentType.OPERATING_SYSTEM, os_.type)

    def test_solaris_zone_without_os_name_falls_back_to_sunos(self):
        _, os_, _, _, _, _ = self._store({'name': None}, entry_type='solaris_zone')

        self.assertEqual('sunos', os_.name)
        self.assertEqual(SoftwareComponentType.OPERATING_SYSTEM, os_.type)

    def test_physical_esxi_keeps_os_name_when_known(self):
        _, os_, _, _, _, _ = self._store({'name': 'linux'}, entry_type='physical_esxi')

        self.assertEqual('linux', os_.name)

    def test_solaris_zone_keeps_os_name_when_known(self):
        _, os_, _, _, _, _ = self._store({'name': 'solaris'}, entry_type='solaris_zone')

        self.assertEqual('solaris', os_.name)


class TestStoreHostOsAndHypervisor(ZaeTestCase):
    def test_stores_generic_hypervisor_running_on_the_machine(self):
        abstract_machine = mock.Mock()
        operating_system = mock.Mock()
        raw_data_model = mock.Mock()
        db_handler = mock.Mock()

        with (
            mock.patch.object(
                loaders,
                'store_host_and_os',
                return_value=(abstract_machine, operating_system),
            ) as store_host_and_os,
            mock.patch.object(loaders.base_loaders, 'store_transformed_model') as store_model,
            mock.patch.object(loaders.base_loaders, 'save_relation_if_models_exist') as save_relation,
        ):
            result_machine, result_os, hypervisor = loaders.store_host_os_and_hypervisor(raw_data_model, db_handler)

        store_host_and_os.assert_called_once_with(raw_data_model, db_handler)
        self.assertIs(abstract_machine, result_machine)
        self.assertIs(operating_system, result_os)
        self.assertEqual('generic hypervisor', hypervisor.name)
        store_model.assert_called_once_with(hypervisor, raw_data_model, db_handler=db_handler)
        save_relation.assert_called_once()
        args, kwargs = save_relation.call_args
        self.assertEqual(hypervisor, args[0])
        self.assertIsInstance(args[1], relations.IsOn)
        self.assertEqual(abstract_machine, args[2])
        self.assertEqual({'db_handler': db_handler}, kwargs)


class TestHardwareInfrastructureGenericHost(ZaeTestCase):
    def test_uses_hypervisor_from_host_os_and_hypervisor_loader(self):
        abstract_machine, operating_system, hypervisor = mock.Mock(), mock.Mock(), mock.Mock()
        physical_machine, virtual_configuration = mock.Mock(), mock.Mock()
        raw_data_model = mock.Mock()
        db_handler = mock.Mock()
        data_by_field = {'bu_location': mock.Mock(), 'environment': mock.Mock()}

        with (
            mock.patch.object(loaders, 'store_physical', return_value=physical_machine),
            mock.patch.object(loaders, 'store_virtual_configuration', return_value=virtual_configuration),
            mock.patch.object(
                loaders,
                'store_host_os_and_hypervisor',
                return_value=(abstract_machine, operating_system, hypervisor),
            ) as store_host_os_and_hypervisor,
            mock.patch.object(loaders.base_loaders, 'store_transformed_model'),
            mock.patch.object(loaders.base_loaders, 'save_relation_if_models_exist') as save_relation,
            mock.patch.object(loaders.base_loaders, 'tag_transformed_records') as tag_records,
            mock.patch.object(loaders.base_loaders, 'tag_transformed_record') as tag_record,
        ):
            loaders.hardware_infrastructure_generic_host({}, data_by_field, raw_data_model, db_handler)

        store_host_os_and_hypervisor.assert_called_once_with(raw_data_model, db_handler)
        self.assertEqual(4, save_relation.call_count)
        self.assertEqual(
            [abstract_machine, operating_system, physical_machine, hypervisor, virtual_configuration],
            tag_records.call_args.args[0],
        )
        tag_record.assert_called_once_with(
            abstract_machine,
            data_by_field['environment'],
            raw_data_model,
            db_handler=db_handler,
        )
