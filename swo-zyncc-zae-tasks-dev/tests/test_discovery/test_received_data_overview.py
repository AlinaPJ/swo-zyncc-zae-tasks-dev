# %%
from pathlib import Path
from unittest import mock

from yaml import safe_dump

from taskrunner.consts import settings
from taskrunner.task_utils.reporting import ReportField
from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from discovery import catalog
from discovery.reports import received_data_overview

METADATA = """
business_unit: Bashir BU
assessment_name: Assessment 1
received:
  method: Upload
  sources: [archive.zip]
  files:
    - file_name: archive.zip
      answer_date: '2025-01-02'
      answered_by: Garak
    - file_name: mwCollection-machine1.tar.gz
      answer_date: '2025-01-03'
      answered_by: Dukat
"""


def get_values(line):
    return {field.header: field.value for field in line}


class ReceivedDataOverviewTest(ZaeTestCase):
    def test_column_type_mapping(self):
        self.assertCountEqual(
            catalog.EVIDENCE_SETS_CATALOG.keys(),
            received_data_overview.COLUMN_TYPE_MAPPING.keys(),
        )

    def test_strip_extension_mwcollection(self):
        for file_name, expected in [
            ('mwCollection-machine1.tar.lzma', 'mwCollection-machine1'),
            ('mwCollection-machine1.tar.gz', 'mwCollection-machine1'),
            ('mwCollection-machine1.tar.bz2', 'mwCollection-machine1'),
            ('mwCollection-machine1.zip', 'mwCollection-machine1'),
            ('mwCollection-machine1.tar', 'mwCollection-machine1'),
            ('mwCollection-machine1.txt', 'mwCollection-machine1.txt'),
        ]:
            with self.subTest(file_name):
                self.assertEqual(expected, received_data_overview.strip_extension_mwcollection(file_name))

    def test_group_by_archive(self):
        input_files = [
            ('archive.zip', 'inner1.csv'),
            ('archive.zip', 'inner2.csv'),
            ('archive.zip', 'nested.zip', 'deep.csv'),
            ('plain.csv',),
        ]

        self.assertEqual(
            {
                'archive.zip': {'inner1.csv': {}, 'inner2.csv': {}, 'nested.zip': {'deep.csv': {}}},
                'plain.csv': {},
            },
            received_data_overview.group_by_archive(input_files),
        )

    def test_zyncc_metadata_exists(self):
        directory = settings.input_path / 'upload'
        (directory / 'sub').mkdir(parents=True)
        file_path = directory / 'sub' / 'file.csv'

        with self.subTest('No metadata'):
            self.assertFalse(received_data_overview.zyncc_metadata_exists(file_path))

        for metadata_directory in (directory / 'sub', directory):
            for name in ('zyncc_metadata.csv', 'metadata.csv', 'answer_files.csv', 'upload_files.csv'):
                with self.subTest(directory=metadata_directory.name, name=name):
                    metadata_path = metadata_directory / name
                    metadata_path.touch()
                    self.assertTrue(received_data_overview.zyncc_metadata_exists(file_path))
                    metadata_path.unlink()

    def test_get_metadata(self):
        directory = settings.input_path / 'upload'
        directory.mkdir()
        file_path = directory / 'archive.zip'

        with self.subTest('Does not look outside the input directory'):
            self.assertEqual({}, received_data_overview.get_metadata(file_path))

        (directory / 'metadata.yml').write_text(METADATA)
        self.clear_caches()

        with self.subTest('Finds the metadata of a parent directory'):
            metadata = received_data_overview.get_metadata(directory / 'sub' / 'archive.zip')
            self.assertEqual('Bashir BU', metadata['business_unit'])

    def write_metadata(self, directory, data):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / 'metadata.yml').write_text(safe_dump(data))

    def get_received_values(self, path):
        return get_values(received_data_overview.get_file_lines(None, {str(path): {}}, '', {})[0])

    def test_get_file_lines_shows_how_listed_files_were_received_in_the_existing_columns(self):
        directory = settings.input_path / 'upload'
        self.write_metadata(
            directory,
            {
                'business_unit': 'Operations',
                'assessment_name': 'Test',
                'received': {
                    'method': 'Zyncc Workflow',
                    'files': [
                        {
                            'file_name': 'data.csv',
                            'file_path': 'files/data.csv',
                            'answer_date': '2025-01-02',
                            'answered_by': 'Bashir',
                            'method': 'Upload',
                        },
                        {
                            'file_name': 'other.csv',
                            'file_path': 'files/other.csv',
                            'answer_date': '2025-01-03',
                            'answered_by': 'Crusher',
                        },
                    ],
                },
            },
        )

        with self.subTest('The method of the file is the source'):
            values = self.get_received_values(directory / 'files' / 'data.csv')

            self.assertEqual('Upload', values['Source'])
            self.assertEqual('2025-01-02', values['Date Received'])
            self.assertEqual('Bashir', values['Received From'])
            self.assertEqual('Operations', values['OpCo/BU'])
            self.assertEqual('Test', values['Assessment Name'])

        with self.subTest('Without a method of its own the method of the directory is the source'):
            values = self.get_received_values(directory / 'files' / 'other.csv')

            self.assertEqual('Zyncc Workflow', values['Source'])
            self.assertEqual('Crusher', values['Received From'])

    def test_get_file_lines_distinguishes_files_with_the_same_name_by_path(self):
        directory = settings.input_path / 'upload'
        self.write_metadata(
            directory,
            {
                'received': {
                    'files': [
                        {'file_name': 'data.csv', 'file_path': 'one/data.csv', 'answered_by': 'Bashir'},
                        {'file_name': 'data.csv', 'file_path': 'two/data.csv', 'answered_by': 'Crusher'},
                    ],
                },
            },
        )

        self.assertEqual('Bashir', self.get_received_values(directory / 'one' / 'data.csv')['Received From'])
        self.assertEqual('Crusher', self.get_received_values(directory / 'two' / 'data.csv')['Received From'])

    def test_get_file_lines_closest_listing_wins_and_higher_ones_fill_gaps(self):
        directory = settings.input_path / 'upload'
        self.write_metadata(
            directory,
            {
                'received': {
                    'files': [
                        {'file_name': 'one.csv', 'file_path': 'assessment/one.csv', 'answered_by': 'Bashir'},
                        {'file_name': 'two.csv', 'file_path': 'assessment/two.csv', 'answered_by': 'Bashir'},
                    ],
                },
            },
        )
        self.write_metadata(
            directory / 'assessment',
            {'assessment_name': 'Test', 'received': {'files': [{'file_name': 'one.csv', 'answered_by': 'Crusher'}]}},
        )

        with self.subTest('A file listed by the closest metadata.yml uses that listing'):
            values = self.get_received_values(directory / 'assessment' / 'one.csv')

            self.assertEqual('Crusher', values['Received From'])
            self.assertEqual('Test', values['Assessment Name'])

        with self.subTest('A file not listed there is found in the metadata.yml above'):
            self.assertEqual('Bashir', self.get_received_values(directory / 'assessment' / 'two.csv')['Received From'])

    def test_get_file_lines_does_not_guess_between_files_listed_by_name_only(self):
        directory = settings.input_path / 'upload'
        self.write_metadata(
            directory,
            {
                'received': {
                    'files': [
                        {'file_name': 'data.csv', 'answered_by': 'Bashir'},
                        {'file_name': 'data.csv', 'answered_by': 'Crusher'},
                    ],
                },
            },
        )

        self.assertNotIn('Received From', self.get_received_values(directory / 'data.csv'))

    def test_get_file_lines_finds_extracted_middleware_collections_by_their_archive(self):
        directory = settings.input_path / 'upload'
        self.write_metadata(
            directory,
            {
                'received': {
                    'files': [
                        {
                            'file_name': 'mwCollection-host.tar.gz',
                            'file_path': 'mwCollection-host.tar.gz',
                            'answered_by': 'Bashir',
                        },
                    ],
                },
            },
        )

        self.assertEqual('Bashir', self.get_received_values(directory / 'mwCollection-host')['Received From'])

    def test_get_file_lines_indexes_the_listed_files_once(self):
        file_count = 50
        directory = settings.input_path / 'upload'
        names = [f'file{number}.csv' for number in range(file_count)]
        self.write_metadata(
            directory,
            {
                'received': {
                    'files': [{'file_name': name, 'file_path': name, 'answered_by': 'Bashir'} for name in names],
                },
            },
        )

        with mock.patch.object(
            received_data_overview,
            'name_variants',
            wraps=received_data_overview.name_variants,
        ) as name_variants:
            lines = received_data_overview.get_file_lines(None, {str(directory / name): {} for name in names}, '', {})

        self.assertEqual({'Bashir'}, {get_values(line)['Received From'] for line in lines})
        self.assertEqual(file_count, name_variants.call_count)

    def test_get_file_lines_without_metadata(self):
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'classified.csv'),
            identified_evidence_set_type='sccm',
            identified_type='other',
        )
        zyncc_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'answers.csv'),
            identified_evidence_set_type='zyncc_workflow',
            identified_type='assessment_answers',
        )
        contents = {
            'classified.csv': {},
            'answers.csv': {},
            'mwCollection-machine1_FMW.tar': {},
            'archive.zip': {'inner.csv': {}},
            'unknown.csv': {},
        }
        evidence_files = {evidence_file.path: evidence_file, zyncc_file.path: zyncc_file}

        lines = received_data_overview.get_file_lines(None, contents, '', evidence_files)

        values = {line_values['File Name']: line_values for line_values in map(get_values, lines)}
        self.assertEqual(
            {
                'classified.csv': {
                    'File ID': 1,
                    'File Name': 'classified.csv',
                    'Compressed File Name': None,
                    'SCCM Evidence Files': 'TRUE',
                    'Classified Count': 'TRUE',
                },
                'answers.csv': {
                    'File ID': 2,
                    'File Name': 'answers.csv',
                    'Compressed File Name': None,
                    'Zyncc Workflow': 'TRUE',
                    'Classified Count': 'TRUE',
                    'Manual Review': 'TRUE',
                },
                'mwCollection-machine1_FMW.tar': {
                    'File ID': 3,
                    'File Name': 'mwCollection-machine1_FMW.tar',
                    'Compressed File Name': None,
                    'FMW Evidence Archives': 'TRUE',
                    'Classified Count': 'TRUE',
                },
                'archive.zip': {
                    'File ID': 4,
                    'File Name': 'archive.zip',
                    'Compressed File Name': None,
                    'Archive Files': 'TRUE',
                    'Classified Count': 'TRUE',
                },
                'inner.csv': {
                    'File ID': '4.1',
                    'File Name': 'inner.csv',
                    'Compressed File Name': 'archive.zip',
                    'Source': 'Extracted',
                },
                'unknown.csv': {
                    'File ID': 5,
                    'File Name': 'unknown.csv',
                    'Compressed File Name': None,
                },
            },
            values,
        )

    def test_get_file_lines_with_metadata(self):
        directory = settings.input_path / 'upload'
        directory.mkdir()
        (directory / 'metadata.yml').write_text(METADATA)
        (directory / 'zyncc_metadata.csv').touch()
        contents = {
            str(directory / 'archive.zip'): {
                str(directory / 'inner.csv'): {},
            },
            str(directory / 'other.csv'): {},
        }

        lines = received_data_overview.get_file_lines(None, contents, '', {})

        values = {line_values['File Name']: line_values for line_values in map(get_values, lines)}
        with self.subTest('Files with received info get the source, date and sender'):
            self.assertEqual('Upload', values['archive.zip']['Source'])
            self.assertEqual('2025-01-02', values['archive.zip']['Date Received'])
            self.assertEqual('Garak', values['archive.zip']['Received From'])

        with self.subTest('Children without received info only get the metadata fields'):
            self.assertEqual('Bashir BU', values['inner.csv']['OpCo/BU'])
            self.assertNotIn('Source', values['inner.csv'])

        with self.subTest('Files without received info only get the metadata fields'):
            self.assertEqual('Bashir BU', values['other.csv']['OpCo/BU'])
            self.assertNotIn('Date Received', values['other.csv'])

    def test_get_file_lines_extracted_with_file_info(self):
        contents = {'archive.zip': {'inner.csv': {}}}
        file_info = {'answer_date': '2025-02-02', 'answered_by': 'Odo'}

        lines = received_data_overview.get_file_lines(
            'outer.zip',
            contents,
            '1',
            {},
            file_info=file_info,
        )

        values = {line_values['File Name']: line_values for line_values in map(get_values, lines)}
        self.assertEqual('1.1', values['archive.zip']['File ID'])
        self.assertEqual('Extracted', values['archive.zip']['Source'])
        self.assertEqual('Odo', values['archive.zip']['Received From'])
        self.assertEqual('1.1.1', values['inner.csv']['File ID'])

        with self.subTest('Extracted files without file info only get the source'):
            lines = received_data_overview.get_file_lines('outer.zip', contents, '1', {})

            values = {line_values['File Name']: line_values for line_values in map(get_values, lines)}
            self.assertEqual('Extracted', values['archive.zip']['Source'])
            self.assertNotIn('Received From', values['archive.zip'])

    def test_get_file_lines_inherits_business_unit(self):
        previous_add_fields = [ReportField('OpCo/BU', value='Bashir BU', required=False)]

        lines = received_data_overview.get_file_lines(
            'outer.zip',
            {'inner.csv': {}},
            '1',
            {},
            previous_add_fields=previous_add_fields,
        )

        self.assertEqual('Bashir BU', get_values(lines[0])['OpCo/BU'])

    def test_get_file_lines_resolves_relative_paths_in_input_path(self):
        lines = received_data_overview.get_file_lines(None, {'relative.csv': {}}, '', {})

        self.assertEqual(['relative.csv'], [get_values(line)['File Name'] for line in lines])

    def test_get_file_lines_warns_about_unmapped_evidence_set_type(self):
        evidence_file = files_factories.EvidenceFileFactory.build(
            path=str(settings.input_path / 'mystery.csv'),
            identified_evidence_set_type='unmapped_type',
        )

        with mock.patch.object(received_data_overview, 'logger') as logger:
            lines = received_data_overview.get_file_lines(
                None,
                {'mystery.csv': {}},
                '',
                {evidence_file.path: evidence_file},
            )

        logger.warning.assert_called_once()
        self.assertIn("'unmapped_type'", logger.warning.call_args.args[0])
        self.assertNotIn('Classified Count', get_values(lines[0]))

        with self.subTest('Files that are not evidence files do not warn'):
            with mock.patch.object(received_data_overview, 'logger') as logger:
                received_data_overview.get_file_lines(None, {'unknown.csv': {}}, '', {})

            logger.warning.assert_not_called()

    @mock.patch('discovery.reports.received_data_overview.ExcelReport')
    def test_run_generates_report(self, excel_report):
        report = excel_report.return_value.__enter__.return_value

        with mock.patch.object(received_data_overview, 'get_received_data_overview_view', return_value={}):
            result = received_data_overview.run()

        excel_report.assert_called_once_with('1_received_data_overview.xlsx')
        report.add_styled_data_sheet.assert_called_once_with(name='Received Data Overview')
        self.assertEqual({'file~1_received_data_overview.xlsx': True}, result)


