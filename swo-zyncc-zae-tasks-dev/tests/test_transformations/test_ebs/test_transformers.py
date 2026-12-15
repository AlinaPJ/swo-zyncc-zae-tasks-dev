# %%
from datetime import UTC, date, datetime

from zae_data_models import relations

from taskrunner.test.factories import files_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations.ebs import transformers


class TransformersTest(ArangoZaeTestCase):
    def test_get_oldest_ebs_collection_date(self):
        evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='ebs')

        with self.subTest('No Dual'):
            today = datetime.now(UTC).date()
            self.assertEqual(
                today,
                transformers.get_oldest_ebs_collection_date().date(),
            )

        dual = oracle_db_factories.DualFactory(sysdate=None)
        self.db.save_relation(dual, relations.FoundIn(), evidence_file)
        self.clear_caches()

        with self.subTest('Dual without a date'):
            today = datetime.now(UTC).date()
            self.assertEqual(
                today,
                transformers.get_oldest_ebs_collection_date().date(),
            )

        dual = oracle_db_factories.DualFactory(sysdate='20220603')
        self.db.save_relation(dual, relations.FoundIn(), evidence_file)
        self.clear_caches()

        with self.subTest('Single Dual'):
            self.assertEqual(
                date(2022, 6, 3),
                transformers.get_oldest_ebs_collection_date().date(),
            )

        dual = oracle_db_factories.DualFactory(sysdate='19900101')
        self.db.save_relation(dual, relations.FoundIn(), evidence_file)
        dual = oracle_db_factories.DualFactory(sysdate='20230709')
        self.db.save_relation(dual, relations.FoundIn(), evidence_file)
        self.clear_caches()

        with self.subTest('Multiple Duals'):
            self.assertEqual(
                date(1990, 1, 1),
                transformers.get_oldest_ebs_collection_date().date(),
            )
