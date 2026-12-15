from zae_data_models import relations

from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from raw_data_loading.deduplication import relations as _relations


class RelationsTest(ArangoZaeTestCase):
    def test_update_relations_self(self) -> None:
        different_database = infrastructure_factories.ConsolidatedDatabaseFactory()

        database_to_keep = infrastructure_factories.ConsolidatedDatabaseFactory()

        other_database = infrastructure_factories.ConsolidatedDatabaseFactory()
        contained_database = infrastructure_factories.ConsolidatedDatabaseFactory()

        # One side of the relation is an id to remove, the other is a different database
        self.db.save_relation(different_database, relations.Contains(), contained_database)
        self.db.save_relation(other_database, relations.Contains(), different_database)
        # One side of the relation is the id to keep, the other is the one being removed
        self.db.save_relation(database_to_keep, relations.Contains(), contained_database)
        self.db.save_relation(other_database, relations.Contains(), database_to_keep)
        # Same id being removed on both sides of the relation
        self.db.save_relation(other_database, relations.Contains(), other_database)
        # Different ids being removed on either side of the relation
        self.db.save_relation(other_database, relations.Contains(), contained_database)

        mappings = [
            [database_to_keep._id, [other_database._id, contained_database._id]],
        ]
        _relations.update_relations(mappings, {relations.Contains}, {relations.Contains})

        contains = self.db.all(relations.Contains)

        with self.subTest('No relations were removed or added'):
            self.assertEqual(6, len(contains))

        with self.subTest('Only database to keep and different database are referenced in relations'):
            self.assertEqual(
                {database_to_keep._id, different_database._id},
                {
                    *{relation._from for relation in contains},
                    *{relation._to for relation in contains},
                },
            )
