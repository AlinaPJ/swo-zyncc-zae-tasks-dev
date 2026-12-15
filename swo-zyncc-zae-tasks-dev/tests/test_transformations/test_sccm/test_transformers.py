# %%
from taskrunner.test.factories import files_factories, sccm_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.sccm import transformers


class VirtualOrCloudRelatedVRSystemTest(ArangoZaeTestCase):
    def test_virtual_or_cloud_related_v_r_system(self):
        evidence_set = files_factories.EvidenceSetFactory()
        computer_system = sccm_factories.VGsComputerSystemFactory(
            resource_id='1',
            manufacturer='Microsoft Corporation',
            _evidence_set_id=evidence_set._id,
        )

        with self.subTest('No VRSystem is virtual'):
            self.assertEqual(
                {'machine_type': 'virtual'},
                transformers.virtual_or_cloud_related_v_r_system(None, computer_system),
            )

        sccm_factories.VRSystemFactory(
            resource_id='1',
            ad_site_name='FRDC01',
            distinguished_name=None,
            _evidence_set_id=evidence_set._id,
        )
        self.clear_caches()

        with self.subTest('Non-azure VRSystem is virtual'):
            self.assertEqual(
                {'machine_type': 'virtual'},
                transformers.virtual_or_cloud_related_v_r_system(None, computer_system),
            )

        cloud_evidence_set = files_factories.EvidenceSetFactory()
        cloud_computer_system = sccm_factories.VGsComputerSystemFactory(
            resource_id='1',
            manufacturer='Microsoft Corporation',
            _evidence_set_id=cloud_evidence_set._id,
        )
        sccm_factories.VRSystemFactory(
            resource_id='1',
            ad_site_name='Azure-West',
            _evidence_set_id=cloud_evidence_set._id,
        )

        with self.subTest('Azure VRSystem is cloud'):
            self.assertEqual(
                {'machine_type': 'cloud'},
                transformers.virtual_or_cloud_related_v_r_system(None, cloud_computer_system),
            )
