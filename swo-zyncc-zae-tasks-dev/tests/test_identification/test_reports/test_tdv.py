# %%
from zae_data_models import relations
from zae_data_models.infrastructure import DbInstanceStatus, SoftwareComponentType

from taskrunner.task_utils.reporting import flatten_report_groups
from taskrunner.test.factories import files_factories, infrastructure_factories, oracle_db_factories
from taskrunner.test.utils import ArangoZaeTestCase

from identification.reports import tdv
from inventory.features import DbFeatureName
from raw_data_loading.provided.tdv import catalog


class TestTdv(ArangoZaeTestCase):
    def test_get_related_rac_node_statuses(self):
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(database, relations.IsConnected(), db_instance)

        with self.subTest('No related RAC instances'):
            self.assertIsNone(tdv.get_related_rac_node_statuses(db_instance))

        gv_instance = oracle_db_factories.GvInstanceFactory()

        rac_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=None)
        self.db.save_relation(database, relations.IsConnected(), rac_db_instance)
        self.db.save_relation(gv_instance, relations.Proves(), rac_db_instance)

        with self.subTest('Related RAC instance without status is ignored'):
            self.assertIsNone(tdv.get_related_rac_node_statuses(db_instance))

        rac_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN)
        self.db.save_relation(database, relations.IsConnected(), rac_db_instance)
        self.db.save_relation(gv_instance, relations.Proves(), rac_db_instance)

        with self.subTest('One related RAC instance'):
            self.assertEqual([DbInstanceStatus.OPEN], tdv.get_related_rac_node_statuses(db_instance))

        rac_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN)
        self.db.save_relation(database, relations.IsConnected(), rac_db_instance)
        self.db.save_relation(gv_instance, relations.Proves(), rac_db_instance)

        with self.subTest('Multiple related RAC instances, same status'):
            self.assertEqual([DbInstanceStatus.OPEN], tdv.get_related_rac_node_statuses(db_instance))

        rac_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.STARTED)
        self.db.save_relation(database, relations.IsConnected(), rac_db_instance)
        self.db.save_relation(gv_instance, relations.Proves(), rac_db_instance)

        with self.subTest('Multiple related RAC instances, multiple statuses'):
            self.assertCountEqual(
                [DbInstanceStatus.OPEN, DbInstanceStatus.STARTED],
                tdv.get_related_rac_node_statuses(db_instance),
            )

    def test_get_related_active_dataguard_statuses(self):
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        self.db.save_relation(database, relations.IsConnected(), db_instance)

        other_db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=DbFeatureName.AUDIT_VAULT.value)
        self.db.save_relation(other_db_feature, relations.BelongsTo(), database)

        with self.subTest('No related Active Data Guard feature'):
            self.assertIsNone(tdv.get_related_active_dataguard_statuses(database, db_instance))

        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=DbFeatureName.ACTIVE_DATA_GUARD.value)
        self.db.save_relation(db_feature, relations.BelongsTo(), database)

        adg_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=None)
        self.db.save_relation(database, relations.IsConnected(), adg_db_instance)

        with self.subTest('Related ADG instance without status is ignored'):
            self.assertIsNone(tdv.get_related_active_dataguard_statuses(database, db_instance))

        adg_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN)
        self.db.save_relation(database, relations.IsConnected(), adg_db_instance)

        with self.subTest('One related ADG instance'):
            self.assertEqual({DbInstanceStatus.OPEN}, tdv.get_related_active_dataguard_statuses(database, db_instance))

        adg_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN)
        self.db.save_relation(database, relations.IsConnected(), adg_db_instance)

        with self.subTest('Multiple related ADG instances, same status'):
            self.assertEqual({DbInstanceStatus.OPEN}, tdv.get_related_active_dataguard_statuses(database, db_instance))

        adg_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.STARTED)
        self.db.save_relation(database, relations.IsConnected(), adg_db_instance)

        with self.subTest('Multiple related ADG instances, multiple statuses'):
            self.assertEqual(
                {DbInstanceStatus.OPEN, DbInstanceStatus.STARTED},
                tdv.get_related_active_dataguard_statuses(database, db_instance),
            )

        other_database = infrastructure_factories.ConsolidatedDatabaseFactory()

        with self.subTest('No related Active Data Guard feature on other database'):
            self.assertIsNone(tdv.get_related_active_dataguard_statuses(other_database, db_instance))

    def test_fetch_db_data_sources(self):
        with self.subTest('No sources, so no evidence sets'):
            self.assertEqual([], tdv.fetch_db_data_sources([]))

        evidence_set = files_factories.EvidenceSetFactory(type='oracle_lms')

        ignored_mgmt_target = oracle_db_factories.MgmtTargetFactory(_evidence_set_id=evidence_set._id)

        with self.subTest('Only ignored sources, so no evidence sets'):
            self.assertEqual([], tdv.fetch_db_data_sources([ignored_mgmt_target]))

        gv_instance = oracle_db_factories.DbaAwsFactory(_evidence_set_id=evidence_set._id)

        with self.subTest('A relevant source'):
            self.assertEqual([evidence_set], tdv.fetch_db_data_sources([gv_instance]))

        dba_aws = oracle_db_factories.DbaAwsFactory(_evidence_set_id=evidence_set._id)

        with self.subTest('An ignored and relevant source'):
            self.assertEqual([evidence_set], tdv.fetch_db_data_sources([ignored_mgmt_target, dba_aws]))

        other_evidence_set = files_factories.EvidenceSetFactory(type='review_lite')
        v_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=other_evidence_set._id)

        with self.subTest('An ignored and multiple relevant sources'):
            self.assertCountEqual(
                [evidence_set, other_evidence_set],
                tdv.fetch_db_data_sources([ignored_mgmt_target, dba_aws, v_instance]),
            )

        ignored_evidence_set = files_factories.EvidenceSetFactory(type='provided')
        irrelevant_v_instance = oracle_db_factories.VInstanceFactory(_evidence_set_id=ignored_evidence_set._id)

        with self.subTest('Evidence set of incorrect type'):
            self.assertEqual([], tdv.fetch_db_data_sources([irrelevant_v_instance]))

    def test_check_correct_data_collection_single_tenant(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)

        oracle_lms_evidence_set = files_factories.EvidenceSetFactory(type='oracle_lms')

        with self.subTest('Proven by oracle_lms evidence'):
            self.assertIsNone(
                tdv.check_correct_data_collection_single_tenant(machine, db_instance, [oracle_lms_evidence_set]),
            )

        hp_ud_evidence_set = files_factories.EvidenceSetFactory(type='hp_ud')

        with self.subTest('Not proven by a database source'):
            self.assertIsInstance(
                tdv.check_correct_data_collection_single_tenant(machine, db_instance, [hp_ud_evidence_set]),
                str,
            )

        indirect_review_lite_evidence_set = files_factories.EvidenceSetFactory(
            name='bashir',
            type='review_lite',
        )

        with self.subTest('Not directly proven by review_lite source'):
            self.assertIsInstance(
                tdv.check_correct_data_collection_single_tenant(
                    machine,
                    db_instance,
                    [indirect_review_lite_evidence_set],
                ),
                str,
            )

        reconstructed_name = f'{machine.name}_{db_instance.name}'.lower()
        review_lite_evidence_set = files_factories.EvidenceSetFactory(name=reconstructed_name, type='review_lite')

        with self.subTest('Directly proven by review_lite source'):
            self.assertIsNone(
                tdv.check_correct_data_collection_single_tenant(machine, db_instance, [review_lite_evidence_set]),
            )

    def test_check_correct_data_collection_multi_tenant(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory()
        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()

        oracle_lms_evidence_set = files_factories.EvidenceSetFactory(type='oracle_lms')

        with self.subTest('Proven by oracle_lms evidence'):
            self.assertIsNone(
                tdv.check_correct_data_collection_multi_tenant(
                    machine,
                    db_instance,
                    database,
                    [oracle_lms_evidence_set],
                ),
            )

        hp_ud_evidence_set = files_factories.EvidenceSetFactory(type='hp_ud')

        with self.subTest('Not proven by a database source'):
            self.assertIsInstance(
                tdv.check_correct_data_collection_multi_tenant(machine, db_instance, database, [hp_ud_evidence_set]),
                str,
            )

        indirect_review_lite_evidence_set = files_factories.EvidenceSetFactory(
            name='bashir',
            type='review_lite',
        )

        with self.subTest('Not directly proven by review_lite source'):
            self.assertIsInstance(
                tdv.check_correct_data_collection_multi_tenant(
                    machine,
                    db_instance,
                    database,
                    [indirect_review_lite_evidence_set],
                ),
                str,
            )

        reconstructed_name = f'{machine.name}_{db_instance.name}~{database.name}'.lower()
        review_lite_evidence_set = files_factories.EvidenceSetFactory(name=reconstructed_name, type='review_lite')

        with self.subTest('Directly proven by review_lite source'):
            self.assertIsNone(
                tdv.check_correct_data_collection_multi_tenant(
                    machine,
                    db_instance,
                    database,
                    [review_lite_evidence_set],
                ),
            )

    def assert_single_general_completeness_error_contains(self, machine, member):
        errors = tdv.get_general_completeness_errors(machine)
        self.assertEqual(2, len(errors))
        self.assertIn(member, errors[0])

    def test_get_general_completeness_errors(self):
        unknown_machine_type_error = 'No known hardware details for this machine.'
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            _related={
                tdv.path_from_proven_to_evidence_file: [],
                tdv.path_to_hyper_v_configuration: [],
                tdv.path_to_kvm_configuration: [],
                tdv.path_to_ldom_configuration: [],
                tdv.path_to_lpar_configuration: [],
                tdv.path_to_ovm_configuration: [],
                tdv.path_to_vmware_virtual_configuration: [],
            },
        )

        with self.subTest('Machine without any related models'):
            self.assertIn(unknown_machine_type_error, tdv.get_general_completeness_errors(machine)[0])

        operating_system = infrastructure_factories.ConsolidatedSoftwareComponentFactory(
            name='aix',
            type=SoftwareComponentType.OPERATING_SYSTEM,
        )
        self.db.save_relation(operating_system, relations.IsOn(), machine)

        evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='provided')
        lpar_config = infrastructure_factories.ConsolidatedLparConfigurationFactory()
        machine._related[tdv.path_from_proven_to_evidence_file] = [evidence_file]
        machine._related[tdv.path_to_lpar_configuration] = [lpar_config]

        with self.subTest('LPAR machine not proven by CPU Queries'):
            self.assert_single_general_completeness_error_contains(machine, 'LPAR machine')

        self.db.update(operating_system._id, {'name': 'sunos', 'version': '5.10'})
        zone_config = infrastructure_factories.ConsolidatedZoneConfigurationFactory()
        machine._related[tdv.path_to_zone_configuration] = [zone_config]

        with self.subTest('Non-Global Solaris Zone without related global and not proven by CPU Queries'):
            errors = tdv.get_general_completeness_errors(machine)
            self.assertEqual(3, len(errors))
            self.assertTrue(all(unknown_machine_type_error or 'Non-Global Solaris Zone' in error for error in errors))

        cpu_queries_evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='cpu_queries')
        machine._related[tdv.path_from_proven_to_evidence_file] = [evidence_file, cpu_queries_evidence_file]

        with self.subTest('Non-Global Solaris Zone without related global'):
            self.assert_single_general_completeness_error_contains(machine, 'Non-Global Solaris Zone')

        self.db.update(operating_system._id, {'name': 'linux'})
        vmware_config = infrastructure_factories.ConsolidatedVmwareVirtualConfigurationFactory()
        machine._related[tdv.path_to_vmware_virtual_configuration] = [vmware_config]

        with self.subTest('VMware virtual machine not proven by Power CLI/RVTools'):
            self.assert_single_general_completeness_error_contains(machine, 'VMware virtual machine')

        power_cli_evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='power_cli')
        rvtools_evidence_file = files_factories.EvidenceFileFactory(identified_evidence_set_type='rv_tools')
        machine._related[tdv.path_from_proven_to_evidence_file] = [power_cli_evidence_file, rvtools_evidence_file]

        with self.subTest('VMware virtual machine proven by Power CLI/RVTools'):
            errors = tdv.get_general_completeness_errors(machine)
            self.assertIn(
                unknown_machine_type_error,
                tdv.get_general_completeness_errors(machine)[0],
            )

        hyper_v_config = infrastructure_factories.ConsolidatedHypervConfigurationFactory()
        machine._related[tdv.path_to_hyper_v_configuration] = [hyper_v_config]
        machine._related[tdv.path_from_virtual_machine_with_virtual_configuration_to_host_machine_has_relation] = []

        with self.subTest('Unknown host for Hyper-V Virtual machine'):
            self.assert_single_general_completeness_error_contains(machine, 'Hyper-V Virtual machine')

        machine._related[tdv.path_to_hyper_v_configuration] = []

        ovm_config = infrastructure_factories.ConsolidatedOvmConfigurationFactory()
        machine._related[tdv.path_to_ovm_configuration] = [ovm_config]
        machine._related[tdv.path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation] = []

        with self.subTest('Unknown host for OVM x86 Virtual machine'):
            self.assert_single_general_completeness_error_contains(machine, 'OVM x86 Virtual machine')

        machine._related[tdv.path_to_ovm_configuration] = []

        kvm_config = infrastructure_factories.ConsolidatedKvmConfigurationFactory()
        machine._related[tdv.path_to_kvm_configuration] = [kvm_config]
        machine._related[tdv.path_from_virtual_machine_with_virtual_configuration_to_host_machine_manages_relation] = []

        with self.subTest('Unknown host for Oracle Linux KVM Virtual machine'):
            self.assert_single_general_completeness_error_contains(machine, 'Oracle Linux KVM Virtual machine')

        machine._related[tdv.path_to_kvm_configuration] = []

        ldom_config = infrastructure_factories.ConsolidatedLdomConfigurationFactory(name='bashir')
        machine._related[tdv.path_to_ldom_configuration] = [ldom_config]

        with self.subTest('No Primary LDOM'):
            self.assert_single_general_completeness_error_contains(machine, 'Primary LDOM')

    def assert_single_db_instance_error_contains(self, machine, db_instance, member):
        db_instance_errors, contained_database_errors = tdv.get_db_completeness_errors(machine)
        self.assertEqual(1, len(db_instance_errors))
        self.assertEqual(1, len(db_instance_errors[db_instance]))
        self.assertIn(member, db_instance_errors[db_instance][0])
        self.assertEqual({}, contained_database_errors)

    def test_get_db_completeness_errors(self):
        machine = infrastructure_factories.ConsolidatedAbstractMachineFactory(
            _related={
                tdv.path_to_db_instance_from_abstract_machine: [],
            },
        )

        with self.subTest('Machine without any related models'):
            self.assertEqual(({}, {}), tdv.get_db_completeness_errors(machine))

        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.STARTED)
        evidence_set = files_factories.EvidenceSetFactory(type='oracle_lms')
        raw_data = oracle_db_factories.DbaAwsFactory(_evidence_set_id=evidence_set._id)

        machine._related[tdv.path_to_db_instance_from_abstract_machine] = [db_instance]
        self.db.save_relation(raw_data, relations.Proves(), db_instance)

        with self.subTest('DbInstance in STARTED status'):
            self.assert_single_db_instance_error_contains(machine, db_instance, DbInstanceStatus.STARTED)

        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)

        machine._related[tdv.path_to_db_instance_from_abstract_machine] = [db_instance]
        self.db.save_relation(raw_data, relations.Proves(), db_instance)

        with self.subTest('DbInstance in MOUNTED status'):
            self.assert_single_db_instance_error_contains(machine, db_instance, DbInstanceStatus.MOUNTED)

        database = infrastructure_factories.ConsolidatedDatabaseFactory()

        self.db.save_relation(database, relations.IsConnected(), db_instance)

        with self.subTest('DBInstance in MOUNTED status with connected database'):
            self.assert_single_db_instance_error_contains(machine, db_instance, DbInstanceStatus.MOUNTED)

        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        gv_instance = oracle_db_factories.GvInstanceFactory()
        rac_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN_MIGRATE)

        machine._related[tdv.path_to_db_instance_from_abstract_machine] = [db_instance]
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), rac_db_instance)
        self.db.save_relation(gv_instance, relations.Proves(), rac_db_instance)
        self.db.save_relation(raw_data, relations.Proves(), db_instance)

        with self.subTest('No OPEN RAC Nodes in RAC cluster'):
            self.assert_single_db_instance_error_contains(machine, db_instance, DbInstanceStatus.OPEN)

        db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.MOUNTED)
        database = infrastructure_factories.ConsolidatedDatabaseFactory()
        db_feature = infrastructure_factories.ConsolidatedDbFeatureFactory(name=DbFeatureName.ACTIVE_DATA_GUARD.value)
        adg_db_instance = infrastructure_factories.ConsolidatedDbInstanceFactory(status=DbInstanceStatus.OPEN_MIGRATE)

        machine._related[tdv.path_to_db_instance_from_abstract_machine] = [db_instance]
        self.db.save_relation(db_feature, relations.BelongsTo(), database)
        self.db.save_relation(database, relations.IsConnected(), db_instance)
        self.db.save_relation(database, relations.IsConnected(), adg_db_instance)
        self.db.save_relation(raw_data, relations.Proves(), db_instance)

        with self.subTest('No OPEN Active Dataguard instances'):
            self.assert_single_db_instance_error_contains(machine, db_instance, DbInstanceStatus.OPEN)

    def assert_raw_data_mappings_cover_headers(self, data, sheet_name):
        with self.subTest('No data'):
            self.assertEqual([], data['data'])

        section = next(section for section in catalog.SECTIONS if section['sheet_name'] == sheet_name)

        with self.subTest('Header is covered by raw data loading catalog'):
            column_keys = {report_field.column_key for report_field in flatten_report_groups(data['header'])}

            supported_header = set(section['ignored_columns']).union(section['mapping'])
            # Remove trailing empty column headers, to match generated column_keys with different nesting
            supported_header = {tuple(name for name in column_key if name) for column_key in supported_header}

            self.assertTrue(supported_header.issuperset(column_keys), msg=column_keys.difference(supported_header))

    def test_get_db_completeness_data(self):
        data = tdv.get_db_completeness_data()
        self.assert_raw_data_mappings_cover_headers(data, 'DB Completeness')

    def test_get_fmw_completeness_data(self):
        data = tdv.get_fmw_completeness_data()
        self.assert_raw_data_mappings_cover_headers(data, 'FMW Completeness')

    def test_get_machine_completeness_data(self):
        data = tdv.get_machine_completeness_data()
        self.assert_raw_data_mappings_cover_headers(data, 'Machine Completeness')
