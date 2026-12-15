# %%
import shutil
import tarfile
import tempfile
import zipfile

from email import encoders
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, sentinel

import rarfile
import yaml

from taskrunner.consts import settings
from taskrunner.test.utils import ZaeTestCase

from prepare_runset import data_extraction, received_data


class DataExtractionTest(ZaeTestCase):
    def test_get_relative_path(self):
        with self.subTest('Path in received path'):
            self.assertEqual(
                str(Path('bashir/crusher.xml')),
                data_extraction.get_relative_path(settings.received_path / Path('bashir/crusher.xml')),
            )

        with self.subTest('Path in input path'):
            self.assertEqual(
                str(Path('bashir/crusher.xml')),
                data_extraction.get_relative_path(settings.input_path / Path('bashir/crusher.xml')),
            )

        with self.subTest('Path in output path is not allowed'):
            with self.assertRaises(ValueError):
                data_extraction.get_relative_path(settings.output_path / Path('bashir/crusher.xml'))

        with self.subTest('Relative path is not allowed'):
            with self.assertRaises(ValueError):
                data_extraction.get_relative_path(Path('bashir/crusher.xml'))

    def test_metadata_template(self):
        expected_metadata = {
            'received': {
                'filename': sentinel.filename,
                'date': sentinel.date,
                'from': sentinel.client,
                'method': sentinel.method,
                'sources': sentinel.sources,
            },
            'collection': {
                'method': 'Unknown',
                'name': None,
                'version': None,
            },
        }
        metadata = data_extraction.metadata_template(
            sentinel.filename,
            sentinel.date,
            sentinel.client,
            sentinel.method,
            sentinel.sources,
        )
        self.assertEqual(expected_metadata['received'], metadata['received'])
        self.assertEqual(expected_metadata['collection'], metadata['collection'])

    def test_get_zyncc_csv_method(self):
        with self.subTest('Zyncc Workflow metadata file', file_name='zyncc_metadata.csv'):
            self.assertEqual('Zyncc Workflow', data_extraction.get_zyncc_csv_method('zyncc_metadata.csv'))

        with self.subTest('Zyncc Workflow metadata file', file_name='metadata.csv'):
            self.assertEqual('Zyncc Workflow', data_extraction.get_zyncc_csv_method('metadata.csv'))

        with self.subTest('Zyncc Workflow metadata file', file_name='answer_files.csv'):
            self.assertEqual('Zyncc Workflow', data_extraction.get_zyncc_csv_method('answer_files.csv'))

        with self.subTest('Zyncc Upload metadata file', file_name='upload_files.csv'):
            self.assertEqual('Zyncc Upload', data_extraction.get_zyncc_csv_method('upload_files.csv'))

        for file_name in [None, 'bashir.csv', 'metadata.b4', 'download_upload_files.csv']:
            with self.subTest('Unsupported file_name', file_name=file_name):
                self.assertIsNone(data_extraction.get_zyncc_csv_method(file_name))

    def test_get_zyncc_csv_path(self):
        self.assertIsNone(data_extraction.get_zyncc_csv_path(settings.input_path))

        for metadata_file_name in ['upload_files.csv', 'answer_files.csv', 'metadata.csv', 'zyncc_metadata.csv']:
            (settings.input_path / metadata_file_name).touch()

        with self.subTest('Top-level metadata is ignored'):
            self.assertIsNone(data_extraction.get_zyncc_csv_path(settings.input_path))

        enterprise = settings.input_path / 'enterprise'
        medbay = enterprise / 'medbay'
        medbay.mkdir(parents=True)

        self.assertIsNone(data_extraction.get_zyncc_csv_path(medbay))

        for metadata_file_name in ['upload_files.csv', 'answer_files.csv', 'metadata.csv', 'zyncc_metadata.csv']:
            (enterprise / metadata_file_name).touch()
            with self.subTest('Expect this file to get priority', file_name=metadata_file_name):
                self.assertEqual(enterprise / metadata_file_name, data_extraction.get_zyncc_csv_path(enterprise))
                with self.subTest('Find metadata in parent directories'):
                    self.assertEqual(enterprise / metadata_file_name, data_extraction.get_zyncc_csv_path(medbay))

        for metadata_file_name in ['upload_files.csv', 'answer_files.csv', 'metadata.csv', 'zyncc_metadata.csv']:
            (medbay / metadata_file_name).touch()
            with self.subTest('Expect this file to get priority', file_name=metadata_file_name):
                self.assertEqual(medbay / metadata_file_name, data_extraction.get_zyncc_csv_path(medbay))

    def test_generate_zyncc_metadata(self):
        sources = ['test_source']
        target_directory = settings.input_path / 'enterprise'
        target_directory.mkdir()
        shutil.copytree(Path(__file__).parent / 'testdata/metadata/defiant', target_directory, dirs_exist_ok=True)

        data_extraction.generate_zyncc_metadata(target_directory, sources)

        expected_metadata_path = target_directory / 'metadata.yml'
        self.assertTrue(expected_metadata_path.is_file())

        with expected_metadata_path.open() as metadata_file:
            metadata = yaml.safe_load(metadata_file)
            self.assertEqual('Test Assessment', metadata['assessment_name'])
            self.assertEqual('abc', metadata['business_unit'])
            self.assertEqual(sources, metadata['received']['sources'])
            self.assertEqual('Workflow', metadata['received']['method'])
            self.assertEqual('assessment_answer_files/defiant.zip', metadata['received']['files'][0]['file_path'])

    def test_generate_zyncc_metadata_missing_bu(self):
        sources = ['test_source']
        target_directory = settings.input_path / 'enterprise'
        target_directory.mkdir()
        shutil.copytree(Path(__file__).parent / 'testdata/metadata/missing_bu', target_directory, dirs_exist_ok=True)

        data_extraction.generate_zyncc_metadata(target_directory, sources)

        expected_metadata_path = target_directory / 'metadata.yml'
        self.assertTrue(expected_metadata_path.is_file())
        with expected_metadata_path.open() as metadata_file:
            metadata = yaml.safe_load(metadata_file)
            self.assertEqual('Test Assessment', metadata['assessment_name'])
            self.assertEqual(sources, metadata['received']['sources'])
            self.assertNotIn('business_unit', metadata)

    def test_generate_zyncc_metadata_multiple_assessment_or_bu(self):
        sources = ['test_source']
        target_directory = settings.input_path / 'enterprise'
        target_directory.mkdir()
        shutil.copytree(
            Path(__file__).parent / 'testdata/metadata/multiple_assessment_or_bu',
            target_directory,
            dirs_exist_ok=True,
        )

        data_extraction.generate_zyncc_metadata(target_directory, sources)

        expected_metadata_path = target_directory / 'metadata.yml'
        metadata = yaml.safe_load(expected_metadata_path.read_text())
        self.assertNotIn('assessment_name', metadata)
        self.assertNotIn('business_unit', metadata)
        self.assertEqual(2, len(metadata['received']['files']))

    def test_generate_zyncc_metadata_existing_metadata(self):
        sources = ['test_source']
        target_directory = settings.input_path / 'enterprise'
        target_directory.mkdir()
        shutil.copytree(Path(__file__).parent / 'testdata/metadata/defiant', target_directory, dirs_exist_ok=True)

        # Create existing dummy metadata file to test that it is not overwritten
        existing_metadata_path = target_directory / 'metadata.yml'
        existing_metadata_path.write_text('existing: metadata')

        data_extraction.generate_zyncc_metadata(target_directory, sources)

        # Existing metadata should not be overwritten
        self.assertEqual('existing: metadata', existing_metadata_path.read_text())

    def test_get_zyncc_csv_data(self):
        shutil.copytree(Path(__file__).parent / 'testdata/metadata', settings.input_path, dirs_exist_ok=True)
        expected = [
            {
                'file_name': 'defiant.zip',
                'answer_date': '2022-02-22 11:11:11.121314+00:00',
                'answered_by': 'Bashir',
            },
        ]

        for metadata_file_name in ['answer_files.csv', 'metadata.csv', 'zyncc_metadata.csv']:
            with self.subTest('Expected data is extracted', file_name=metadata_file_name):
                self.assertEqual(
                    expected,
                    data_extraction.get_zyncc_csv_data(settings.input_path / 'defiant' / metadata_file_name),
                )

    def test_nested_archive_receipt_uses_file_path_and_upload_fields(self):
        project = settings.input_path / 'enterprise'
        (project / 'one').mkdir(parents=True)
        (project / 'two' / 'archive').mkdir(parents=True)
        (project / 'zyncc_metadata.csv').write_text(
            'file_name,file_path,received_date,received_from_name,uploaded_by,uploaded_date,transfer_method\n'
            'archive.zip,one/archive.zip,2020-01-01,Crusher,Bashir,2025-01-01,Upload\n'
            'archive.zip,two/archive.zip,2020-02-01,Bashir,Crusher,2025-02-01,Email\n',
        )

        metadata = data_extraction.get_metadata(
            project / 'two' / 'archive',
            project / 'two' / 'archive.zip',
            ['outer.zip', 'inner.zip', 'archive.zip'],
        )

        self.assertEqual('2025-02-01', metadata['received']['date'])
        self.assertEqual('Crusher', metadata['received']['from'])
        self.assertEqual('Email', metadata['received']['method'])

    def test_nested_archive_receipt_falls_back_to_receipt_columns(self):
        project = settings.input_path / 'enterprise'
        (project / 'archive').mkdir(parents=True)
        (project / 'zyncc_metadata.csv').write_text(
            'file_name,file_path,received_date,received_from_name,uploaded_by,uploaded_date,transfer_method\n'
            'archive.zip,archive.zip,2020-02-01 10:00:00,Crusher,,,\n',
        )

        metadata = data_extraction.get_metadata(
            project / 'archive',
            project / 'archive.zip',
            ['outer.zip', 'archive.zip'],
        )

        self.assertEqual('2020-02-01', metadata['received']['date'])
        self.assertEqual('Crusher', metadata['received']['from'])
        self.assertEqual('Zyncc Workflow', metadata['received']['method'])

    def test_zyncc_csv_without_all_receipt_columns(self):
        directory = settings.input_path / 'enterprise'
        directory.mkdir()
        csv_path = directory / 'zyncc_metadata.csv'

        with self.subTest('Only upload columns'):
            csv_path.write_text(
                'file_name,file_path,assessment,BU,uploaded_by,uploaded_date,transfer_method\n'
                'defiant.zip,files/defiant.zip,Test Assessment,abc,Bashir,2025-01-02,Upload\n',
            )

            data = data_extraction.get_zyncc_csv_data(csv_path, detailed=True)

            self.assertEqual(
                [
                    {
                        'file_name': 'defiant.zip',
                        'answer_date': '2025-01-02',
                        'answered_by': 'Bashir',
                        'file_path': 'files/defiant.zip',
                        'method': 'Upload',
                    },
                ],
                data,
            )

            data_extraction.generate_zyncc_metadata(directory, ['outer.zip'])

            metadata = yaml.safe_load((directory / 'metadata.yml').read_text())
            self.assertEqual('Bashir', metadata['received']['files'][0]['answered_by'])
            (directory / 'metadata.yml').unlink()

        with self.subTest('Upload details win over the details of receipt'):
            csv_path.write_text(
                'file_name,received_date,received_from_name,uploaded_date,uploaded_by\n'
                'defiant.zip,2022-02-22,Crusher,2025-01-02,Bashir\n'
                'enterprise.zip,2022-02-23,Crusher,,\n',
            )

            data = data_extraction.get_zyncc_csv_data(csv_path)

            self.assertEqual(['2025-01-02', '2022-02-23'], [file['answer_date'] for file in data])
            self.assertEqual(['Bashir', 'Crusher'], [file['answered_by'] for file in data])

        with self.subTest('Only a received date'):
            csv_path.write_text('file_name,received_date\ndefiant.zip,2022-02-22\n')

            self.assertEqual(
                [{'file_name': 'defiant.zip', 'answer_date': '2022-02-22', 'answered_by': None}],
                data_extraction.get_zyncc_csv_data(csv_path),
            )

    def test_generate_zyncc_metadata_stores_directory_details_only_when_all_files_agree(self):
        header = 'file_name,file_path,uploaded_by,uploaded_date,transfer_method\n'
        cases = {
            'agree': 'one.csv,one.csv,Bashir,2025-01-02 10:00:00,Upload\ntwo.csv,two.csv,Bashir,2025-01-02 15:30:00,Upload\n',
            'differ': 'one.csv,one.csv,Bashir,2025-01-02,Upload\ntwo.csv,two.csv,Crusher,2025-02-02,Email\n',
        }
        received = {}
        for name, rows in cases.items():
            directory = settings.input_path / name
            directory.mkdir()
            (directory / 'zyncc_metadata.csv').write_text(header + rows)

            data_extraction.generate_zyncc_metadata(directory, ['outer.zip'])

            received[name] = yaml.safe_load((directory / 'metadata.yml').read_text())['received']

        with self.subTest('Uniform details are stored for the directory'):
            self.assertEqual('2025-01-02', received['agree']['date'])
            self.assertEqual('Bashir', received['agree']['from'])
            self.assertEqual('Upload', received['agree']['method'])

        with self.subTest('Differing details are only stored per file'):
            self.assertNotIn('date', received['differ'])
            self.assertNotIn('from', received['differ'])
            self.assertEqual('Zyncc Workflow', received['differ']['method'])
            self.assertEqual(['Bashir', 'Crusher'], [file['answered_by'] for file in received['differ']['files']])

    def test_failed_metadata_generation_cleans_up_so_extraction_can_be_retried(self):
        settings.received_path.mkdir(parents=True, exist_ok=True)
        archive_path = settings.received_path / 'enterprise.zip'
        with zipfile.ZipFile(archive_path, 'w') as archive:
            archive.writestr('test_file.txt', 'Lorem ipsum')
        sources = [data_extraction.get_relative_path(archive_path)]
        failed_archives = []

        with patch.object(data_extraction, 'generate_zyncc_metadata', side_effect=RuntimeError('Bad metadata')):
            data_extraction.extract_data(archive_path, settings.input_path, sources, [], [], failed_archives)

        with self.subTest('The failure is reported and nothing is left behind'):
            self.assertEqual(['Bad metadata'], [failed['error'] for failed in failed_archives])
            self.assertFalse((settings.input_path / 'enterprise').exists())
            self.assertTrue(archive_path.is_file())

        with self.subTest('A retry is not skipped as already extracted'):
            skipped_archives = []

            data_extraction.extract_data(archive_path, settings.input_path, sources, skipped_archives, [], [])

            self.assertEqual([], skipped_archives)
            self.assertTrue((settings.input_path / 'enterprise' / 'test_file.txt').is_file())
            self.assertTrue((settings.input_path / 'enterprise' / 'metadata.yml').is_file())

    def test_filter_name(self):
        for name in ['bashir', 'crusher/beverly', 'enterprise/natasha.tar']:
            with self.subTest('Files to allow', name=name):
                self.assertTrue(data_extraction.filter_name(name))

        for name in [
            '.DS_Store',
            '__MACOSX',
            'enterprise/.q',
            'avenger\\.black',
            'nul/bashir.txt',
            'con',
            'CON',
            'CON.txt',
        ]:
            with self.subTest('Files to exclude', name=name):
                self.assertFalse(data_extraction.filter_name(name))

    def test_get_target_directory_name(self):
        target_path = settings.received_path

        with self.subTest('Simple zip into same directory'):
            target = data_extraction.get_target_directory_name(target_path / 'bashir.zip', target_path)
            self.assertEqual(target_path / 'bashir', target)

        with self.subTest('Different parent'):
            target = data_extraction.get_target_directory_name(target_path / 'bashir.zip', target_path / 'julian')
            self.assertEqual(target_path / 'julian/bashir', target)

        with self.subTest('Multiple file extensions'):
            target = data_extraction.get_target_directory_name(target_path / 'bashir.tar.lzma', target_path)
            self.assertEqual(target_path / 'bashir', target)

        with self.subTest('Perform only single pass of suffix removal'):
            target = data_extraction.get_target_directory_name(target_path / 'bashir.tar.zip', target_path)
            self.assertEqual(target_path / 'bashir.tar', target)

        with self.subTest('Unsupported suffix is not removed'):
            target = data_extraction.get_target_directory_name(target_path / 'bashir.bin', target_path)
            self.assertEqual(target_path / 'bashir.bin', target)

    def test_data_extraction_mechanism(self):
        shutil.copytree(Path(__file__).parent / 'testdata/received', settings.received_path, dirs_exist_ok=True)

        archives = [settings.received_path / file for file in settings.received_path.iterdir()]
        (settings.input_path / 'test_folder_exists').mkdir(exist_ok=True)

        with self.subTest('Correct extractor returned'):
            self.assertEqual(
                data_extraction.extract_tar,
                data_extraction.get_archive_extractor(settings.received_path / 'test_disguised_tar_file.zip'),
            )

        skipped_archives = []
        empty_archives = []

        for archive_path in archives:
            data_extraction.extract_data(
                received_data=archive_path,
                parent=settings.input_path,
                sources=[data_extraction.get_relative_path(settings.received_path)],
                skipped_archives=skipped_archives,
                empty_archives=empty_archives,
                failed_archives=[],
            )

        with self.subTest('One directory in `input` per supported archive in `received`'):
            expected_directories = {
                archive.name.removesuffix(suffix)
                for suffix in data_extraction.SUPPORTED_FORMATS
                for archive in archives
                if archive.name.endswith(suffix) and archive.stat().st_size
            }
            self.assertLessEqual(expected_directories, {file.name for file in settings.input_path.iterdir()})

        with self.subTest('Correct list of skipped archives'):
            self.assertEqual(
                [
                    settings.received_path / 'test_folder_exists.zip',
                ],
                skipped_archives,
            )

        with self.subTest('Correct list of empty archives'):
            self.assertEqual(
                [
                    settings.received_path / 'test_empty_archive.tar',
                ],
                empty_archives,
            )

    def make_files_to_copy(self):
        """Make files to test copy mechanism."""
        top_level_file = settings.received_path / 'test_file.txt'
        file_in_sub_dir = settings.received_path / 'test_copy_dir/test_file_in_sub_dir.txt'
        files_to_copy = [top_level_file, file_in_sub_dir]

        file_in_sub_dir.parent.mkdir(parents=True, exist_ok=True)
        for file in files_to_copy:
            file.write_text('Lorem ipsum')

        return files_to_copy

    def test_copy_file(self):
        shutil.copytree(Path(__file__).parent / 'testdata/received', settings.received_path, dirs_exist_ok=True)
        files_to_copy = self.make_files_to_copy()

        target_dir_for_files = settings.input_path / 'received'

        for file in files_to_copy:
            data_extraction.copy_file(file, target_dir_for_files)

        self.assertEqual(
            {'test_file_in_sub_dir.txt', 'test_file.txt'},
            {path.name for path in target_dir_for_files.rglob('*') if path.is_file()},
        )

    def test_handling_files_and_archives(self):
        shutil.copytree(Path(__file__).parent / 'testdata/received', settings.received_path, dirs_exist_ok=True)
        files_to_copy = self.make_files_to_copy()

        received_files = received_data.find_received_data()
        data_extraction.run(received_files)

        expected_items_in_input = {
            'test_7zip_archive',
            'test_con',
            'test_disguised_tar_file',
            'test_eml_archive',
            'test_eml_nested',
            'test_rar_file',
            'test_tar_archive',
            'test_zip_archive',
            'test_outlook_archive',
            'test_windows_path',
            *[item.name for item in files_to_copy],
        }
        items_in_input = {path.name for path in settings.input_path.rglob('*')}

        self.assertLessEqual(expected_items_in_input, items_in_input)
        self.assertTrue((settings.input_path / 'received/metadata.yml').exists())

        with self.subTest('Check if the copied files from files_to_copy exist'):
            self.assertTrue((settings.received_path / 'test_file.txt').exists())
            self.assertTrue((settings.received_path / 'test_copy_dir/test_file_in_sub_dir.txt').exists())

        with self.subTest('Check for outlook archive'):
            self.assertTrue((settings.input_path / 'test_outlook_archive/test_file.txt').exists())
            self.assertTrue((settings.input_path / 'test_outlook_archive/test_outlook_embedded.msg').exists())
            self.assertTrue(
                (settings.input_path / 'test_outlook_archive/test_outlook_embedded/test/test/test_file.txt').exists(),
            )

        with self.subTest('Check for 7zip archive'):
            self.assertTrue((settings.input_path / 'test_7zip_archive/test_file.txt').exists())

        with self.subTest('Check for tar disguised as zip'):
            self.assertTrue((settings.input_path / 'test_disguised_tar_file/test_file.txt').exists())

        with self.subTest('Check for empty tar archive'):
            self.assertFalse((settings.input_path / 'test_empty_tar').exists())

        with self.subTest('Check for test folder exists zip'):
            self.assertTrue((settings.input_path / 'test_folder_exists/test_file.txt').exists())

        with self.subTest('Check for rar file'):
            self.assertTrue((settings.input_path / 'test_rar_file/test_file.txt').exists())

        with self.subTest('Check for tar archive'):
            self.assertTrue((settings.input_path / 'test_tar_archive/test_file.txt').exists())

        with self.subTest('Check for zip archive'):
            self.assertTrue((settings.input_path / 'test_zip_archive/test_file.txt').exists())

        with self.subTest('Check for con archive'):
            self.assertFalse((settings.input_path / 'test_con/con/clock$.txt').exists())

        with self.subTest('Check for unsupported archive'):
            self.assertFalse((settings.input_path / 'text_unsupported_archive/text_unsupported_archive').exists())
            self.assertFalse((settings.input_path / 'text_unsupported_archive').exists())

        with self.subTest('Test unarchiving of zipfile containing windows paths'):
            self.assertTrue((settings.input_path / 'test_windows_path/C/').exists())
            self.assertTrue((settings.input_path / 'test_windows_path/C/windows_folder_inner/').exists())
            self.assertTrue(
                (settings.input_path / 'test_windows_path/C/windows_folder_inner/test_windows_file.txt').exists(),
            )

    def test_check_unarchived_files(self):
        test_data_directory = Path(__file__).parent / 'testdata/data_unarchiving_check'
        context_manager_path_list = [
            (zipfile.ZipFile, test_data_directory / 'test_unarchiving.zip'),
            (tarfile.open, test_data_directory / 'test_unarchiving.tar'),
            (tarfile.open, test_data_directory / 'test_unarchiving.tar.gz'),
            (rarfile.RarFile, test_data_directory / 'test_unarchiving.rar'),
        ]
        expected_files = ['test_file_1.txt', 'test_file_2.txt', 'test_file_3.txt']

        for context_manager, path in context_manager_path_list:
            filename = path.name
            if context_manager is tarfile.open:
                kwargs = {'filter': 'data'}
            else:
                kwargs = {}

            with (
                self.subTest(test_case=filename),
                context_manager(path) as archive,
                tempfile.TemporaryDirectory() as target_directory,
            ):
                archive.extractall(target_directory, **kwargs)

                # Each archive contains only test_file_1 and test_file_2.
                # Expected_files pretends that three files are to be expected.
                with self.assertRaisesRegex(
                    RuntimeError,
                    f'An error occurred during unarchiving of {target_directory}/{expected_files[2]}',
                ):
                    data_extraction.check_unarchived_files(expected_files, Path(target_directory))

    def test_get_archive_extractor(self):
        test_data_directory = Path(__file__).parent / 'testdata/data_unarchiving_check'
        combinations = (
            (data_extraction.extract_zip, test_data_directory / 'test_unarchiving.zip'),
            (data_extraction.extract_tar, test_data_directory / 'test_unarchiving.tar'),
            (data_extraction.extract_tar, test_data_directory / 'test_unarchiving.tar.gz'),
            (data_extraction.extract_rar, test_data_directory / 'test_unarchiving.rar'),
        )

        for extractor, path in combinations:
            with self.subTest(path=path):
                self.assertEqual(extractor, data_extraction.get_archive_extractor(path))

        with (
            self.subTest('Multiple extractors match raises exception'),
            patch('prepare_runset.data_extraction.tarfile.is_tarfile', return_value=True),
            self.assertRaises(ValueError),
        ):
            data_extraction.get_archive_extractor(test_data_directory / 'test_unarchiving.zip')

    def _make_eml_with_inline_and_attachment(self):
        """Create an EML file with an inline image and a real attachment."""
        msg = MIMEMultipart('mixed')
        msg['Subject'] = 'Test Email'
        msg['From'] = 'sender@test.com'
        msg['To'] = 'recipient@test.com'

        # HTML body with inline image reference
        related = MIMEMultipart('related')
        alt = MIMEMultipart('alternative')
        alt.attach(MIMEText('Plain text body', 'plain'))
        alt.attach(MIMEText('<html><body><img src="cid:img1"></body></html>', 'html'))
        related.attach(alt)

        # Inline image (should be filtered out)
        inline_img = MIMEImage(b'\x89PNG\r\n\x1a\n' + b'\x00' * 50, 'png')
        inline_img.add_header('Content-ID', '<img1>')
        inline_img.add_header('Content-Disposition', 'inline', filename='inline_image.png')
        related.attach(inline_img)
        msg.attach(related)

        # Real attachment (should be extracted)
        attachment = MIMEBase('application', 'octet-stream')
        attachment.set_payload(b'Real attachment content')
        encoders.encode_base64(attachment)
        attachment.add_header('Content-Disposition', 'attachment', filename='real_attachment.txt')
        msg.attach(attachment)

        return msg

    def _make_eml_with_nested_eml(self):
        """Create an EML file containing a nested .eml attachment."""
        inner_msg = MIMEMultipart('mixed')
        inner_msg['Subject'] = 'Inner Email'
        inner_msg['From'] = 'inner@test.com'
        inner_msg['To'] = 'recipient@test.com'
        inner_msg.attach(MIMEText('Inner email body', 'plain'))

        inner_attachment = MIMEBase('application', 'octet-stream')
        inner_attachment.set_payload(b'Inner file content')
        encoders.encode_base64(inner_attachment)
        inner_attachment.add_header('Content-Disposition', 'attachment', filename='inner_file.txt')
        inner_msg.attach(inner_attachment)

        outer_msg = MIMEMultipart('mixed')
        outer_msg['Subject'] = 'Outer Email'
        outer_msg['From'] = 'sender@test.com'
        outer_msg['To'] = 'recipient@test.com'
        outer_msg.attach(MIMEText('Outer email body', 'plain'))

        eml_part = MIMEBase('message', 'rfc822')
        eml_part.set_payload(inner_msg.as_string())
        eml_part.add_header('Content-Disposition', 'attachment', filename='nested.eml')
        outer_msg.attach(eml_part)

        return outer_msg

    def test_is_emlfile(self):
        eml_path = settings.received_path / 'test.eml'
        msg_path = settings.received_path / 'test.msg'
        txt_path = settings.received_path / 'test.txt'

        # Valid EML file
        eml_msg = self._make_eml_with_inline_and_attachment()
        eml_path.write_bytes(eml_msg.as_bytes())
        self.assertTrue(data_extraction.is_emlfile(eml_path))

        # Non-EML files
        txt_path.write_text('Not an email')
        self.assertFalse(data_extraction.is_emlfile(txt_path))

        # Wrong extension
        msg_path.write_bytes(eml_msg.as_bytes())
        self.assertFalse(data_extraction.is_emlfile(msg_path))

    def test_extract_eml_filters_inline_images(self):
        eml_msg = self._make_eml_with_inline_and_attachment()
        eml_path = settings.received_path / 'test_inline.eml'
        eml_path.write_bytes(eml_msg.as_bytes())

        target_directory = settings.input_path / 'test_inline'
        target_directory.mkdir(parents=True)
        data_extraction.extract_eml(eml_path, target_directory)

        extracted_files = {f.name for f in target_directory.rglob('*') if f.is_file()}
        self.assertIn('real_attachment.txt', extracted_files)
        self.assertNotIn('inline_image.png', extracted_files)

    def test_extract_eml_with_nested_eml(self):
        eml_msg = self._make_eml_with_nested_eml()
        eml_path = settings.received_path / 'outer.eml'
        eml_path.write_bytes(eml_msg.as_bytes())

        target_directory = settings.input_path / 'outer'
        target_directory.mkdir(parents=True)
        data_extraction.extract_eml(eml_path, target_directory)

        # Nested .eml should be saved as a file
        nested_eml = target_directory / 'nested.eml'
        self.assertTrue(nested_eml.exists())
        self.assertTrue(data_extraction.is_emlfile(nested_eml))

    def test_eml_full_extraction_flow(self):
        eml_msg = self._make_eml_with_nested_eml()
        eml_path = settings.received_path / 'test_eml_flow.eml'
        eml_path.write_bytes(eml_msg.as_bytes())

        skipped_archives = []
        empty_archives = []

        data_extraction.extract_data(
            received_data=eml_path,
            parent=settings.input_path,
            sources=[data_extraction.get_relative_path(eml_path)],
            skipped_archives=skipped_archives,
            empty_archives=empty_archives,
            failed_archives=[],
        )

        # The outer eml creates a folder named 'test_eml_flow'
        outer_dir = settings.input_path / 'test_eml_flow'
        self.assertTrue(outer_dir.is_dir())

        # The nested .eml should be extracted recursively into its own folder
        # The nested eml is extracted recursively, so it gets its own folder
        nested_dir = outer_dir / 'nested'
        self.assertTrue(nested_dir.is_dir())
        self.assertTrue((nested_dir / 'inner_file.txt').exists())

        # The original .eml is copied to input (same behavior as .msg)
        self.assertTrue((settings.input_path / 'test_eml_flow.eml').exists())

    def test_eml_in_handling_files_and_archives(self):
        shutil.copytree(Path(__file__).parent / 'testdata/received', settings.received_path, dirs_exist_ok=True)

        received_files = received_data.find_received_data()
        data_extraction.run(received_files)

        with self.subTest('Check for eml archive with inline filtering'):
            # Only real attachment should be extracted, not inline images
            self.assertTrue((settings.input_path / 'test_eml_archive/test_attachment.txt').exists())
            self.assertFalse((settings.input_path / 'test_eml_archive/embedded_image.png').exists())

        with self.subTest('Check for nested eml'):
            self.assertTrue((settings.input_path / 'test_eml_nested/test_file.txt').exists())
            self.assertTrue((settings.input_path / 'test_eml_nested/forwarded.eml').exists())
            # Nested eml is recursively extracted
            self.assertTrue((settings.input_path / 'test_eml_nested/forwarded/inner_file.txt').exists())

        with self.subTest('Check eml files are copied to input'):
            self.assertTrue((settings.input_path / 'test_eml_archive.eml').exists())
            self.assertTrue((settings.input_path / 'test_eml_nested.eml').exists())

    def test_get_archive_extractor_eml(self):
        eml_msg = self._make_eml_with_inline_and_attachment()
        eml_path = settings.received_path / 'test.eml'
        eml_path.write_bytes(eml_msg.as_bytes())

        self.assertEqual(data_extraction.extract_eml, data_extraction.get_archive_extractor(eml_path))

    def test_is_inline_eml_attachment(self):
        # Attachment with Content-ID and no explicit 'attachment' disposition -> inline
        inline_part = MIMEImage(b'\x89PNG\r\n\x1a\n', 'png')
        inline_part.add_header('Content-ID', '<img1>')
        inline_part.add_header('Content-Disposition', 'inline', filename='img.png')
        self.assertTrue(data_extraction.is_inline_eml_attachment(inline_part))

        # Attachment with Content-ID but explicit 'attachment' disposition -> not inline
        attached_with_cid = MIMEImage(b'\x89PNG\r\n\x1a\n', 'png')
        attached_with_cid.add_header('Content-ID', '<img2>')
        attached_with_cid.add_header('Content-Disposition', 'attachment', filename='img.png')
        self.assertFalse(data_extraction.is_inline_eml_attachment(attached_with_cid))

        # Regular attachment without Content-ID -> not inline
        regular = MIMEBase('application', 'octet-stream')
        regular.set_payload(b'content')
        regular.add_header('Content-Disposition', 'attachment', filename='file.txt')
        self.assertFalse(data_extraction.is_inline_eml_attachment(regular))

    def test_is_inline_msg_attachment_empty_content_id(self):
        with self.subTest('empty null content id is not inline'):
            attachment = SimpleNamespace(hidden=False, contentId='\x00')
            self.assertFalse(data_extraction.is_inline_msg_attachment(attachment))

        with self.subTest('hidden image with real content id is inline'):
            attachment = SimpleNamespace(hidden=True, contentId='46f102b4-d1fd-49d3-b43c-3596b97f19e3\x00')
            self.assertTrue(data_extraction.is_inline_msg_attachment(attachment))

        with self.subTest('no content id is not inline'):
            attachment = SimpleNamespace(hidden=False, contentId=None)
            self.assertFalse(data_extraction.is_inline_msg_attachment(attachment))

    def test_extract_msg_empty_content_id_attachments(self):
        shutil.copy(
            Path(__file__).parent / 'testdata/received/test_msg_empty_cid.msg',
            settings.received_path / 'test_msg_empty_cid.msg',
        )
        msg_path = settings.received_path / 'test_msg_empty_cid.msg'
        skipped_archives = []
        empty_archives = []
        data_extraction.extract_data(
            msg_path,
            settings.input_path,
            ['test_msg_empty_cid.msg'],
            skipped_archives,
            empty_archives,
            failed_archives=[],
        )

        base = settings.input_path / 'test_msg_empty_cid'
        self.assertTrue((base / 'HW_Measurement_AYCAL_A@B').is_dir())
        self.assertTrue((base / 'email_eml_1').is_dir())
        self.assertTrue((base / 'email_eml_1' / 'assessment_answers.docx').exists())
        self.assertTrue((base / 'mw_output').is_dir())
        self.assertFalse(any(base.glob('Outlook-*.png')))
