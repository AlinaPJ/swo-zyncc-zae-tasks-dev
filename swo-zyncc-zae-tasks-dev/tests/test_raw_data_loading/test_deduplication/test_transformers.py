from zae_data_models import files, fnms, oracle_db, relations

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.graphdb import model_graph
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from raw_data_loading.deduplication import transformers


class PrepareDeduplicationTest(ArangoZaeTestCase):
    def test_get_deduplicatable_model_counts(self) -> None:
        with self.subTest('Counts for single model'):
            self.db.save(
                oracle_db.VInstance(
                    _evidence_set_id='files_evidence_set/01',
                    host_name='bashir',
                    instance_name='uss',
                ),
            )
            self.db.save(
                oracle_db.VInstance(
                    _evidence_set_id='files_evidence_set/01',
                    host_name='mark',
                    instance_name='defiant',
                ),
            )
            self.assertEqual(
                2,
                transformers.get_deduplicatable_model_counts([oracle_db.VInstance])[oracle_db.VInstance],
            )
            self.assertEqual(
                len(self.db.all(oracle_db.VInstance)),
                sum(transformers.get_deduplicatable_model_counts([oracle_db.VInstance]).values()),
            )
        with self.subTest('Counts for multiple models'):
            self.db.save(
                oracle_db.UserRolePrivs(
                    _evidence_set_id='files_evidence_set/01',
                    granted_role='crusher',
                    username='phlox',
                ),
            )
            self.db.save(
                oracle_db.VOption(_evidence_set_id='files_evidence_set/01864', parameter='station', value='uss'),
            )
            self.db.save(
                oracle_db.VOption(_evidence_set_id='files_evidence_set/01864', parameter='station', value='deep space'),
            )
            self.assertEqual(
                1,
                transformers.get_deduplicatable_model_counts([oracle_db.UserRolePrivs])[oracle_db.UserRolePrivs],
            )
            self.assertEqual(
                2,
                transformers.get_deduplicatable_model_counts([oracle_db.VOption])[oracle_db.VOption],
            )
            self.assertEqual(
                3,
                sum(
                    transformers.get_deduplicatable_model_counts(
                        [oracle_db.UserRolePrivs, oracle_db.VOption],
                    ).values(),
                ),
            )
        with self.subTest('Counts for model with no saved objects'):
            self.assertEqual(
                0,
                sum(transformers.get_deduplicatable_model_counts([oracle_db.VDataguardConfig])),
            )

    def test_distribute_weights(self) -> None:
        with self.subTest('Single weight distribution'):
            weights = [
                ('reliant', 3),
                ('voyager', 5),
                ('enterprise', 7),
            ]
            self.assertEqual(
                [
                    [('enterprise', 7), ('voyager', 5), ('reliant', 3)],
                ],
                transformers.distribute_weights(weights, parts=1),
            )
        with self.subTest('Distribute weights in two parts'):
            weights = [
                ('reliant', 1),
                ('voyager', 8),
                ('enterprise', 10),
            ]
            self.assertEqual(
                [
                    [('enterprise', 10)],
                    [('voyager', 8), ('reliant', 1)],
                ],
                transformers.distribute_weights(weights, parts=2),
            )
        with self.subTest('Distribute weights in three parts'):
            weights = [
                ('reliant', 5),
                ('voyager', 1),
                ('enterprise', 10),
                ('defiant', 3),
                ('deep space', 7),
            ]
            self.assertEqual(
                [
                    [('enterprise', 10)],
                    [('deep space', 7), ('voyager', 1)],
                    [('reliant', 5), ('defiant', 3)],
                ],
                transformers.distribute_weights(weights, parts=3),
            )

    def test_get_related_models(self) -> None:
        with self.subTest('Two related models but only that in _from direction is populated'):
            self.assertEqual(
                {
                    fnms.InventoryDevice: [fnms.Application],
                    fnms.Application: [],
                },
                transformers.get_related_models([fnms.Application, fnms.InventoryDevice]),
            )
            self.assertTrue(
                any(fnms.InventoryDevice in graph_to for graph_to in model_graph.get_model_info(fnms.Application).tos),
            )
        with self.subTest('Model is related but related model not in input list'):
            self.assertEqual(
                {
                    fnms.InventoryDevice: [],
                },
                transformers.get_related_models([fnms.InventoryDevice]),
            )
        with self.subTest('Multiple related models'):
            self.assertEqual(
                {
                    fnms.InventoryDevice: [fnms.Application, fnms.Installation],
                    fnms.Installation: [],
                    fnms.Application: [],
                },
                transformers.get_related_models([fnms.Application, fnms.Installation, fnms.InventoryDevice]),
            )


