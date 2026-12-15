# %%
from zae_data_models import files, provided, relations

from taskrunner import exceptions
from taskrunner.test.factories import files_factories, provided_factories
from taskrunner.test.utils import ArangoZaeTestCase

from discovery import unload_evidence_sets


class UnloadEvidenceSetsDatabaseTest(ArangoZaeTestCase):
    def test_unload_evidence_sets(self):
        with self.subTest('Add an evidence set that should not be removed'):
            self.generate_test_evidence()

            self.assertEqual(
                (0, '0 evidence set(s), 0 evidence file(s), and 0 raw data object(s) were removed.'),
                unload_evidence_sets.unload_evidence_sets(),
            )
            self.assert_database_counts(1)

        self.db.clear_all()

        with self.subTest('Remove single evidence set and unload its evidence files'):
            self.generate_test_evidence(_to_be_removed=True)

            self.assertEqual(
                (1, '1 evidence set(s), 2 evidence file(s), and 2 raw data object(s) were removed.'),
                unload_evidence_sets.unload_evidence_sets(),
            )
            self.assert_database_counts(0)

        self.db.clear_all()

        with self.subTest('Remove multiple evidence sets and unload all related files from database'):
            self.generate_test_evidence(size=5, _to_be_removed=True)

            self.assertEqual(
                (5, '5 evidence set(s), 10 evidence file(s), and 10 raw data object(s) were removed.'),
                unload_evidence_sets.unload_evidence_sets(),
            )
            self.assert_database_counts(0)

        self.db.clear_all()

        with self.subTest('Remove only marked evidence sets among multiple evidence sets'):
            self.generate_test_evidence(size=4)
            created_records = self.generate_test_evidence(size=2, _to_be_removed=True)

            self.assertEqual(
                (2, '2 evidence set(s), 4 evidence file(s), and 4 raw data object(s) were removed.'),
                unload_evidence_sets.unload_evidence_sets(),
            )

            self.assert_expected_records_removed(created_records)
            self.assert_database_counts(4)

    def generate_test_evidence(self, size=1, _to_be_removed=False):
        """Generate `size` groups of related evidence sets, evidence files, and raw data records.

        Args:
            size (int): the amount of test evidence sets to generate
            _to_be_removed (bool): whether or not the evidence sets should be removed

        Returns:
            list[Record]: The created EvidenceSet(s), EvidenceFile(s), and RawDataRecord(s)

        """
        evidence_sets = files_factories.EvidenceSetFactory.create_batch(size, _to_be_removed=_to_be_removed)
        evidence_files = files_factories.EvidenceFileFactory.create_batch(size)
        raw_data_records = provided_factories.FmwCompletenessFactory.create_batch(size)

        secondary_evidence_files = files_factories.EvidenceFileFactory.create_batch(size)
        secondary_raw_data_records = provided_factories.MachineCompletenessFactory.create_batch(size)

        for evidence_set, evidence_file, raw_data_record, secondary_evidence_file, secondary_raw_data_record in zip(
            evidence_sets,
            evidence_files,
            raw_data_records,
            secondary_evidence_files,
            secondary_raw_data_records,
            strict=True,
        ):
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
            self.db.save_relation(raw_data_record, relations.FoundIn(), evidence_file)

            self.db.save_relation(evidence_set, relations.Contains(), secondary_evidence_file)
            self.db.save_relation(secondary_raw_data_record, relations.FoundIn(), secondary_evidence_file)

        return [
            *evidence_sets,
            *evidence_files,
            *raw_data_records,
            *secondary_evidence_files,
            *secondary_raw_data_records,
        ]

    def assert_expected_records_removed(self, records_to_remove):
        for record in records_to_remove:
            with self.assertRaises(exceptions.ObjectDoesNotExist):
                self.db.get(record.__class__, _id=record._id)

    def assert_database_counts(self, expected_evidence_set_count):
        """Check number of remaining objects in database.

        Expect certain number of evidence sets and twice as much evidence files, raw data and relations.

        """
        models_to_count = [
            files.EvidenceSet,
            files.EvidenceFile,
            provided.FmwCompleteness,
            provided.MachineCompleteness,
            relations.Contains,
            relations.FoundIn,
        ]
        expected_counts = {
            model.__table__: (
                expected_evidence_set_count
                if model in [files.EvidenceSet, provided.FmwCompleteness, provided.MachineCompleteness]
                else 2 * expected_evidence_set_count
            )
            for model in models_to_count
        }

        self.assertEqual(expected_counts, self.db.table_counts(models_to_count))
