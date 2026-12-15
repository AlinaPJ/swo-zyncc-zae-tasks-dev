# %%
from zae_data_models import files

from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase

from discovery import skip_hardware_evidence


class SkipHardwareEvidenceTest(ArangoZaeTestCase):
    def test_run(self):
        cpu_queries = files_factories.EvidenceFileFactory.create(
            identified_evidence_set_type='cpu_queries',
            _loaded=False,
        )
        generic = files_factories.EvidenceFileFactory.create(identified_evidence_set_type='generic', _loaded=False)
        provided_tdv = files_factories.EvidenceFileFactory.create(
            identified_evidence_set_type='provided',
            identified_type='tdv',
            _loaded=False,
        )
        ebs_fnd_user = files_factories.EvidenceFileFactory.create(
            identified_evidence_set_type='ebs',
            identified_type='fnd_user',
            _loaded=False,
        )

        with self.subTest('No hardware infrastructure report provided'):
            result = skip_hardware_evidence.run()
            self.assertEqual(0, len(result['skipped_evidence_files']))

            self.assertCountEqual(
                [cpu_queries, generic, provided_tdv, ebs_fnd_user],
                self.db.filter(files.EvidenceFile, _loaded=False),
            )

        hardware_infrastructure_report = files_factories.EvidenceFileFactory.create(
            identified_evidence_set_type='provided',
            identified_type='hardware_infrastructure',
            _loaded=False,
        )

        with self.subTest('Hardware infrastructure report provided'):
            result = skip_hardware_evidence.run()
            self.assertEqual(1, len(result['skipped_evidence_files']))

            self.assertCountEqual(
                [generic, provided_tdv, ebs_fnd_user, hardware_infrastructure_report],
                self.db.filter(files.EvidenceFile, _loaded=False),
            )
