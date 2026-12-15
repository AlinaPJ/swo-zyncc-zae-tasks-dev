from zae_data_models import files, generic, oracle_db, relations

from taskrunner.exceptions import ObjectDoesNotExist
from taskrunner.test.utils import SimpleArangoZaeTestCase

from raw_data_loading import csv_utils
from raw_data_loading.oracle_lms.options import processors
from shared import raw_paths as paths

from tests.test_raw_data_loading.utils import TestDataMixin


class ProcessorsTest(TestDataMixin, SimpleArangoZaeTestCase):
    def test_process_options(self):
        self.reference_key = ('MACHINE_ID', 'DB_NAME', 'TIMESTAMP', 'INSTANCE_NAME')
        self.non_empty_columns = (
            'SQL_ERROR_CODE',
            'COL010',
            'COL020',
            'COL030',
            'COL040',
            'COL050',
            'COL060',
            'COL070',
            'COL080',
            'COL090',
            'COL100',
            'COL110',
            'COL120',
            'COL130',
            'COL140',
            'COL150',
            'COL160',
        )
        self.common_mappings = {}
        self.single_mappings = {}
        self.path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')

        with self.subTest('Multiple mappings, related mappings and sub mappings'):
            path_test_file = self.get_data_path(filename='multiple_related_sub_mappings.csv', test_path=__file__)
            evidence_set = files.EvidenceSet(path='')
            evidence_file = files.EvidenceFile(name='multiple_related_sub_mappings.csv')
            csv_data = csv_utils.get_csv_lines(path_test_file)
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

            feature_usage_statistics_mappings = {
                'model_class': oracle_db.DbaFeatureUsageStatistics,
                'grouping_key': None,
                'mappings': {},
            }
            multiple_mappings = {
                ('ACTIVE_DATA_GUARD', '11gr1'): [
                    (
                        generic.ProcessedMetadata,
                        {
                            'COL020': 'dest_id',
                        },
                    ),
                    (
                        oracle_db.VArchiveDestStatus,
                        {
                            'COL040': 'dest_name',
                        },
                    ),
                ],
            }
            related_mappings = {
                ('OEM', 'GRID_CONTROL+11g'): [
                    (
                        oracle_db.MgmtTargets,
                        {
                            'COL020': 'host_name',
                        },
                    ),
                    (
                        oracle_db.MgmtLicenseDefinitions,
                        {
                            'COL040': 'pack_display_label',
                        },
                        [
                            (relations.JoinedWith, oracle_db.MgmtTargets),
                        ],
                    ),
                ],
            }
            sub_mappings = {
                ('ADVANCED_SECURITY', 'SECUREFILES_ENCRYPTION'): {
                    'DBA_LOBS': (
                        oracle_db.DbaLobs,
                        {
                            'COL020': 'owner',
                        },
                    ),
                    'DBA_TABLES': (
                        oracle_db.DbaTables,
                        {
                            'COL020': 'inmemory',
                        },
                    ),
                },
            }
            processors.process_options(
                csv_data,
                evidence_file,
                self.reference_key,
                self.non_empty_columns,
                self.common_mappings,
                self.single_mappings,
                multiple_mappings,
                related_mappings,
                sub_mappings,
                feature_usage_statistics_mappings,
            )
            self.path_to_evidence_file = paths.compose_field(paths.RawDataModel.to_evidence_file, '_id')
            self.db.get(
                generic.ProcessedMetadata,
                dest_id='22',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            self.db.get(
                oracle_db.VArchiveDestStatus,
                dest_name='Crusher',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            self.db.get(
                oracle_db.DbaLobs,
                owner='Pulaski',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            self.db.get(
                oracle_db.MgmtTargets,
                host_name='Bashir',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            path_to_joined_relation = paths.OracleDbMgmtLicenseDefinitions.to_mgmt_targets
            self.db.filter(
                oracle_db.MgmtLicenseDefinitions,
                select_related=[path_to_joined_relation],
                pack_display_label='NX',
            )

            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(
                    oracle_db.DbaTables,
                    inmemory='Pulaski',
                    **{self.path_to_evidence_file: evidence_file._id},
                )

        with self.subTest('Dba tables and feature usage statistics'):
            path_test_file = self.get_data_path(filename='fus_dba_tables.csv', test_path=__file__)
            evidence_set = files.EvidenceSet(path='')
            evidence_file = files.EvidenceFile(name='fus_dba_tables.csv')
            csv_data = csv_utils.get_csv_lines(path_test_file)
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

            multiple_mappings = {}
            related_mappings = {}
            sub_mappings = {
                ('ADVANCED_SECURITY', 'SECUREFILES_ENCRYPTION'): {
                    'DBA_TABLES': (
                        oracle_db.DbaTables,
                        {
                            'COL020': 'table_name',
                        },
                    ),
                },
            }
            feature_usage_statistics_mappings = {
                'model_class': oracle_db.DbaFeatureUsageStatistics,
                'grouping_key': ('name', 'version', 'dbid'),
                'mappings': {
                    ('DBA_FEATURE_USAGE_STATISTICS', 'FEATURE_INFO'): {
                        'COL010': 'name',
                        'COL020': 'version',
                        'COL100': 'dbid',
                    },
                },
            }
            processors.process_options(
                csv_data,
                evidence_file,
                self.reference_key,
                self.non_empty_columns,
                self.common_mappings,
                self.single_mappings,
                multiple_mappings,
                related_mappings,
                sub_mappings,
                feature_usage_statistics_mappings,
            )
            self.db.get(
                oracle_db.DbaFeatureUsageStatistics,
                name='Deep Space 9',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            self.db.get(
                oracle_db.DbaTables,
                table_name='Bashir',
                **{self.path_to_evidence_file: evidence_file._id},
            )

        with self.subTest('Grouping key and number of rows derivation'):
            path_test_file = self.get_data_path(filename='grouping_key_and_num_rows.csv', test_path=__file__)
            evidence_set = files.EvidenceSet(path='')
            evidence_file = files.EvidenceFile(name='grouping_key_and_num_rows.csv')
            csv_data = csv_utils.get_csv_lines(path_test_file)
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

            multiple_mappings = {}
            related_mappings = {}
            sub_mappings = {
                ('ADVANCED_SECURITY', 'SECUREFILES_ENCRYPTION'): {
                    'DBA_TABLES': (
                        oracle_db.DbaTables,
                        {
                            'COL020': 'table_name',
                        },
                    ),
                },
            }
            feature_usage_statistics_mappings = {
                'model_class': oracle_db.DbaFeatureUsageStatistics,
                'grouping_key': ('name', 'version', 'dbid'),
                'mappings': {
                    ('DBA_FEATURE_USAGE_STATISTICS', 'FEATURE_INFO'): {
                        'COL020': 'name',
                        'COL030': 'version',
                        'COL100': 'dbid',
                    },
                },
            }
            processors.process_options(
                csv_data,
                evidence_file,
                self.reference_key,
                self.non_empty_columns,
                self.common_mappings,
                self.single_mappings,
                multiple_mappings,
                related_mappings,
                sub_mappings,
                feature_usage_statistics_mappings,
            )
            self.db.get(
                oracle_db.DbaFeatureUsageStatistics,
                name='Spatial',
                dbid='22',
                version='12.23.1.1',
                **{self.path_to_evidence_file: evidence_file._id},
            )
            self.db.get(
                oracle_db.DbaTables,
                table_name='Crusher',
                num_rows='1',
                **{self.path_to_evidence_file: evidence_file._id},
            )

        with self.subTest('SQL error code'):
            path_test_file = self.get_data_path(filename='sql_error_code.csv', test_path=__file__)
            evidence_set = files.EvidenceSet(path='')
            evidence_file = files.EvidenceFile(name='sql_error_code.csv')
            csv_data = csv_utils.get_csv_lines(path_test_file)
            self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

            multiple_mappings = {}
            related_mappings = {}
            sub_mappings = {}
            feature_usage_statistics_mappings = {
                'model_class': oracle_db.DbaFeatureUsageStatistics,
                'grouping_key': ('name', 'version', 'dbid'),
                'mappings': {
                    ('DBA_FEATURE_USAGE_STATISTICS', 'FEATURE_INFO'): {
                        'COL020': 'name',
                        'COL030': 'version',
                        'COL100': 'dbid',
                    },
                },
            }
            processors.process_options(
                csv_data,
                evidence_file,
                self.reference_key,
                self.non_empty_columns,
                self.common_mappings,
                self.single_mappings,
                multiple_mappings,
                related_mappings,
                sub_mappings,
                feature_usage_statistics_mappings,
            )
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(
                    oracle_db.DbaFeatureUsageStatistics,
                    dbid='55',
                    **{self.path_to_evidence_file: evidence_file._id},
                )
            with self.assertRaises(ObjectDoesNotExist):
                self.db.get(
                    oracle_db.DbaFeatureUsageStatistics,
                    dbid='44',
                    **{self.path_to_evidence_file: evidence_file._id},
                )

            with self.subTest('Empty Columns'):
                path_test_file = self.get_data_path(filename='empty_columns.csv', test_path=__file__)
                evidence_set = files.EvidenceSet(path='')
                evidence_file = files.EvidenceFile(name='empty_columns.csv')
                csv_data = csv_utils.get_csv_lines(path_test_file)
                self.db.save_relation(evidence_set, relations.Contains(), evidence_file)
                self.single_mappings = {
                    ('DATABASE_VAULT', 'DVSYS_SCHEMA'): (
                        oracle_db.DbaUsers,
                        {
                            'COL010': 'username',
                        },
                    ),
                }
                multiple_mappings = {}
                related_mappings = {}
                sub_mappings = {}
                feature_usage_statistics_mappings = {
                    'model_class': oracle_db.DbaFeatureUsageStatistics,
                    'grouping_key': None,
                    'mappings': {},
                }

                processors.process_options(
                    csv_data,
                    evidence_file,
                    self.reference_key,
                    self.non_empty_columns,
                    self.common_mappings,
                    self.single_mappings,
                    multiple_mappings,
                    related_mappings,
                    sub_mappings,
                    feature_usage_statistics_mappings,
                )
                with self.assertRaises(ObjectDoesNotExist):
                    self.db.get(
                        oracle_db.DbaUsers,
                        username=None,
                        **{self.path_to_evidence_file: evidence_file._id},
                    )