class DeduplicationTest(ArangoZaeTestCase):
    def perform_deduplications(self) -> tuple[dict[str, int], dict[str, int]]:
        model_deduplication_counts = transformers.perform_deduplication(oracle_db.VInstance, model_graph)
        relation_deduplication_counts = transformers.perform_deduplication_relation(relations.FoundIn)
        return model_deduplication_counts, relation_deduplication_counts

    def test_deduplicate_counts(self) -> None:
        # Create three instances from same evidence set with equal fields
        evidence_file = files.EvidenceFile(path='')
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_3 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')

        self.db.save_relation(instance_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(instance_2, relations.FoundIn(), evidence_file)
        self.db.save_relation(instance_3, relations.FoundIn(), evidence_file)

        model_deduplication_counts, relation_deduplication_counts = self.perform_deduplications()

        self.assertEqual(1, model_deduplication_counts['groups_deduplicated'])
        self.assertEqual(2, model_deduplication_counts['removed_objects'])
        self.assertEqual(1, relation_deduplication_counts['groups_deduplicated'])
        self.assertEqual(2, relation_deduplication_counts['removed_relations'])

    def test_deduplicate_equal_from_same_evidence(self) -> None:
        # Create two instances from same evidence set with equal fields
        evidence_file = files.EvidenceFile(path='')
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        self.db.save_relation(instance_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(instance_2, relations.FoundIn(), evidence_file)

        self.perform_deduplications()

        self.assertEqual(1, len(self.db.all(oracle_db.VInstance)))
        self.assertEqual(1, len(self.db.all(relations.FoundIn)))

    def test_deduplicate_equal_from_different_evidence_set(self) -> None:
        # Create multiple evidence sets, each with an evidence file
        evidence_file_1 = files.EvidenceFile(path='')
        evidence_file_2 = files.EvidenceFile(path='')

        # Create two instances from different evidence files and evidence sets, but with equal fields
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/02', host_name='foo', instance_name='bar')
        self.db.save_relation(instance_1, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(instance_2, relations.FoundIn(), evidence_file_2)

        self.perform_deduplications()

        self.assertEqual(2, len(self.db.all(oracle_db.VInstance)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))

    def test_deduplicate_different_values_from_same_evidence_set(self) -> None:
        # Create an evidence set with an evidence file
        evidence_file = files.EvidenceFile(path='')

        # Create two instances from same evidence file but with different values for fields
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(
            _evidence_set_id='files_evidence_set/01',
            host_name='baz',
            instance_name='ditto',
        )
        self.db.save_relation(instance_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(instance_2, relations.FoundIn(), evidence_file)

        self.perform_deduplications()

        self.assertEqual(2, len(self.db.all(oracle_db.VInstance)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))

    def test_deduplicate_different_values_from_different_evidence_set(self) -> None:
        # Create two instances from different evidence sets and with different values for fields
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(
            _evidence_set_id='files_evidence_set/02',
            host_name='baz',
            instance_name='ditto',
        )
        self.db.save(instance_1)
        self.db.save(instance_2)

        self.perform_deduplications()

        self.assertEqual(2, len(self.db.all(oracle_db.VInstance)))

    def test_deduplicate_same_values_different_evidence_files_same_set(self) -> None:
        # Create one evidence set with two evidence files
        evidence_file_1a = files.EvidenceFile(path='')
        evidence_file_1b = files.EvidenceFile(path='')

        # Create two instances from different evidence files but with same values for fields
        instance_1 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        instance_2 = oracle_db.VInstance(_evidence_set_id='files_evidence_set/01', host_name='foo', instance_name='bar')
        self.db.save_relation(instance_1, relations.FoundIn(), evidence_file_1a)
        self.db.save_relation(instance_2, relations.FoundIn(), evidence_file_1b)

        self.perform_deduplications()

        self.assertEqual(1, len(self.db.all(oracle_db.VInstance)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))


class SubsetFieldCombinationsTest(ZaeTestCase):
    def test_get_subset_field_combinations(self) -> None:
        field_combinations_list = [
            ['name', 'db_unique_name', 'created', 'controlfile_created', 'dataguard_broker', 'dbid'],
            ['name'],
            ['dbid', 'open_mode', 'database_role'],
            [],
            ['primary_db_unique_name', 'dbid', 'dataguard_broker', 'open_mode', 'db_unique_name', 'database_role'],
        ]
        self.assertEqual(
            [{'open_mode', 'database_role', 'dbid'}, {'name'}],
            transformers.get_subset_field_combinations(field_combinations_list),
        )


class DeduplicationSubsetTest(ArangoZaeTestCase):
    def perform_deduplication_subset(self) -> dict[str, int]:
        results = transformers.perform_deduplication_subset(oracle_db.DbaCubes, model_graph)
        transformers.perform_deduplication_relation(relations.FoundIn)
        return results

    def test_deduplicate_subset(self) -> None:
        """Deduplicate all subsets into the primary objects."""
        evidence_file = files.EvidenceFile(path='')

        cube_0 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='zero',
            aw_name='wynn',
        )
        cube_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='leaven',
        )
        cube_2 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='hypercube',
            aw_name='filmore',
        )

        cube_0_sub_1 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', owner='izon', aw_name='wynn')
        cube_1_sub_1 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', owner='izon', cube_name='cube')
        cube_1_sub_2 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', aw_name='leaven')
        cube_2_sub_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            cube_name='hypercube',
            aw_name='filmore',
        )

        self.db.save_relation(cube_0, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_2, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_0_sub_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_1_sub_1, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_1_sub_2, relations.FoundIn(), evidence_file)
        self.db.save_relation(cube_2_sub_1, relations.FoundIn(), evidence_file)

        results = self.perform_deduplication_subset()

        self.assertEqual(4, results['field_combinations'])
        self.assertEqual(4, results['removed_objects'])
        self.assertEqual(3, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(3, len(self.db.all(relations.FoundIn)))
        for subset in [cube_0_sub_1, cube_1_sub_1, cube_1_sub_2, cube_2_sub_1]:
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(oracle_db.DbaCubes, _id=subset._id)

    def test_deduplicate_subset_from_different_evidence_set(self) -> None:
        """Nothing deduplicated, different evidence sets."""
        evidence_file_1 = files.EvidenceFile(path='')
        evidence_file_2 = files.EvidenceFile(path='')

        cube_0 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='zero',
            aw_name='wynn',
        )
        cube_0_alt = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/02', owner='izon', aw_name='wynn')

        self.db.save_relation(cube_0, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_0_alt, relations.FoundIn(), evidence_file_2)

        results = self.perform_deduplication_subset()

        self.assertEqual(1, results['field_combinations'])
        self.assertEqual(0, results['removed_objects'])
        self.assertEqual(2, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))

    def test_deduplicate_subset_based_on_evidence_set(self) -> None:
        """Deduplicated to the object from the same evidence set."""
        evidence_file_1 = files.EvidenceFile(path='')
        evidence_file_2 = files.EvidenceFile(path='')

        cube_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='leaven',
        )
        cube_1_remake = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/02',
            owner='izon',
            cube_name='cube',
            aw_name='watanabe',
        )

        cube_1_sub_1 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', owner='izon', cube_name='cube')

        self.db.save_relation(cube_1, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_remake, relations.FoundIn(), evidence_file_2)
        self.db.save_relation(cube_1_sub_1, relations.FoundIn(), evidence_file_1)

        results = self.perform_deduplication_subset()

        self.assertEqual(1, results['field_combinations'])
        self.assertEqual(1, results['removed_objects'])
        self.assertEqual(2, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))
        with self.assertRaises(ObjectDoesNotExist):
            self.db.get(oracle_db.DbaCubes, _id=cube_1_sub_1._id)

    def test_deduplicate_multiple_options_in_same_evidence_set(self) -> None:
        """Nothing deduplicated, multiple options in same evidence set."""
        evidence_file_1 = files.EvidenceFile(path='')

        cube_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='leaven',
        )
        cube_1_remake = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='watanabe',
        )

        cube_1_sub_1 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', owner='izon', cube_name='cube')

        self.db.save_relation(cube_1, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_remake, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_sub_1, relations.FoundIn(), evidence_file_1)

        results = self.perform_deduplication_subset()

        self.assertEqual(1, results['field_combinations'])
        self.assertEqual(0, results['removed_objects'])
        self.assertEqual(3, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(3, len(self.db.all(relations.FoundIn)))

    def test_deduplicate_single_option_in_same_evidence_set(self) -> None:
        """Deduplicated, single option in same evidence set."""
        evidence_file_1 = files.EvidenceFile(path='')

        cube_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='leaven',
        )
        cube_1_remake = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='watanabe',
        )

        cube_1_sub_1 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', cube_name='cube', aw_name='leaven')

        self.db.save_relation(cube_1, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_remake, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_sub_1, relations.FoundIn(), evidence_file_1)

        results = self.perform_deduplication_subset()

        self.assertEqual(1, results['field_combinations'])
        self.assertEqual(1, results['removed_objects'])
        self.assertEqual(2, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(2, len(self.db.all(relations.FoundIn)))
        with self.assertRaises(ObjectDoesNotExist):
            self.db.get(oracle_db.DbaCubes, _id=cube_1_sub_1._id)

    def test_deduplicate_supersets_have_some_overlap(self) -> None:
        """Nothing deduplicated, supersets have overlap for required fields, but also have other attributes, so ignored."""
        evidence_file_1 = files.EvidenceFile(path='')

        cube_1 = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='leaven',
        )
        cube_1_remake = oracle_db.DbaCubes(
            _evidence_set_id='files_evidence_set/01',
            owner='izon',
            cube_name='cube',
            aw_name='watanabe',
        )

        cube_0 = oracle_db.DbaCubes(_evidence_set_id='files_evidence_set/01', owner='izon', cube_name='zero')

        self.db.save_relation(cube_1, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_1_remake, relations.FoundIn(), evidence_file_1)
        self.db.save_relation(cube_0, relations.FoundIn(), evidence_file_1)

        results = self.perform_deduplication_subset()

        self.assertEqual(1, results['field_combinations'])
        self.assertEqual(0, results['removed_objects'])
        self.assertEqual(3, len(self.db.all(oracle_db.DbaCubes)))
        self.assertEqual(3, len(self.db.all(relations.FoundIn)))
