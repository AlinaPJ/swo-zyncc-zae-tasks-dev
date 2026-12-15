# %%
from unittest import mock

from zae_data_models import relations
from zae_data_models.infrastructure import SoftwareComponentType

from taskrunner.test.factories import infrastructure_factories, products_factories
from taskrunner.test.utils import ArangoZaeTestCase

from augmentation.reports import database_configuration


def get_values(line):
    return {field.header: field.value for field in line['data']}


class DatabaseConfigurationTest(ArangoZaeTestCase):
    def test_view_without_machines(self):
        view = database_configuration.get_database_configuration_view()

        self.assertEqual([], view['data'])
        self.assertEqual(
            [
                'Machine name',
                'Domain name',
                'Database instance name',
                'Database name',
                'Feature name',
                'Feature reliability',
                'Software product',
            ],
            [field.header for field in view['header']],
        )

    def test_view_lists_used_features_with_covering_products(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(name='machine1', domain_name='domain1')
        database_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(name='instance1')
        database = infrastructure_factories.ConsolidatedDatabaseFactory(name='database1')
        covered_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='partitioning', used=True)
        uncovered_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='tuning', used=True)
        unused_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name='unused', used=False)
        product = products_factories.SoftwareProductFactory(
            publisher='bashir',
            name='partitioning',
            version='1',
            edition='enterprise',
        )

        self.db.save_relation(database_component, relations.IsOn(), machine)
        self.db.save_relation(database_component, relations.Has(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        for db_feature in (covered_feature, uncovered_feature, unused_feature):
            self.db.save_relation(db_feature, relations.BelongsTo(), database)
        self.db.save_relation(product, relations.Covers(), covered_feature)

        view = database_configuration.get_database_configuration_view()

        self.assertEqual(1, len(view['data']))
        machine_line = view['data'][0]
        self.assertEqual({'Machine name': 'machine1', 'Domain name': 'domain1'}, get_values(machine_line))

        self.assertEqual(1, len(machine_line['children']))
        instance_line = machine_line['children'][0]
        self.assertEqual(
            {'Database instance name': 'instance1', 'Database name': 'database1'},
            get_values(instance_line),
        )

        features = {
            values['Feature name']: values['Software product'] for values in map(get_values, instance_line['children'])
        }
        self.assertEqual(
            {'partitioning': 'bashir partitioning 1 enterprise', 'tuning': 'N/A'},
            features,
        )

    def test_view_skips_database_components_without_database(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        database_component = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            type=SoftwareComponentType.DATABASE,
        )
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory()
        self.db.save_relation(database_component, relations.IsOn(), machine)
        self.db.save_relation(database_component, relations.Has(), db_instance)

        with mock.patch.object(database_configuration, 'logger') as logger:
            view = database_configuration.get_database_configuration_view()

        logger.warning.assert_called_once()
        self.assertIn('has no database', logger.warning.call_args.args[0])
        self.assertEqual(1, len(view['data']))
        self.assertEqual([], view['data'][0]['children'])

    @mock.patch('augmentation.reports.database_configuration.ExcelReport')
    def test_run_generates_report(self, excel_report):
        report = excel_report.return_value.__enter__.return_value

        result = database_configuration.run()

        excel_report.assert_called_once_with('6_database_configuration.xlsx')
        report.add_styled_nested_data_sheet.assert_called_once()
        self.assertEqual('Database Configuration', report.add_styled_nested_data_sheet.call_args.kwargs['name'])
        self.assertEqual({'file~6_database_configuration.xlsx': True}, result)
