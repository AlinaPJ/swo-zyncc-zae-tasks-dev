# %%
from pathlib import Path

from taskrunner.consts import settings
from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ZaeTestCase

from discovery import grouper


class GrouperTestCase(ZaeTestCase):
    def setUp(self):
        super().setUp()
        self.evidence_file = files_factories.EvidenceFileFactory.build(
            path='/data/input/child_of_input/file_parent/evidence_file',
        )

    def test_file_is_evidence_set(self):
        self.assertEqual(
            Path(self.evidence_file.path),
            grouper.file_is_evidence_set(self.evidence_file),
        )

    def test_parent_directory(self):
        self.assertEqual(
            Path(self.evidence_file.path).parent,
            grouper.parent_directory(self.evidence_file),
        )

    def test_rvtools_grouper(self):
        with self.subTest('Parent directory for non-XLSX file'):
            self.assertEqual(
                Path(self.evidence_file.path).parent,
                grouper.rvtools_grouper(self.evidence_file),
            )

        with self.subTest('File for XLSX file'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path='/data/input/child_of_input/file_parent/evidence_file.xlsx',
            )

            self.assertEqual(
                Path(evidence_file.path),
                grouper.rvtools_grouper(evidence_file),
            )

    def test_mwcollection_grouper(self):
        with self.subTest('Not actually in a middleware directory'):
            with self.assertRaises(ValueError):
                grouper.mwcollection_grouper(self.evidence_file)

        with self.subTest('Parent directory with the correct prefix and suffix'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path=str(
                    settings.input_path / 'child_of_input/Collection-bashir_all/parent_directory/evidence_file.xml',
                ),
            )
            self.assertEqual(
                Path(evidence_file.path).parent.parent,
                grouper.mwcollection_grouper(evidence_file),
            )

        with self.subTest('Highest parent directory with the correct prefix and suffix'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path=str(
                    settings.input_path
                    / 'child_of_input/Collection-bashir_all/Collection-crusher_all/evidence_file.xml',
                ),
            )
            self.assertEqual(
                Path(evidence_file.path).parent.parent,
                grouper.mwcollection_grouper(evidence_file),
            )

    def test_microsoft_parent_directory_no_assessments(self):
        self.assertEqual(
            settings.input_path,
            grouper.microsoft_parent_directory(self.evidence_file),
        )

    def test_microsoft_parent_directory_groups_by_tenant(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)

        with self.subTest('File directly under assessments/<tenant>'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path=str(settings.input_path / 'assessments/tenanta/user_export.csv'),
            )
            self.assertEqual(
                settings.input_path / 'assessments/tenanta',
                grouper.microsoft_parent_directory(evidence_file),
            )

        with self.subTest('File nested deeper under the tenant directory groups the same'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path=str(settings.input_path / 'assessments/tenanta/answers_files/user_export.csv'),
            )
            self.assertEqual(
                settings.input_path / 'assessments/tenanta',
                grouper.microsoft_parent_directory(evidence_file),
            )

        with self.subTest('Different tenants group separately'):
            evidence_file = files_factories.EvidenceFileFactory.build(
                path=str(settings.input_path / 'assessments/tenantb/user_export.csv'),
            )
            self.assertEqual(
                settings.input_path / 'assessments/tenantb',
                grouper.microsoft_parent_directory(evidence_file),
            )

    def test_microsoft_parent_directory_case_insensitive(self):
        (settings.input_path / 'Assessments/tenanta').mkdir(parents=True)
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'Assessments/tenanta/user_export.csv'),
        )
        self.assertEqual(
            settings.input_path / 'Assessments/tenanta',
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_stray_file_falls_back_to_input_path(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'stray').mkdir()
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'stray/user_export.csv'),
        )
        self.assertEqual(
            settings.input_path,
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_loose_file_in_assessments_single_tenant(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'assessments/user_export.csv'),
        )
        self.assertEqual(
            settings.input_path / 'assessments/tenanta',
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_loose_file_in_assessments_multiple_tenants(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'assessments/user_export.csv'),
        )
        self.assertEqual(
            settings.input_path / 'assessments/project_files',
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_keeps_similar_assessments_separate(self):
        assessments_directory = settings.input_path / 'assessments'
        (assessments_directory / 'bashir-microsoft-finance').mkdir(parents=True)
        (assessments_directory / 'bashir-microsoft-operations').mkdir()

        evidence_file_one = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'bashir-microsoft-finance/user_export.csv'),
        )
        evidence_file_two = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'bashir-microsoft-operations/user_export.csv'),
        )

        self.assertEqual(
            assessments_directory / 'bashir-microsoft-finance',
            grouper.microsoft_parent_directory(evidence_file_one),
        )
        self.assertEqual(
            assessments_directory / 'bashir-microsoft-operations',
            grouper.microsoft_parent_directory(evidence_file_two),
        )

    def test_extract_tenant_name_ignores_marker_substrings(self):
        assessments_directory = settings.input_path / 'assessments'
        (assessments_directory / 'goodpeople-microsoft-lhc').mkdir(parents=True)
        (assessments_directory / 'goodproducts-microsoft-lhc').mkdir()

        goodpeople_file = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'goodpeople-microsoft-lhc/user_export.csv'),
        )
        goodproducts_file = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'goodproducts-microsoft-lhc/user_export.csv'),
        )

        self.assertEqual(
            assessments_directory / 'goodpeople-microsoft-lhc',
            grouper.microsoft_parent_directory(goodpeople_file),
        )
        self.assertEqual(
            assessments_directory / 'goodproducts-microsoft-lhc',
            grouper.microsoft_parent_directory(goodproducts_file),
        )

    def test_microsoft_parent_directory_preserves_assessment_names_without_tenant_prefixes(self):
        assessments_directory = settings.input_path / 'assessments'
        (assessments_directory / 'm365-license-health-check').mkdir(parents=True)
        (assessments_directory / 'odp-data-export').mkdir()

        evidence_file_one = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'm365-license-health-check/user_export.csv'),
        )
        evidence_file_two = files_factories.EvidenceFileFactory.build(
            path=str(assessments_directory / 'odp-data-export/user_export.csv'),
        )

        self.assertEqual(
            assessments_directory / 'm365-license-health-check',
            grouper.microsoft_parent_directory(evidence_file_one),
        )
        self.assertEqual(
            assessments_directory / 'odp-data-export',
            grouper.microsoft_parent_directory(evidence_file_two),
        )

    def test_microsoft_parent_directory_project_files_single_tenant(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'project_files/some_file.csv'),
        )
        self.assertEqual(
            settings.input_path / 'assessments/tenanta',
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_project_files_multiple_tenants(self):
        (settings.input_path / 'assessments/tenanta').mkdir(parents=True)
        (settings.input_path / 'assessments/tenantb').mkdir(parents=True)
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'project_files/some_file.csv'),
        )
        self.assertEqual(
            settings.input_path / 'assessments/project_files',
            grouper.microsoft_parent_directory(evidence_file),
        )

    def test_microsoft_parent_directory_project_files_are_scoped_to_their_project(self):
        project_a_assessments = settings.input_path / 'project_a/assessments'
        (project_a_assessments / 'tenant-a-microsoft-assessment-one').mkdir(parents=True)
        (project_a_assessments / 'tenant-a-microsoft-assessment-two').mkdir()
        (settings.input_path / 'project_a/project_files').mkdir()

        project_b_assessments = settings.input_path / 'project_b/assessments'
        (project_b_assessments / 'tenant-b-microsoft-assessment').mkdir(parents=True)
        (settings.input_path / 'project_b/project_files').mkdir()

        project_a_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'project_a/project_files/some_file.csv'),
        )
        project_b_assessment_file = files_factories.EvidenceFileFactory.build(
            path=str(project_b_assessments / 'tenant-b-microsoft-assessment/user_export.csv'),
        )
        project_b_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'project_b/project_files/some_file.csv'),
        )

        self.assertEqual(
            project_a_assessments / 'project_files',
            grouper.microsoft_parent_directory(project_a_file),
        )
        self.assertEqual(
            project_b_assessments / 'tenant-b-microsoft-assessment',
            grouper.microsoft_parent_directory(project_b_assessment_file),
        )
        self.assertEqual(
            project_b_assessments / 'tenant-b-microsoft-assessment',
            grouper.microsoft_parent_directory(project_b_file),
        )

    def test_microsoft_parent_directory_project_files_ignores_non_assessment_folders(self):
        assessments_directory = settings.input_path / 'assessments'
        (assessments_directory / 'tenant-a-microsoft-assessment').mkdir(parents=True)
        (assessments_directory / 'ignored_files').mkdir()
        (settings.input_path / 'project_files').mkdir()
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'project_files/some_file.csv'),
        )

        self.assertEqual(
            assessments_directory / 'tenant-a-microsoft-assessment',
            grouper.microsoft_parent_directory(evidence_file),
        )
