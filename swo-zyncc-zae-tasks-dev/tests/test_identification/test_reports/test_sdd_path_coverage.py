# %%
from types import SimpleNamespace
from unittest import mock

from zae_data_models import infrastructure

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import ZaeTestCase

from identification import validators
from identification.reports.software_deployment_details import SddReport


class ContainedDatabasePathTest(ZaeTestCase):
    def test_returns_pluggable_databases(self):
        database = mock.Mock()
        pluggable = mock.Mock()
        with mock.patch.object(validators.db, 'get_related', return_value=[pluggable]):
            self.assertEqual(validators.get_contained_databases(database), [pluggable])

    def test_raises_when_database_is_neither_container_nor_contained(self):
        database = mock.Mock()
        missing = ObjectDoesNotExist('missing', None)
        with (
            mock.patch.object(validators.db, 'get_related', return_value=[]),
            mock.patch.object(validators.db, 'get_one_related', side_effect=missing),
            self.assertRaises(validators.exceptions.ValidationError),
        ):
            validators.get_contained_databases(database)


class MiddlewarePathTest(ZaeTestCase):
    def test_wbl_names_come_from_both_domain_relations(self):
        component = mock.Mock()
        with mock.patch.object(validators.db, 'get_related', return_value=[SimpleNamespace(name='AdminServer')]):
            self.assertEqual(validators.get_wbl_instance_names(component), {'AdminServer'})
            self.assertEqual(validators._get_wbl_cluster_names(component), {'AdminServer'})

    def test_custom_partitioned_objects_follow_primary_when_present(self):
        db_feature = mock.Mock()
        partitioned = SimpleNamespace(object_name='XX_CUSTOM')
        with mock.patch.object(validators.db, 'get_related', return_value=[partitioned]):
            self.assertTrue(validators.check_if_ebs_user_uses_custom_partitioned_objects(db_feature))

    def test_ebs_middleware_check_rejects_a_component_without_a_machine(self):
        missing = ObjectDoesNotExist('missing', None)
        with (
            mock.patch.object(validators.db, 'get_one_related', side_effect=missing),
            self.assertRaises(validators.exceptions.ValidationError),
        ):
            validators.check_has_ebs_and_other_middleware_components(mock.Mock())


class ProductWarningPathTest(ZaeTestCase):
    def _report(self):
        return SddReport(sheet_type='Database')

    def _patch_lookups(self):
        return mock.patch.multiple(
            'identification.reports.software_deployment_details.violations',
            get_oracle_databases_violating_sockets=mock.Mock(return_value=set()),
            get_oracle_databases_violating_vmware_sockets=mock.Mock(return_value=set()),
            get_oracle_databases_violating_threads=mock.Mock(return_value=set()),
            get_rac_violating_sockets=mock.Mock(return_value=set()),
            get_db_features_violating_standard_edition=mock.Mock(return_value=set()),
            get_oem_features_violating_standard_edition=mock.Mock(return_value=set()),
        )

    def test_instance_status_warning_uses_instance_paths(self):
        db_instance = SimpleNamespace(status=infrastructure.DbInstanceStatus.STARTED)
        with (
            self._patch_lookups(),
            mock.patch('identification.reports.software_deployment_details.db') as db,
        ):
            db.get_related.return_value = []
            db.get_related_iter.return_value = []
            warnings = self._report().get_product_warnings([], db_instance)
        self.assertIn('started', warnings[0].value)

    def test_database_argument_uses_database_paths(self):
        db_instance = SimpleNamespace(status=infrastructure.DbInstanceStatus.OPEN)
        database = SimpleNamespace()
        with (
            self._patch_lookups(),
            mock.patch('identification.reports.software_deployment_details.db') as db,
        ):
            db.get_related.return_value = []
            db.get_related_iter.return_value = []
            warnings = self._report().get_product_warnings([], db_instance, database=database)
        self.assertEqual('', warnings[0].value)
        self.assertEqual('', warnings[1].value)
