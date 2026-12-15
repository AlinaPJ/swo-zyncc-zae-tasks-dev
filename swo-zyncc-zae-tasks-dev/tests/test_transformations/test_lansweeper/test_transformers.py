# %%
from taskrunner.test.factories import files_factories, lansweeper_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.lansweeper import transformers


class ParseIpAddressTest(ArangoZaeTestCase):
    def setUp(self):
        super().setUp()
        self.evidence_set = files_factories.EvidenceSetFactory()

    def create_device(self, ip_address, **kwargs):
        return lansweeper_factories.AllDevicesFactory(
            **{
                'ip_address': ip_address,
                '_evidence_set_id': self.evidence_set._id,
                '_reference_key': None,
                '_ignored': False,
                **kwargs,
            },
        )

    def test_none_is_not_transformed(self):
        device = self.create_device(None)

        self.assertEqual({}, transformers.parse_ip_address(None, device))

    def test_unique_ip_address_is_kept(self):
        device = self.create_device('10.0.0.1')
        self.create_device('10.0.0.2')

        self.assertEqual({'ip_address': '10.0.0.1'}, transformers.parse_ip_address('10.0.0.1', device))

    def test_shared_ip_address_is_dropped(self):
        device = self.create_device('10.0.0.1')
        other_device = self.create_device('10.0.0.1')

        self.assertEqual({}, transformers.parse_ip_address('10.0.0.1', device))
        self.assertEqual({}, transformers.parse_ip_address('10.0.0.1', other_device))

    def test_ip_address_shared_outside_evidence_set_or_reference_key_is_kept(self):
        device = self.create_device('10.0.0.1')
        self.create_device('10.0.0.1', _evidence_set_id=files_factories.EvidenceSetFactory()._id)
        self.create_device('10.0.0.1', _reference_key={'site': 'deep space nine'})

        self.assertEqual({'ip_address': '10.0.0.1'}, transformers.parse_ip_address('10.0.0.1', device))

    def test_ip_address_shared_with_ignored_record_is_kept(self):
        device = self.create_device('10.0.0.1')
        self.create_device('10.0.0.1', _ignored=True)

        self.assertEqual({'ip_address': '10.0.0.1'}, transformers.parse_ip_address('10.0.0.1', device))

    def test_shared_ip_address_within_reference_key_is_dropped(self):
        reference_key = {'site': 'deep space nine'}
        device = self.create_device('10.0.0.1', _reference_key=reference_key)
        self.create_device('10.0.0.1', _reference_key=reference_key)

        self.assertEqual({}, transformers.parse_ip_address('10.0.0.1', device))
