# %%
from unittest import mock

from zae_data_models import relations

from taskrunner.test.factories import infrastructure_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification import exceptions, validators
from licensing import exceptions as licensing_exceptions


class ValidatorsTest(ArangoZaeTestCase):
    def test_is_multitenant_db_feature_licensable(self):
        # 4 databases in container database
        multitenant_db_features = infrastructure_factories.ConsolidatedDbFeatureFactory.create_batch(
            size=5,
            name='Multitenant',
        )

        db_container1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db1 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db3 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db4 = infrastructure_factories.ConsolidatedDatabaseFactory()

        db_instance1 = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='19.0.0.0.0')
        self.db.save_relation(software, relations.Has(), db_instance1)
        self.db.save_relation(db_container1, relations.IsConnected(), db_instance1)

        self.db.save_relation(multitenant_db_features[0], relations.BelongsTo(), db_container1)
        self.db.save_relation(multitenant_db_features[1], relations.BelongsTo(), db1)
        self.db.save_relation(multitenant_db_features[2], relations.BelongsTo(), db2)
        self.db.save_relation(multitenant_db_features[3], relations.BelongsTo(), db3)
        self.db.save_relation(multitenant_db_features[4], relations.BelongsTo(), db4)

        self.db.save_relation(db_container1, relations.Contains(), db1)
        self.db.save_relation(db_container1, relations.Contains(), db2)
        self.db.save_relation(db_container1, relations.Contains(), db3)
        self.db.save_relation(db_container1, relations.Contains(), db4)

        for db_feature in multitenant_db_features:
            with self.subTest('Db contains 4 dbs with custom names - Multitenant is licensable'):
                self.assertTrue(validators.is_multitenant_db_feature_licensable(db_feature))

        # 2 databases in container database
        multitenant_db_features = infrastructure_factories.ConsolidatedDbFeatureFactory.create_batch(
            size=4,
            name='Multitenant',
        )

        db_container2 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db5 = infrastructure_factories.ConsolidatedDatabaseFactory(name='pdb$seed')
        db6 = infrastructure_factories.ConsolidatedDatabaseFactory(name='cdb$root')
        db7 = infrastructure_factories.ConsolidatedDatabaseFactory()

        db_instance5 = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='12.0.0.0.0')
        self.db.save_relation(software, relations.Has(), db_instance5)
        self.db.save_relation(db_container2, relations.IsConnected(), db_instance5)

        self.db.save_relation(multitenant_db_features[0], relations.BelongsTo(), db_container2)
        self.db.save_relation(multitenant_db_features[1], relations.BelongsTo(), db5)
        self.db.save_relation(multitenant_db_features[2], relations.BelongsTo(), db6)
        self.db.save_relation(multitenant_db_features[3], relations.BelongsTo(), db7)

        self.db.save_relation(db_container2, relations.Contains(), db5)
        self.db.save_relation(db_container2, relations.Contains(), db6)
        self.db.save_relation(db_container2, relations.Contains(), db7)

        for db_feature in multitenant_db_features:
            with self.subTest(
                'Db contains 1 db with custom name, which is not enough - Multitenant is used but NOT licensable',
            ):
                self.assertFalse(validators.is_multitenant_db_feature_licensable(db_feature))

        # database is not a container
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='Multitenant')
        db8 = infrastructure_factories.ConsolidatedDatabaseFactory()

        db_instance8 = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='12.0.0.0.0')
        self.db.save_relation(software, relations.Has(), db_instance8)
        self.db.save_relation(db8, relations.IsConnected(), db_instance8)

        self.db.save_relation(db_feature, relations.BelongsTo(), db8)

        with self.subTest('Db is not a container nor is contained- Multitenant is NOT licensable'):
            with self.assertRaises(exceptions.ValidationError):
                validators.is_multitenant_db_feature_licensable(db_feature)

        # Multitenant feature does not belong to any database
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='Multitenant')

        with self.subTest('Multitenant feature does not belong to database - Multitenant is NOT licensable'):
            with self.assertRaises(exceptions.ValidationError):
                validators.is_multitenant_db_feature_licensable(db_feature)

        # Multitenant option is free for DB version 19c if end user is configuring up to 3 PDB's (CDB is not counted)

        # 6 databases in instance: container, seed, root CDB's, and 3 PDB's
        multitenant_db_features = infrastructure_factories.ConsolidatedDbFeatureFactory.create_batch(
            size=6,
            name='Multitenant',
        )

        db_container3 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db8 = infrastructure_factories.ConsolidatedDatabaseFactory(name='pdb$seed')
        db9 = infrastructure_factories.ConsolidatedDatabaseFactory(name='cdb$root')
        db10 = infrastructure_factories.ConsolidatedDatabaseFactory()
        db11 = infrastructure_factories.ConsolidatedDatabaseFactory()

        db_instance9 = infrastructure_factories.ConsolidatedDbInstanceFactory()
        software = infrastructure_factories.ConsolidatedSoftwareComponentFactory(version='19.0.0.0.0')

        self.db.save_relation(software, relations.Has(), db_instance9)
        self.db.save_relation(db_container3, relations.IsConnected(), db_instance9)

        self.db.save_relation(multitenant_db_features[0], relations.BelongsTo(), db_container3)
        self.db.save_relation(multitenant_db_features[1], relations.BelongsTo(), db8)
        self.db.save_relation(multitenant_db_features[2], relations.BelongsTo(), db9)
        self.db.save_relation(multitenant_db_features[3], relations.BelongsTo(), db10)
        self.db.save_relation(multitenant_db_features[4], relations.BelongsTo(), db11)

        self.db.save_relation(db_container3, relations.Contains(), db8)
        self.db.save_relation(db_container3, relations.Contains(), db9)
        self.db.save_relation(db_container3, relations.Contains(), db10)
        self.db.save_relation(db_container3, relations.Contains(), db11)

        for db_feature in multitenant_db_features[:-1]:
            with self.subTest('Too few contained databases, multitenant is used but is NOT licensable'):
                self.assertFalse(validators.is_multitenant_db_feature_licensable(db_feature))

        with self.subTest('Last DB contains no PDBs - Multitenant is NOT licensable'):
            with self.assertRaises(exceptions.ValidationError):
                validators.is_multitenant_db_feature_licensable(multitenant_db_features[-1])

    def test_check_if_should_be_enterprise_edition(self):
        software_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory()
        abstract_machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        self.db.save_relation(software_component, relations.IsOn(), abstract_machine)
        mock_metrics_non_standard_edition_included = [
            {
                'name': 'Something that should be run SE',
                'key': 'something_that_should_be_run_SE',
                'metric': mock.Mock(
                    side_effect=[licensing_exceptions.InapplicableError(object_id='not_important/here1234asdf')],
                ),
            },
            {
                'name': 'Something that should not be run',
                'key': 'something_that_should_not_be_run',
                'metric': mock.Mock(side_effect=[Exception('This mock metric should never have been run!')]),
            },
            {
                'name': 'Something that should not be run if case is sensitive SE',
                'key': 'something_that_should_not_be_run_if_case_is_sensitive_se',
                'metric': mock.Mock(side_effect=[Exception('This mock metric should never have been run!')]),
            },
        ]
        mock_metrics_all_blank = [
            {
                'name': ' SE',
                'key': '_SE',
                'metric': mock.Mock(return_value=[{}, [], []]),
            },
            {
                'name': ' SE1-2',
                'key': '_SE1-2',
                'metric': mock.Mock(return_value=[{}, [], []]),
            },
            {
                'name': 'Something else SE1-2',
                'key': 'something_else_SE1-2',
                'metric': mock.Mock(return_value=[{}, [], []]),
            },
        ]
        mock_metrics_all_errors = [
            {
                'name': 'Inapplicable_1 SE',
                'key': 'inapplicable_1_SE',
                'metric': mock.Mock(
                    side_effect=[licensing_exceptions.InapplicableError(object_id='not_important/here1234asdf')],
                ),
            },
            {
                'name': 'Inapplicable_2 SE1-2',
                'key': 'inapplicable_2_SE1-2',
                'metric': mock.Mock(
                    side_effect=[licensing_exceptions.InapplicableError(object_id='not_important/here1234asdf')],
                ),
            },
            {
                'name': 'inapplicable_3 SE',
                'key': 'inapplicable_3_SE',
                'metric': mock.Mock(
                    side_effect=[licensing_exceptions.InapplicableError(object_id='not_important/here1234asdf')],
                ),
            },
        ]
        mock_metrics_one_output = [
            {
                'name': 'SE',
                'key': '_SE',
                'metric': mock.Mock(return_value=[{}, [], []]),
            },
            {
                'name': ' SE',
                'key': '_SE',
                'metric': mock.Mock(return_value=[{'something': 1234}, [], []]),
            },
            {
                'name': ' SE',
                'key': '_SE',
                'metric': mock.Mock(return_value=[{}, [], []]),
            },
        ]
        mock_metrics_licensing_exception = [
            {
                'name': ' SE',
                'key': '_SE',
                'metric': mock.Mock(side_effect=[licensing_exceptions.SizeCalculationError()]),
            },
        ]
        with mock.patch('identification.validators.METRICS', mock_metrics_non_standard_edition_included):
            with self.subTest('Metrics that do not end with "_SE", or "_SE1-2" are not run'):
                # the metrics that should not run will throw an unhandled exception if they are run,
                # if the exception is raised the filtering in the validator is not working.
                validators.check_if_should_be_enterprise_edition(software_component)

        with mock.patch('identification.validators.METRICS', mock_metrics_all_blank):
            with self.subTest('No metrics return an output or raise any InapplicableErrors causes validation to fail'):
                with self.assertRaisesRegex(
                    exceptions.ValidationError,
                    'Not all SE/SE1-2 metrics raised an InapplicableError',
                ):
                    validators.check_if_should_be_enterprise_edition(software_component)

        with mock.patch('identification.validators.METRICS', mock_metrics_all_errors):
            with self.subTest('All metrics raise InapplicableError causes Validation to pass'):
                self.assertIsNone(validators.check_if_should_be_enterprise_edition(software_component))

        with mock.patch('identification.validators.METRICS', mock_metrics_one_output):
            with self.subTest('A metric returns an output causes a ValidationError'):
                with self.assertRaises(exceptions.ValidationError):
                    validators.check_if_should_be_enterprise_edition(software_component)

        with mock.patch('identification.validators.METRICS', mock_metrics_licensing_exception):
            with self.subTest('A metric raises a LicensingError causing a ValidationError'):
                with self.assertRaises(exceptions.ValidationError):
                    validators.check_if_should_be_enterprise_edition(software_component)
