# %%
from zae_data_models import oracle_db, relations

from taskrunner.test.factories import infrastructure_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase

from transformations import untransformed


class UntransfromedTests(ArangoZaeTestCase):
    def test_get_untransformed_counts(self):
        with self.subTest('No raw data in the database'):
            self.assertEqual({}, untransformed.get_untransformed_counts())

        version = oracle_db_factories.VVersionFactory()
        machine = infrastructure_factories.AbstractMachineFactory()
        self.db.save_relation(version, relations.Proves(), machine)

        with self.subTest('Only raw data which proves infrastructure'):
            self.assertEqual({}, untransformed.get_untransformed_counts())

        oracle_db_factories.VVersionFactory()
        oracle_db_factories.VSessionFactory.create_batch(size=6)

        with self.subTest('Some raw data which does not prove infrastructure'):
            self.assertEqual(
                {
                    oracle_db.VVersion.__table__: 1,
                    oracle_db.VSession.__table__: 6,
                },
                untransformed.get_untransformed_counts(),
            )
