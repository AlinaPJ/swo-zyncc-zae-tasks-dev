# %%
from pathlib import Path
from textwrap import dedent
from unittest import mock

from yaml import safe_dump
from zae_data_models import files

from taskrunner.consts import settings
from taskrunner.task_utils.impacts import Impact
from taskrunner.test.utils import ArangoZaeTestCase

from discovery import evidence_sets


class EvidenceSetsDatabaseTest(ArangoZaeTestCase):
    def setUp(self):
        super().setUp()
        (settings.input_path / 'child_of_input').mkdir()
        (settings.input_path / 'child_of_input/metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: bashir
                    name: jules
                    version: 12.3.1
                data_handler: miles <myself@i.com>
                business_unit: abc
            """),
        )

    def test_group_evidence_files_into_evidence_sets(self):
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'child_of_input/file_parent/bashir_summary.csv'),
                identified_evidence_set_type='review_lite',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'child_of_input/file_parent/bashir_options.csv'),
                identified_evidence_set_type='review_lite',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'child_of_input/file_parent/bashir-cpuq.txt'),
                identified_evidence_set_type='cpu_queries',
            ),
        ]
        sets = evidence_sets.group_evidence_files_into_evidence_sets(evidence_files, self.db)
        self.assertEqual(2, len(sets))

    def test_run_errors_when_microsoft_data_has_no_assessments_directory(self):
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'child_of_input/file_parent/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            evidence_sets.run(evidence_files)

        self.assertEqual(Impact.ERROR, mock_report_result.call_args.kwargs['status'])

    def test_run_errors_when_microsoft_file_sits_outside_assessments(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'stray/legacy_delivery/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            evidence_sets.run(evidence_files)

        self.assertEqual(Impact.ERROR, mock_report_result.call_args.kwargs['status'])

    def test_run_does_not_warn_when_project_files_has_a_single_tenant(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'project_files/mailboxes.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            sets = evidence_sets.run(evidence_files)['evidence_sets']

        self.assertEqual(1, len(sets))
        self.assertNotIn('status', mock_report_result.call_args.kwargs)

    def test_run_warns_when_project_files_has_multiple_tenants(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenantb/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'project_files/mailboxes.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            sets = evidence_sets.run(evidence_files)['evidence_sets']

        self.assertEqual(3, len(sets))
        self.assertEqual(Impact.WARNING, mock_report_result.call_args.kwargs['status'])

    def test_run_reports_unassigned_data_error_and_ambiguous_project_files(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)
        (settings.input_path / 'stray').mkdir()
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenantb/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'project_files/mailboxes.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'stray/legacy_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            sets = evidence_sets.run(evidence_files)['evidence_sets']

        self.assertEqual(4, len(sets))
        self.assertEqual(Impact.ERROR, mock_report_result.call_args.kwargs['status'])
        self.assertIn('Multiple tenants were identified', mock_report_result.call_args.kwargs['message'])
        self.assertIn('Some Microsoft data was not provided', mock_report_result.call_args.kwargs['message'])

    def test_run_warns_when_loose_assessments_file_has_multiple_tenants(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: data.zip
                    from: Julian Bashir <bashir9@defiant.com>
                    date: 2018-04-05
                    method: email
                collection:
                    method: m365
                data_handler: miles <myself@i.com>
            """),
        )
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/tenantb/user_export.csv'),
                identified_evidence_set_type='microsoft',
            ),
            files.EvidenceFile(
                path=str(settings.input_path / 'assessments/mailboxes.csv'),
                identified_evidence_set_type='microsoft',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            sets = evidence_sets.run(evidence_files)['evidence_sets']

        self.assertEqual(3, len(sets))
        self.assertEqual(Impact.WARNING, mock_report_result.call_args.kwargs['status'])

    def test_run_does_not_warn_for_non_microsoft_data(self):
        evidence_files = [
            files.EvidenceFile(
                path=str(settings.input_path / 'child_of_input/file_parent/bashir_summary.csv'),
                identified_evidence_set_type='review_lite',
            ),
        ]

        with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
            evidence_sets.run(evidence_files)

        self.assertNotIn('status', mock_report_result.call_args.kwargs)

    def test_evidence_set_group_key(self):
        with self.subTest('EvidenceFile is EvidenceSet'):
            evidence_file = files.EvidenceFile(
                identified_evidence_set_type='cpu_queries',
                path=str(settings.input_path / 'child_of_input/file_parent/bashir-cpuq.txt'),
                prefix='bashir',
            )
            self.assertEqual(
                (
                    Path(evidence_file.path),
                    evidence_file.identified_evidence_set_type,
                    evidence_file.prefix,
                ),
                evidence_sets.evidence_set_group_key(evidence_file),
            )

        with self.subTest('Parent directory is EvidenceSet'):
            evidence_file = files.EvidenceFile(
                identified_evidence_set_type='review_lite',
                path=str(settings.input_path / 'child_of_input/file_parent/bashir_summary.csv'),
                prefix='bashir',
            )
            self.assertEqual(
                (
                    Path(evidence_file.path).parent,
                    evidence_file.identified_evidence_set_type,
                    evidence_file.prefix,
                ),
                evidence_sets.evidence_set_group_key(evidence_file),
            )

    def test_store_evidence_set(self):
        evidence_set_path = settings.input_path / 'child_of_input/bashir-lms_cpuq.txt'
        evidence_set_type = 'cpu_queries'
        prefix = ''

        evidence_set = evidence_sets.store_evidence_set(evidence_set_path, evidence_set_type, prefix)

        self.assertEqual('bashir-lms_cpuq.txt', evidence_set.name)
        self.assertEqual(str(evidence_set_path), evidence_set.path)
        self.assertEqual('cpu_queries', evidence_set.type)
        self.assertIsNotNone(evidence_set._id)

    def test_parse_metadata_file(self):
        with self.subTest('Parse valid metadata file'):
            metadata = evidence_sets.parse_metadata_file(settings.input_path / 'child_of_input/metadata.yml')
            self.assertEqual(
                {
                    'business_unit': 'abc',
                    'collection_method': 'bashir',
                    'collection_name': 'jules',
                    'collection_version': '12.3.1',
                    'data_handler': 'miles <myself@i.com>',
                    'received_date': '2018-04-05',
                    'received_filename': 'data.zip',
                    'received_from': 'Julian Bashir <bashir9@defiant.com>',
                    'received_method': 'email',
                },
                metadata,
            )

        with self.subTest('Cant parse bad metadata file'):
            (settings.input_path / 'metadata.yml').write_text('not yaml')
            with self.assertRaisesRegex(Exception, 'could not be parsed'):
                evidence_sets.parse_metadata_file(settings.input_path / 'metadata.yml')

    def test_get_metadata(self):
        with self.subTest('Find metadata in given directory'):
            metadata = evidence_sets.get_metadata(settings.input_path / 'child_of_input')
            self.assertEqual(
                {
                    'business_unit': 'abc',
                    'collection_id': None,
                    'collection_method': 'bashir',
                    'collection_name': 'jules',
                    'collection_version': '12.3.1',
                    'data_handler': 'miles <myself@i.com>',
                    'received_date': '2018-04-05',
                    'received_filename': 'data.zip',
                    'received_from': 'Julian Bashir <bashir9@defiant.com>',
                    'received_method': 'email',
                },
                metadata,
            )
        with self.subTest('Use multiple metadata.yml files, prioritizing closest'):
            (settings.input_path / 'child_of_input/file_parent').mkdir()
            (settings.input_path / 'child_of_input/file_parent/metadata.yml').write_text(
                dedent("""
                received:
                    filename: data.rar
                    from: Beverly Crusher <bev@enterprise.com>
                collection:
                    id: senior staff
                    name: julian
                    version: 12.3.1
            """),
            )

            metadata = evidence_sets.get_metadata(settings.input_path / 'child_of_input/file_parent/data.csv')
            self.assertEqual(
                {
                    'business_unit': 'abc',
                    'collection_id': 'senior staff',
                    'collection_method': 'bashir',
                    'collection_name': 'julian',
                    'collection_version': '12.3.1',
                    'data_handler': 'miles <myself@i.com>',
                    'received_date': '2018-04-05',
                    'received_filename': 'data.rar',
                    'received_from': 'Beverly Crusher <bev@enterprise.com>',
                    'received_method': 'email',
                },
                metadata,
            )

    def test_get_metadata_prefers_deeper_metadata_for_synthetic_evidence_set(self):
        assessments_path = settings.input_path / 'assessments'
        tenant_a_path = assessments_path / 'tenant_a'
        tenant_b_path = assessments_path / 'tenant_b'
        tenant_a_path.mkdir(parents=True)
        tenant_b_path.mkdir()
        (settings.input_path / 'metadata.yml').write_text(
            dedent("""
                received:
                    filename: parent.zip
                    from: Parent
                    date: 2020-01-01
                    method: email
                collection:
                    id: parent-id
                    method: m365
                    name: Parent collection
                    version: 1
                data_handler: Parent handler
                business_unit: Parent unit
            """),
        )
        for tenant_path, business_unit, received_date in (
            (tenant_a_path, 'Tenant A unit', '2025-01-01'),
            (tenant_b_path, 'Tenant B unit', '2025-02-01'),
        ):
            (tenant_path / 'metadata.yml').write_text(
                dedent(f"""
                    received:
                        date: {received_date}
                    business_unit: {business_unit}
                """),
            )

        source_files = [
            files.EvidenceFile(path=str(tenant_b_path / 'export.csv')),
            files.EvidenceFile(path=str(tenant_a_path / 'export.csv')),
        ]
        metadata = evidence_sets.get_metadata(assessments_path / 'shared_tenant', source_files)

        self.assertEqual('Tenant A unit', metadata['business_unit'])
        self.assertEqual('2025-01-01', metadata['received_date'])
        self.assertEqual('parent-id', metadata['collection_id'])
        self.assertEqual('parent.zip', metadata['received_filename'])
        self.assertEqual('Parent handler', metadata['data_handler'])

    def test_get_metadata_raises_when_no_metadata_file_exists(self):
        with self.assertRaisesRegex(Exception, 'Could not find a metadata file'):
            evidence_sets.get_metadata(settings.input_path)

    def test_run_warns_when_zyncc_metadata_has_no_received_details_per_file(self):
        received = {'filename': 'data.zip', 'from': 'Julian Bashir', 'date': '2018-04-05', 'method': 'email'}
        cases = {
            'stale': ('file_name,file_path\ndata.csv,data.csv\n', received),
            'current': ('file_name,file_path\ndata.csv,data.csv\n', {**received, 'files': [{'file_name': 'data.csv'}]}),
            'header_only': ('file_name,file_path\n', received),
        }
        results = {}
        for name, (csv_text, received_data) in cases.items():
            directory = settings.input_path / name
            directory.mkdir()
            (directory / 'zyncc_metadata.csv').write_text(csv_text)
            (directory / 'metadata.yml').write_text(
                safe_dump({'received': received_data, 'collection': {'method': 'bashir'}, 'data_handler': 'miles'}),
            )
            evidence_file = files.EvidenceFile(
                path=str(directory / 'zyncc_metadata.csv'),
                identified_evidence_set_type='zyncc_workflow',
                identified_type='zyncc_metadata',
            )

            with mock.patch.object(evidence_sets, 'report_result') as mock_report_result:
                evidence_sets.run([evidence_file])
            results[name] = mock_report_result.call_args.kwargs

        with self.subTest('Metadata without received details per file is reported'):
            self.assertEqual(Impact.WARNING, results['stale']['status'])
            self.assertIn('1 zyncc_metadata.csv file(s)', results['stale']['message'])
            self.assertIn('(stale)', results['stale']['message'])
            self.assertIn('run prepare_runset again', results['stale']['message'])

        with self.subTest('Metadata with received details per file is not reported'):
            self.assertNotIn('status', results['current'])

        with self.subTest('A zyncc_metadata.csv without data rows is not reported'):
            self.assertNotIn('status', results['header_only'])
