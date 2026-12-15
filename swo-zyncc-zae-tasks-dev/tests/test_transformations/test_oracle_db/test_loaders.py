# %%
from zae_data_models import infrastructure, oracle_db, relations

from taskrunner.test.factories import files_factories, generic_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase

from inventory.features import DbFeatureName
from shared import raw_paths as paths
from transformations.exceptions import LoaderError
from transformations.oracle_db import loaders


class LoadersTest(ArangoZaeTestCase):
    def test_store_database_feature_usage(self):
        path_to_source = paths.compose_field(paths.proves_from(oracle_db.DbaTables), '_id')

        raw_data_does_not_exist = oracle_db_factories.DbaTablesFactory(table_name='DBA_PDBS', num_rows='-942')
        loaders.store_database_feature_usage(None, None, raw_data_does_not_exist)

        with self.subTest('Non-positive row count means feature is not used'):
            self.db.get(
                infrastructure.DbFeature,
                name=DbFeatureName.MULTITENANT.value,
                used=False,
                **{path_to_source: raw_data_does_not_exist._id},
            )

        evidence_file = files_factories.EvidenceFileFactory()
        evidence_set = files_factories.EvidenceSetFactory()
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
        raw_data = oracle_db_factories.DbaTablesFactory(
            _evidence_set_id=evidence_set._id,
            table_name='DBA_PDBS',
            num_rows='3',
        )
        self.db.save_relation(raw_data, relations.FoundIn(), evidence_file)

        with self.subTest('No linked processed metadata'):
            with self.assertRaises(LoaderError):
                loaders.store_database_feature_usage(None, None, raw_data)

        processed_metadata = generic_factories.ProcessedMetadataFactory(
            _evidence_set_id=evidence_set._id,
            name='Bach',
        )
        self.db.save_relation(processed_metadata, relations.FoundIn(), evidence_file)

        with self.subTest('No linked processed metadata with a date'):
            with self.assertRaises(LoaderError):
                loaders.store_database_feature_usage(None, None, raw_data)

        execution_date = '2020-01-01_20:20:20'
        processed_metadata = generic_factories.ProcessedMetadataFactory(
            _evidence_set_id=evidence_set._id,
            date=execution_date,
        )
        self.db.save_relation(processed_metadata, relations.FoundIn(), evidence_file)

        loaders.store_database_feature_usage(None, None, raw_data)

        self.db.get(
            infrastructure.DbFeature,
            name=DbFeatureName.MULTITENANT.value,
            used=True,
            last_observation_date='2020-01-01T20:20:00+00:00',
            **{path_to_source: raw_data._id},
        )