class ReceivedDataOverviewViewTest(ArangoZaeTestCase):
    def test_view(self):
        input_path = Path(settings.input_path)
        (input_path / 'metadata.yml').write_text('received: {}')
        (input_path / '.DS_Store').touch()
        (input_path / 'classified.csv').touch()
        (input_path / 'sub').mkdir()
        (input_path / 'sub' / 'inner.csv').touch()
        (input_path / 'mwCollection-machine1_masked').mkdir()
        (input_path / 'mwCollection-machine1_masked' / 'ignored.txt').touch()
        files_factories.EvidenceFileFactory(
            path=str(input_path / 'classified.csv'),
            identified_evidence_set_type='sccm',
            inferred=False,
        )

        view = received_data_overview.get_received_data_overview_view()

        lines = {get_values(line)['File Name']: get_values(line) for line in view['data']}
        self.assertEqual({'classified.csv', 'inner.csv', 'mwCollection-machine1_masked'}, set(lines))
        self.assertEqual('TRUE', lines['classified.csv']['SCCM Evidence Files'])
        self.assertEqual('TRUE', lines['mwCollection-machine1_masked']['FMW Evidence Archives'])
        self.assertNotIn('Classified Count', lines['inner.csv'])
        self.assertIn('File ID', [field.header for field in view['header']])
        self.assertEqual([(('Manual Review',), ('Classified Count',))], view['column_groups'])
