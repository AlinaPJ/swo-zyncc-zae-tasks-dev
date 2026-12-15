# %%
from zae_data_models import infrastructure, relations, tag
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import snow_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations import base_transformers
from transformations.snow import loaders


class LoadersTest(ArangoZaeTestCase):
    def load_virtual_machine(self, host_name):
        raw_data = snow_factories.AllComputersFactory(
            computer_name='voyager',
            host_computer_name=host_name,
        )
        data_by_field = {
            'last_scanned': {'_reliability': 90},
            'computer_name': {'name': 'voyager'},
            'ip_address': {'ip_address': '192.0.2.1'},
            'logical_processors': {'number_of_logical_processors': 4},
            'operating_system_normalized': {
                'type': SoftwareComponentType.OPERATING_SYSTEM,
                'name': 'linux',
            },
            'architecture': {'bitness': '64'},
            'host_computer_name': base_transformers.process_host_name(host_name, raw_data, allow_none=True),
            'organisation': {'key': 'organisation', 'value': 'starfleet', 'provided': False},
        }
        loaders.all_computers_virtualization_hypervisor_virtual({}, data_by_field, raw_data, db_handler=self.db)
        return raw_data

    def assert_known_host(self, host_name, expected_host):
        raw_data = self.load_virtual_machine(host_name)
        guest = self.db.get(infrastructure.AbstractMachine, name='voyager')
        guest_os = self.db.get(infrastructure.SoftwareComponent, name='linux')
        configuration = self.db.get(infrastructure.VirtualConfiguration)
        host = self.db.get(infrastructure.AbstractMachine, **expected_host)
        host_os = self.db.get(
            infrastructure.SoftwareComponent,
            type=SoftwareComponentType.OPERATING_SYSTEM,
            _reliability=30,
        )

        self.assertEqual(90, host._reliability)
        self.assertIsNone(host_os.name)
        self.assertIsNone(host_os.publisher)
        self.db.get(relations.Has, _from=host_os._id, _to=configuration._id)
        self.db.get(relations.IsOn, _from=host_os._id, _to=host._id)
        self.db.get(relations.RefersTo, _from=configuration._id, _to=guest._id)
        self.db.get(relations.IsOn, _from=guest_os._id, _to=guest._id)

        organisation = self.db.get(tag.Tag, key='organisation', value='starfleet')
        for record in [guest, guest_os, configuration, host, host_os]:
            with self.subTest(model=type(record).__name__, id=record._id):
                self.db.get(relations.Proves, _from=raw_data._id, _to=record._id)
                self.db.get(relations.AppliesTo, _from=organisation._id, _to=record._id)

    def test_virtual_machine_with_named_host(self):
        self.assert_known_host('DEFIANT.Starfleet.test', {'name': 'defiant', 'domain_name': 'starfleet.test'})

    def test_virtual_machine_with_ip_address_host(self):
        self.assert_known_host('192.0.2.2', {'ip_address': '192.0.2.2'})

    def test_virtual_machine_without_host(self):
        raw_data = self.load_virtual_machine(None)
        guest = self.db.get(infrastructure.AbstractMachine)
        guest_os = self.db.get(infrastructure.SoftwareComponent)
        configuration = self.db.get(infrastructure.VirtualConfiguration)

        self.assertEqual('voyager', guest.name)
        self.assertFalse(self.db.filter(relations.Has, _to=configuration._id))
        self.db.get(relations.RefersTo, _from=configuration._id, _to=guest._id)
        self.db.get(relations.IsOn, _from=guest_os._id, _to=guest._id)
        organisation = self.db.get(tag.Tag, key='organisation', value='starfleet')
        for record in [guest, guest_os, configuration]:
            with self.subTest(model=type(record).__name__):
                self.db.get(relations.Proves, _from=raw_data._id, _to=record._id)
                self.db.get(relations.AppliesTo, _from=organisation._id, _to=record._id)
