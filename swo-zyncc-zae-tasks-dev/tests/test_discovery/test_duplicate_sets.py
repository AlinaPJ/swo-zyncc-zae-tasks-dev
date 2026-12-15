# %%
import factory

from zae_data_models import relations

from taskrunner.consts import settings
from taskrunner.task_utils.impacts import Impact
from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase

from discovery import duplicate_sets


class DuplicateSetsTest(ArangoZaeTestCase):
    def test_identify_duplicate_evidence_sets(self):
        bashir_evidence_sets = files_factories.EvidenceSetFactory.create_batch(
            size=4,
            name='bashir',
            collection_id='bashir',
            received_date=factory.Iterator(['2023-07-09', '2023-02-02', '2023-02-02', '2023-02-02']),
            type='review_lite',
        )

        with self.subTest('Duplicate evidence sets with valid dates, choose newest evidence set'):
            self.assertEqual(
                ([set(bashir_evidence_sets)], [bashir_evidence_sets[0]], Impact.WARNING),
                duplicate_sets.identify_duplicate_evidence_sets(bashir_evidence_sets),
            )

        crusher_evidence_sets = files_factories.EvidenceSetFactory.create_batch(
            size=4,
            name='crusher',
            collection_id='crusher',
            received_date=None,
            type='oracle_db',
            path=factory.Iterator(['path/1', 'path/8', 'path/6', 'path/4']),
        )

        with self.subTest('Duplicate evidence sets which are identical, choose first if sorted by path'):
            self.assertEqual(
                ([set(crusher_evidence_sets)], [crusher_evidence_sets[0]], Impact.WARNING),
                duplicate_sets.identify_duplicate_evidence_sets(crusher_evidence_sets),
            )

        bones_evidence_sets = files_factories.EvidenceSetFactory.create_batch(
            size=4,
            name='bones',
            collection_id='bones',
            received_date=None,
            type='oracle_lms',
            path=factory.Iterator(['path/1', 'path/8', 'path/6', 'path/4']),
        )
        for number_of_evidence_files, bones_evidence_set in enumerate(bones_evidence_sets, 1):
            for n in range(number_of_evidence_files):
                evidence_file = files_factories.EvidenceFileFactory(name=f'evidence_file_{n}')
                self.db.save_relation(bones_evidence_set, relations.Contains(), evidence_file)

        with self.subTest('Duplicate evidence sets with different evidence files, can not choose so load all'):
            result = duplicate_sets.identify_duplicate_evidence_sets(bones_evidence_sets)
            self.assertEqual([set(bones_evidence_sets)], result[0])
            self.assertCountEqual(bones_evidence_sets, result[1])
            self.assertEqual(Impact.ERROR, result[2])

        zyncc_workflow_evidence_sets = files_factories.EvidenceSetFactory.create_batch(
            size=4,
            name='zyncc_metadata',
            collection_id='zyncc_metadata',
            received_date=None,
            type='zyncc_workflow',
            path=factory.Iterator(['path/1', 'path/8', 'path/6', 'path/4']),
        )
        for number_of_evidence_files, zyncc_workflow_evidence_set in enumerate(zyncc_workflow_evidence_sets, 1):
            for n in range(number_of_evidence_files):
                evidence_file = files_factories.EvidenceFileFactory(name=f'evidence_file_{n}')
                self.db.save_relation(zyncc_workflow_evidence_set, relations.Contains(), evidence_file)

        with self.subTest('Duplicate zyncc_workflow sets with different evidence files, load all without erroring'):
            result = duplicate_sets.identify_duplicate_evidence_sets(zyncc_workflow_evidence_sets)
            self.assertEqual([set(zyncc_workflow_evidence_sets)], result[0])
            self.assertCountEqual(zyncc_workflow_evidence_sets, result[1])
            self.assertEqual(Impact.SUCCESS, result[2])

        solo_evidence_sets = files_factories.EvidenceSetFactory.create_batch(
            size=4,
            name=factory.Iterator(['phlox', 'pulaski', 'emh', "t'ana"]),
            collection_id=None,
            type='sap',
        )

        with self.subTest('No duplicate evidence sets'):
            self.assertEqual(
                ([], [], Impact.SUCCESS),
                duplicate_sets.identify_duplicate_evidence_sets(solo_evidence_sets),
            )

    def test_has_identical_files(self):
        crusher_directory = settings.input_path / 'crusher'
        crusher_directory.mkdir()
        crusher_file = crusher_directory / 'doctor-cpuq.txt'
        crusher_file.write_text('Test data')
        crusher_evidence_set = files_factories.EvidenceSetFactory()
        crusher_evidence_file = files_factories.EvidenceFileFactory(name='doctor-cpuq.txt', path=str(crusher_file))
        self.db.save_relation(crusher_evidence_set, relations.Contains(), crusher_evidence_file)

        bashir_directory = settings.input_path / 'bashir'
        bashir_directory.mkdir()
        bashir_file = bashir_directory / 'doctor-cpuq.txt'
        bashir_file.write_text('Test data')
        bashir_evidence_set = files_factories.EvidenceSetFactory()
        bashir_evidence_file = files_factories.EvidenceFileFactory(name='doctor-cpuq.txt', path=str(bashir_file))
        self.db.save_relation(bashir_evidence_set, relations.Contains(), bashir_evidence_file)

        with self.subTest('Identical evidence sets'):
            self.assertTrue(duplicate_sets.has_identical_files([bashir_evidence_set, crusher_evidence_set]))

        (bashir_directory / 'doctor-cpuq.txt').write_text('Different content')

        with self.subTest('Evidence sets with identically names files with different file sizes'):
            self.assertFalse(duplicate_sets.has_identical_files([bashir_evidence_set, crusher_evidence_set]))

        (bashir_directory / 'doctor-cpuq.txt').write_text('Test data')
        self.db.update(bashir_evidence_file._id, {'name': 'julian-cpuq.txt'})

        with self.subTest('Evidence sets with differently named files'):
            self.assertFalse(duplicate_sets.has_identical_files([bashir_evidence_set, crusher_evidence_set]))

    def test_valid_dates(self):
        with self.subTest('No available dates'):
            duplicate_evidence_sets = files_factories.EvidenceSetFactory.build_batch(size=3, received_date=None)
            self.assertFalse(duplicate_sets.valid_dates(duplicate_evidence_sets))

        with self.subTest('Unknown dates'):
            duplicate_evidence_sets = files_factories.EvidenceSetFactory.build_batch(size=3, received_date='Unknown')
            self.assertFalse(duplicate_sets.valid_dates(duplicate_evidence_sets))

        with self.subTest('Valid dates'):
            duplicate_evidence_sets = files_factories.EvidenceSetFactory.build_batch(size=3, received_date='2023-07-09')
            self.assertTrue(duplicate_sets.valid_dates(duplicate_evidence_sets))

        with self.subTest('Mix of valid and invalid dates'):
            duplicate_evidence_sets = files_factories.EvidenceSetFactory.build_batch(
                size=3,
                received_date=factory.Iterator([None, ' ', 'Unknown', '2023-02-02']),
            )
            self.assertFalse(duplicate_sets.valid_dates(duplicate_evidence_sets))
