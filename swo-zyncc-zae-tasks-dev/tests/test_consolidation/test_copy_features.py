# %%
from zae_data_models import relations

from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from consolidation import copy_features
from shared import consolidated_paths as paths

path_to_own_features = paths.ConsolidatedDatabase.to_db_feature


class CopyFeaturesTest(ArangoZaeTestCase):
    def test_copy_features_belonging_directly_to_backed_up_database(self):
        """Regression: features directly on the backed up database are still copied."""
        primary_database = infrastructure_factories.ConsolidatedDatabaseFactory(name='enterprise')
        feature = infrastructure_factories.ConsolidatedDbFeatureFactory(
            name='Real Application Clusters',
            used=True,
        )
        self.db.save_relation(feature, relations.BelongsTo(), primary_database)

        dr_database = infrastructure_factories.ConsolidatedDatabaseFactory(name='enterprise')
        self.db.save_relation(dr_database, relations.BacksUp(), primary_database)

        copy_features.copy_features_to_recovery_database()

        with self.subTest('Feature is copied to the recovery database'):
            copied_features = self.db.get_related(dr_database, path_to_own_features)
            self.assertEqual(1, len(copied_features))
            self.assertEqual('Real Application Clusters', copied_features[0].name)
        with self.subTest('Original feature still belongs to the primary database'):
            primary_features = self.db.get_related(primary_database, path_to_own_features)
            self.assertIn(feature._id, [primary_feature._id for primary_feature in primary_features])

    def test_pluggable_database_backed_up_independently_of_its_container(self):
        """A pluggable database can be in DR even when its container CDB is not.

        Each database is matched to its recovery counterpart solely via its own BacksUp
        relation, not inferred from a container-level pairing.
        """
        primary_container = infrastructure_factories.ConsolidatedDatabaseFactory()
        primary_pdb = infrastructure_factories.ConsolidatedDatabaseFactory(name='defiant')
        self.db.save_relation(primary_container, relations.Contains(), primary_pdb)

        feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='Tuning Pack', used=True)
        self.db.save_relation(feature, relations.BelongsTo(), primary_pdb)

        # No DR counterpart for the container, only for the pluggable database itself
        dr_container = infrastructure_factories.ConsolidatedDatabaseFactory()
        dr_pdb = infrastructure_factories.ConsolidatedDatabaseFactory(name='defiant-dr')
        self.db.save_relation(dr_container, relations.Contains(), dr_pdb)
        self.db.save_relation(dr_pdb, relations.BacksUp(), primary_pdb)

        copy_features.copy_features_to_recovery_database()

        with self.subTest('Feature is copied to the pluggable database in DR'):
            copied_features = self.db.get_related(dr_pdb, path_to_own_features)
            self.assertEqual(1, len(copied_features))
            self.assertEqual('Tuning Pack', copied_features[0].name)
        with self.subTest('Container with no BacksUp relation of its own gets nothing'):
            self.assertEqual([], self.db.get_related(dr_container, path_to_own_features))

    def test_container_backed_up_does_not_imply_its_pluggable_databases_are(self):
        """A container CDB can be in DR while one of its pluggable databases is not.

        A BacksUp relation between containers must not be used to infer that a same-named
        contained database on each side is paired too.
        """
        primary_container = infrastructure_factories.ConsolidatedDatabaseFactory()
        primary_pdb = infrastructure_factories.ConsolidatedDatabaseFactory(name='voyager')
        self.db.save_relation(primary_container, relations.Contains(), primary_pdb)

        feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='Real Application Clusters', used=True)
        self.db.save_relation(feature, relations.BelongsTo(), primary_pdb)

        # Same-named pluggable database exists on the recovery side, but with no BacksUp relation
        dr_container = infrastructure_factories.ConsolidatedDatabaseFactory()
        dr_pdb = infrastructure_factories.ConsolidatedDatabaseFactory(name='voyager')
        self.db.save_relation(dr_container, relations.Contains(), dr_pdb)
        self.db.save_relation(dr_container, relations.BacksUp(), primary_container)

        copy_features.copy_features_to_recovery_database()

        self.assertEqual([], self.db.get_related(dr_pdb, path_to_own_features))
