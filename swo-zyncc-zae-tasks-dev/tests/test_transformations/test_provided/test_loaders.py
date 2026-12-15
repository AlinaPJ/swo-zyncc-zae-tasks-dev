# %%
from zae_data_models import infrastructure

from taskrunner.test.factories import provided_factories
from taskrunner.test.utils import ArangoZaeTestCase

from shared import raw_paths as paths
from transformations.provided import loaders


class LoadersTest(ArangoZaeTestCase):
    def test_database_completeness_normalizes_primary_cdb_root_and_pdb_seed_name(self):
        """Primary cdb_root/pdb_seed instance names are normalized to cdb$root/pdb$seed.

        cdb_root/pdb_seed primary instance names are normalized to cdb$root/pdb$seed, other
        instance names are passed through unchanged.
        """
        for instance, expected_name in [
            ('cdb_root', 'cdb$root'),
            ('pdb_seed', 'pdb$seed'),
            ('orclpdb1', 'orclpdb1'),
        ]:
            with self.subTest(instance=instance):
                raw_data_model = provided_factories.DatabaseCompletenessFactory(
                    machine_name='enterprise',
                    domain=None,
                    container='orclcdb',
                    instance=instance,
                    disaster_recovery_machine=None,
                    edition=None,
                    version=None,
                    options=None,
                    packs=None,
                    oem=None,
                )

                loaders.database_completeness({}, {'bu_location': {}, 'env': {}}, raw_data_model)

                self.db.get(infrastructure.Database, name=expected_name)

    def test_database_completeness_normalizes_dr_cdb_root_and_pdb_seed_name(self):
        """Disaster recovery cdb_root/pdb_seed instance names are normalized to cdb$root/pdb$seed.

        cdb_root/pdb_seed disaster recovery instance names are normalized to cdb$root/pdb$seed
        the same way as the primary side, other instance names are passed through unchanged.
        """
        for dr_instance, expected_name in [
            ('cdb_root', 'cdb$root'),
            ('pdb_seed', 'pdb$seed'),
            ('orclpdb1_dr', 'orclpdb1_dr'),
        ]:
            with self.subTest(dr_instance=dr_instance):
                raw_data_model = provided_factories.DatabaseCompletenessFactory(
                    machine_name='enterprise',
                    domain=None,
                    container='orclcdb',
                    instance='orclpdb1',
                    disaster_recovery_machine='defiant',
                    disaster_recovery_container='orclcdb_dr',
                    disaster_recovery_instance=dr_instance,
                    disaster_recovery_solution=None,
                    edition=None,
                    version=None,
                    options=None,
                    packs=None,
                    oem=None,
                )

                loaders.database_completeness({}, {'bu_location': {}, 'env': {}}, raw_data_model)

                self.db.get(infrastructure.Database, name=expected_name)

    def test_database_completeness_links_pluggable_database_to_its_own_dr_counterpart(self):
        """Test that pluggable databases link directly to their own DR instances via BacksUp, independently of the CDB-level BacksUp relation.

        The pluggable database is linked by BacksUp to its own DR instance, independently
        of the container-level BacksUp relation between the two CDBs.
        """
        raw_data_model = provided_factories.DatabaseCompletenessFactory(
            machine_name='enterprise',
            domain=None,
            container='orclcdb',
            instance='orclpdb1',
            disaster_recovery_machine='defiant',
            disaster_recovery_container='orclcdb_dr',
            disaster_recovery_instance='orclpdb1_dr',
            disaster_recovery_solution=None,
            edition=None,
            version=None,
            options=None,
            packs=None,
            oem=None,
        )

        loaders.database_completeness({}, {'bu_location': {}, 'env': {}}, raw_data_model)

        primary_pdb = self.db.get(infrastructure.Database, name='orclpdb1')
        dr_pdb = self.db.get(infrastructure.Database, name='orclpdb1_dr')

        backed_up_databases = self.db.get_related(dr_pdb, paths.Database.to_backed_up_database)
        self.assertEqual([primary_pdb._id], [database._id for database in backed_up_databases])
