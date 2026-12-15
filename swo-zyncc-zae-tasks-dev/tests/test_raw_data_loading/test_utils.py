from collections.abc import Generator
from pathlib import Path
from textwrap import dedent
from unittest import mock

import regex as re

from pandas import DataFrame
from pandas.testing import assert_frame_equal

from taskrunner.task_utils.impacts import Impact
from taskrunner.test.factories import files_factories
from taskrunner.test.utils import ArangoZaeTestCase, ZaeTestCase

from raw_data_loading import exceptions, utils, validators, xlsx_utils

from tests.test_raw_data_loading.utils import TestDataMixin


class UtilsTestCase(TestDataMixin, ZaeTestCase):
    def setUp(self):
        super().setUp()

    def test_handle_section_error_and_runtime(self):
        evidence_file = files_factories.EvidenceFileFactory.build()

        with self.subTest('No error'):
            section = {}
            with utils.handle_section_error_and_runtime(evidence_file, section):
                pass

            self.assertIn('runtime', section)

        with self.subTest('With unhandled error'):
            section = {'name': 'Section 31'}
            with utils.handle_section_error_and_runtime(evidence_file, section):
                raise RuntimeError('')

            self.assertIn('runtime', section)
            self.assertEqual(Impact.ERROR, section['impact'])
            self.assertEqual('unhandled_error', section['status'])

    def test_determine_matched_line_numbers(self):
        content = dedent(
            """\
            DATABASE VERSION
            ------------------------------------------
            AUDIT_ID,BANNER,HOST_NAME,INSTANCE_NAME,SYSDATE

            0,"Oracle Database 11g Enterprise Edition Release 11.2.0.4.0 - 64bit Production",anac94,AMSSDEV,2018-06-04_14:46:36,
            0,"PL/SQL Release 11.2.0.4.0 - Production",anac94,AMSSDEV,2018-06-04_14:46:36,
            0,"CORE	11.2.0.4.0	Production",anac94,AMSSDEV,2018-06-04_14:46:36,
            0,"TNS for Linux: Version 11.2.0.4.0 - Production",anac94,AMSSDEV,2018-06-04_14:46:36,
            0,"NLSRTL Version 11.2.0.4.0 - Production",anac94,AMSSDEV,2018-06-04_14:46:36,
            DATABASE PATCHES
            -------------------------------------------
            AUDIT_ID,ACTION_TIME#ACTION#NAMESPACE#VERSION#ID#COMMENTS,HOST_NAME,INSTANCE_NAME,SYSDATE
            """,
        )
        patterns = [
            ((0, 0), r''),
            ((0, 0), r'DATABASE VERSION'),
            ((0, 0), r'DATABASE VERSION\n'),
            ((1, 2), r'\nAUDIT_ID'),  # This could match multiple times, the first match is returned.
            ((4, 4), r'Oracle Database (\w+) Enterprise Edition'),
            ((2, 2), r'AUDIT_ID,BANNER'),
            ((0, 10), r'\n-+\n(?P<table>[\w\W]+)\n-+\n'),
            ((9, 11), r'PATCHES\n\-+\nAUDIT'),
            ((0, 11), r'[\w\W]+'),
        ]
        for lines_numbers, pattern in patterns:
            with self.subTest(pattern=pattern):
                match = re.search(pattern, content, flags=re.MULTILINE)
                self.assertEqual(lines_numbers, utils.determine_matched_line_numbers(content, match))

    def test_get_line_number(self):
        content = dedent(
            """\
            appel
            banaan
            citroen
            """,
        )
        coordinates = [
            (0, -len(content) - 10),  # Negative out of range
            (0, 0),  # No characters
            (0, 1),  # First character first line
            (0, 3),  # Third character first line
            (0, 6),  # First new line character
            (1, 7),  # First character second line
            (2, -1),  # Second to last character
            (2, len(content)),  # Last (new line) character
            (2, len(content) + 10),  # Out of range
        ]
        for line_number, character_position in coordinates:
            with self.subTest(character_position=character_position):
                self.assertEqual(line_number, utils.get_line_number(content, character_position))

    def test_has_unhandled_error(self):
        with self.subTest('section without errors'):
            results_success = [{'status': 'success'}]
            self.assertFalse(utils.has_unhandled_error(results_success))

        with self.subTest('section with error'):
            results_unhandled_error = [{'status': 'unhandled_error'}]
            self.assertTrue(utils.has_unhandled_error(results_unhandled_error))

        with self.subTest('subsection with error'):
            results_subsection_unhandled_error = [
                {
                    'status': 'subsections_invalid',
                    'matchers': [{'status': 'unhandled_error'}],
                },
            ]
            self.assertTrue(utils.has_unhandled_error(results_subsection_unhandled_error))

    def test_process_content_new_variant_detection(self):
        evidence_file = files_factories.EvidenceFileFactory.build()
        content = 'Header\nKnown key: 1\nNew key: 2\n'
        mapping_error_message = "Unmatched key(s) in mapping: ['New key']"

        def raise_mapping_key_not_found(match, evidence_file):
            raise exceptions.MappingKeyNotFoundError(mapping_error_message)

        def raise_processing_error(match, evidence_file):
            raise exceptions.ProcessingError('Processing failed')

        def build_sections(sub_matchers):
            return [
                {
                    'name': 'Parent',
                    'regex': r'Header\n(?P<content>[\w\W]+)',
                    'valid_if': validators.only_one,
                    'matchers': sub_matchers,
                },
            ]

        for verbose_matchers in (True, False):
            with (
                self.subTest('No sub-matcher matched', verbose_matchers=verbose_matchers),
                mock.patch.object(utils, 'decision_state', return_value=verbose_matchers),
                mock.patch.object(utils, 'report_result') as report_result,
            ):
                sections = build_sections(
                    [
                        {'name': 'Variant A', 'regex': r'Unknown A: (?P<value>\d+)'},
                        {'name': 'Variant B', 'regex': r'Unknown B: (?P<value>\d+)'},
                    ],
                )
                utils.process_content(evidence_file, content, sections)

                parent = sections[0]
                self.assertEqual('new_variant_detected', parent['status'])
                self.assertEqual(Impact.ERROR, parent['impact'])
                self.assertIn('New variant detected', parent['message'])
                report_result.assert_called_once()
                self.assertEqual(2 if verbose_matchers else 0, len(parent['matchers']))

            for error_code, processor in (
                (exceptions.MappingKeyNotFoundError.code, raise_mapping_key_not_found),
                (exceptions.ProcessingError.code, raise_processing_error),
            ):
                with (
                    self.subTest('Sub-matcher matched but failed', error=error_code, verbose_matchers=verbose_matchers),
                    mock.patch.object(utils, 'decision_state', return_value=verbose_matchers),
                    mock.patch.object(utils, 'report_result') as report_result,
                ):
                    sections = build_sections(
                        [
                            {'name': 'Variant A', 'regex': r'Unknown A: (?P<value>\d+)'},
                            {'name': 'Variant B', 'regex': r'Known key: (?P<value>\d+)', 'processor': processor},
                        ],
                    )
                    utils.process_content(evidence_file, content, sections)

                    parent = sections[0]
                    self.assertEqual(exceptions.SubsectionsValidationError.code, parent['status'])
                    self.assertNotIn('New variant detected', parent['message'])
                    self.assertIn('[Variant B]', parent['message'])
                    report_result.assert_not_called()

                    failing_matcher = next(matcher for matcher in parent['matchers'] if matcher['name'] == 'Variant B')
                    self.assertEqual(error_code, failing_matcher['status'])
                    if error_code == exceptions.MappingKeyNotFoundError.code:
                        self.assertEqual(mapping_error_message, failing_matcher['message'])
                        self.assertIn(mapping_error_message, parent['message'])
                    matcher_names = [matcher['name'] for matcher in parent['matchers']]
                    expected_names = ['Variant A', 'Variant B'] if verbose_matchers else ['Variant B']
                    self.assertEqual(expected_names, matcher_names)

        with (
            self.subTest('Sub-matcher succeeded'),
            mock.patch.object(utils, 'decision_state', return_value=False),
            mock.patch.object(utils, 'report_result') as report_result,
        ):
            sections = build_sections(
                [
                    {'name': 'Variant A', 'regex': r'Unknown A: (?P<value>\d+)'},
                    {'name': 'Variant B', 'regex': r'Known key: (?P<value>\d+)'},
                ],
            )
            utils.process_content(evidence_file, content, sections)

            self.assertEqual('success', sections[0]['status'])
            self.assertEqual(2, len(sections[0]['matchers']))
            report_result.assert_not_called()

    def test_process_content_new_variant_detection_nested_bubbling(self):
        evidence_file = files_factories.EvidenceFileFactory.build()
        content = 'Header\nMidHeader\nGrandchild content here\n'

        sections = [
            {
                'name': 'Parent',
                'regex': r'Header\n(?P<content>[\w\W]+)',
                'valid_if': validators.only_one,
                'matchers': [
                    {
                        'name': 'Mid',
                        'regex': r'MidHeader\n(?P<content>[\w\W]+)',
                        'valid_if': validators.only_one,
                        'matchers': [
                            {'name': 'Grandchild A', 'regex': r'Unknown A: (?P<value>\d+)'},
                            {'name': 'Grandchild B', 'regex': r'Unknown B: (?P<value>\d+)'},
                        ],
                    },
                ],
            },
        ]

        with mock.patch.object(utils, 'decision_state', return_value=False), mock.patch.object(utils, 'report_result'):
            utils.process_content(evidence_file, content, sections)

        parent = sections[0]
        mid = parent['matchers'][0]
        self.assertEqual('new_variant_detected', mid['status'])
        # The nested new-variant status bubbles all the way up to the top-level section...
        self.assertEqual('new_variant_detected', parent['status'])
        self.assertEqual(Impact.ERROR, parent['impact'])
        # ...while keeping the nested section's own message instead of a generic parent-only message.
        self.assertIn('[Mid]', parent['message'])
        self.assertNotIn('[Parent]', parent['message'])

    def test_handle_new_variant_detection_mandatory_columns_missing_escalates(self):
        evidence_file = files_factories.EvidenceFileFactory.build()
        parent = {'name': 'Parent', 'status': exceptions.SubsectionsValidationError.code, 'impact': Impact.ERROR}
        subsections = [
            {
                'name': 'Variant A',
                'status': exceptions.MandatoryColumnsMissingError.code,
                'message': 'Missing the following mandatory columns: foo',
            },
            {'name': 'Variant B', 'status': exceptions.SectionNotFoundError.code},
        ]

        with mock.patch.object(utils, 'decision_state', return_value=False), mock.patch.object(utils, 'report_result'):
            utils.handle_new_variant_detection(parent, subsections, evidence_file)

        self.assertEqual('new_variant_detected', parent['status'])
        self.assertEqual(Impact.ERROR, parent['impact'])
        self.assertIn('Missing the following mandatory columns: foo', parent['message'])

    def test_handle_new_variant_detection_mixed_failures_do_not_escalate(self):
        evidence_file = files_factories.EvidenceFileFactory.build()
        parent = {'name': 'Parent', 'status': exceptions.SubsectionsValidationError.code, 'impact': Impact.ERROR}
        subsections = [
            {
                'name': 'Variant A',
                'status': exceptions.MandatoryColumnsMissingError.code,
                'message': 'Missing the following mandatory columns: foo',
            },
            {
                'name': 'Variant B',
                'status': exceptions.MappingKeyNotFoundError.code,
                'message': "No match for these columns in the catalog: {'bar'}.",
            },
        ]

        with mock.patch.object(utils, 'decision_state', return_value=False), mock.patch.object(utils, 'report_result'):
            utils.handle_new_variant_detection(parent, subsections, evidence_file)

        self.assertEqual(exceptions.SubsectionsValidationError.code, parent['status'])
        self.assertIn('Missing the following mandatory columns: foo', parent['message'])
        self.assertIn("No match for these columns in the catalog: {'bar'}.", parent['message'])

    def test_check_for_mandatory_headers(self):
        mandatory_header = ['a', 'b', 'c']
        good_headers = ['a', 'b', 'c', 'd', 'e']

        with self.subTest('Missing header "b" raises error'):
            bad_headers = ['a', 'c', 'd', 'e']
            with self.assertRaisesRegex(exceptions.MandatoryColumnsMissingError, ': b'):
                utils.check_for_mandatory_headers(mandatory_header, bad_headers)

        with self.subTest('All mandatory headers present'):
            utils.check_for_mandatory_headers(mandatory_header, good_headers)

        with self.subTest('Empty mandatory headers'):
            utils.check_for_mandatory_headers([], good_headers)

        with self.subTest('Header checks are case insensitive'):
            different_cases_mandatory_headers = ['a', 'B', 'C']
            different_cases_good_headers = ['A', 'b', 'C', 'd', 'e']
            utils.check_for_mandatory_headers(different_cases_mandatory_headers, different_cases_good_headers)

        with self.subTest('Tuple headers are ignored'):
            different_cases_good_headers = ['a', 'b', 'c', 'd', 'e', ('f', 'g')]
            utils.check_for_mandatory_headers(mandatory_header, different_cases_good_headers)

    def test_check_for_unmapped_and_duplicated_columns(self):
        base_mapping = {
            'william t': 'riker',
            'jean luc': 'picard',
            'doctor beverly': 'crusher',
        }
        base_found_columns = ['william t', 'jean luc', 'doctor beverly']

        with self.subTest('Test no unmapped or duplicated columns'):
            utils.check_for_unmapped_and_duplicated_columns(base_found_columns, base_mapping)

        with self.subTest('Test no mapped columns found in data'):
            alternate_found_columns = ['wesley']
            with self.assertRaises(exceptions.SectionNotFoundError):
                utils.check_for_unmapped_and_duplicated_columns(alternate_found_columns, base_mapping)

        with self.subTest('Test unmapped column raises MappingKeyNotFoundError'):
            extended_found_columns = ['william t', 'jean luc', 'doctor beverly', 'bashir', 'bones']
            with self.assertRaises(exceptions.MappingKeyNotFoundError):
                utils.check_for_unmapped_and_duplicated_columns(extended_found_columns, base_mapping)

        with self.subTest('Test ignored columns'):
            extended_found_columns = ['william t', 'jean luc', 'doctor beverly', 'bashir', 'bones']
            ignored_columns = ['bashir', 'bones']
            utils.check_for_unmapped_and_duplicated_columns(
                extended_found_columns,
                base_mapping,
                ignored_columns=ignored_columns,
            )

        with self.subTest('Test duplicate mappable columns raises DuplicateColumnsInDataError'):
            duplicate_found_columns = ['william t', 'jean luc', 'doctor beverly', 'jean luc']
            with self.assertRaises(exceptions.DuplicateColumnsInDataError):
                utils.check_for_unmapped_and_duplicated_columns(duplicate_found_columns, base_mapping)

        with self.subTest('Test duplicated column mapping raises DuplicateColumnsInMappedDataError'):
            duplicated_mapping = {
                'william t': 'riker',
                'jean luc': 'crusher',
                'doctor beverly': 'crusher',
            }
            with self.assertRaises(exceptions.DuplicateColumnsInMappedDataError):
                utils.check_for_unmapped_and_duplicated_columns(base_found_columns, duplicated_mapping)

        with self.subTest('Test mapping with unused mapping does not raise error'):
            extended_mapping = {
                'william t': 'riker',
                'jean luc': 'picard',
                'doctor beverly': 'crusher',
                'Katherine Pulaski': 'bones',
            }
            utils.check_for_unmapped_and_duplicated_columns(base_found_columns, extended_mapping)

    def test_apply_column_mapping_to_data(self):
        mapping = {
            'william t': 'riker',
            'william thomas': 'riker',
            'jean luc': 'picard',
            'doctor beverly': 'crusher',
        }
        multi_level_mapping = {
            ('william', 't'): 'riker',
            ('jean', 'luc'): 'picard',
            ('doctor', 'beverly'): 'crusher',
        }

        ignored_columns = [
            'wesley',
        ]
        multi_level_ignored_columns = [
            ('thomas', 'riker'),
        ]

        all_columns_data = [
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3},
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3},
        ]
        not_all_columns_data = [
            {'william t': 1, 'jean luc': 2},
            {'william t': 1, 'jean luc': 2},
        ]
        all_columns_with_ignored = [
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3, 'wesley': 4},
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3, 'wesley': 4},
        ]
        all_columns_data_with_unmapped = [
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3, 'worf': 4},
            {'william t': 1, 'jean luc': 2, 'doctor beverly': 3, 'worf': 4},
        ]
        multi_level_data_all_columns = [
            {('william', 't'): 1, ('jean', 'luc'): 2, ('doctor', 'beverly'): 3},
            {('william', 't'): 1, ('jean', 'luc'): 2, ('doctor', 'beverly'): 3},
        ]
        multi_level_data_all_columns_with_ignored = [
            {('william', 't'): 1, ('jean', 'luc'): 2, ('doctor', 'beverly'): 3, ('thomas', 'riker'): 4},
            {('william', 't'): 1, ('jean', 'luc'): 2, ('doctor', 'beverly'): 3, ('thomas', 'riker'): 4},
        ]
        columns_mapped_to_same_final_name = [
            {'william t': 1, 'william thomas': 2},
            {'william t': 1, 'william thomas': 2},
        ]

        expected_output_all_columns = [
            {'crusher': 3, 'picard': 2, 'riker': 1},
            {'crusher': 3, 'picard': 2, 'riker': 1},
        ]
        expected_output_not_all_columns = [
            {'picard': 2, 'riker': 1},
            {'picard': 2, 'riker': 1},
        ]
        expected_columns_mapped_to_same_final_name = [
            {'riker': 2},
            {'riker': 2},
        ]

        combinations = [
            ('All mapped columns present', False, all_columns_data, expected_output_all_columns),
            ('All mapped columns and ignored present', False, all_columns_with_ignored, expected_output_all_columns),
            (
                'All mapped columns and unmapped present ',
                False,
                all_columns_data_with_unmapped,
                expected_output_all_columns,
            ),
            ('Not all mapped columns present', False, not_all_columns_data, expected_output_not_all_columns),
            ('All mapped multi-level columns present', True, multi_level_data_all_columns, expected_output_all_columns),
            (
                'All mapped multi-level columns and ignored present',
                True,
                multi_level_data_all_columns_with_ignored,
                expected_output_all_columns,
            ),
        ]
        for msg, multi_level, data, expected in combinations:
            with self.subTest(msg, data_type='DataFrame (excel)'):
                if multi_level:
                    result = utils.apply_column_mapping_to_data(
                        DataFrame(data),
                        multi_level_mapping,
                        multi_level_ignored_columns,
                    )
                else:
                    result = utils.apply_column_mapping_to_data(DataFrame(data), mapping, ignored_columns)
                self.assertIsInstance(result, DataFrame)
                assert_frame_equal(DataFrame(expected), result)

            with self.subTest(msg, data_type='Generator (csv)'):
                input_generator = (row for row in data)
                if multi_level:
                    result = utils.apply_column_mapping_to_data(
                        input_generator,
                        multi_level_mapping,
                        multi_level_ignored_columns,
                    )
                else:
                    result = utils.apply_column_mapping_to_data(input_generator, mapping, ignored_columns)
                self.assertIsInstance(result, Generator)
                self.assertEqual(expected, [*result])

        with self.subTest('Multiple columns map to the same destination', data_type='DataFrame (excel)'):
            input_dataframe = DataFrame(columns_mapped_to_same_final_name)
            with self.assertRaises(exceptions.DuplicateColumnsInMappedDataError):
                utils.apply_column_mapping_to_data(input_dataframe, mapping)

        with self.subTest('Multiple columns map to the same destination', data_type='Generator (csv)'):
            # Get last value for a column, duplicate columns are checked earlier
            input_generator = (row for row in columns_mapped_to_same_final_name)
            result = utils.apply_column_mapping_to_data(input_generator, mapping)
            self.assertIsInstance(result, Generator)
            self.assertEqual(expected_columns_mapped_to_same_final_name, [*result])

        # Unsupported input type
        with self.subTest(
            'Attempting to pass in anything other than a DataFrame or Generator will result in a NotImplementedError',
        ):
            with self.assertRaises(TypeError):
                utils.apply_column_mapping_to_data('{1, 2, 3, 4, 5}', mapping)

    def test_determine_encoding(self):
        with self.subTest('Assert encoding for empty file'):
            test_file_path = Path(self.get_data_path('empty.txt'))
            encoding = utils.determine_encoding(test_file_path)
            with test_file_path.open('r', encoding=encoding) as file_handle:
                first_line = file_handle.readline().strip('\n')
            self.assertEqual('utf-8', encoding)
            self.assertEqual('', first_line)

        with self.subTest('Assert correct encoding detected for shift_jis'):
            test_file_path = Path(self.get_data_path('test_encoding/txt_cp932_encoded.txt'))
            encoding = utils.determine_encoding(test_file_path)
            with test_file_path.open('r', encoding=encoding) as file_handle:
                first_line = file_handle.readline().strip('\n')
            self.assertEqual('CP932', encoding)
            self.assertEqual('ソフトウェアバーション', first_line)

        with self.subTest('Assert correct encoding detected for utf-8'):
            test_file_path = Path(self.get_data_path('test_encoding/txt_utf8_encoded.txt'))
            encoding = utils.determine_encoding(test_file_path)
            with test_file_path.open('r', encoding=encoding) as file_handle:
                first_line = file_handle.readline().strip('\n')
            self.assertEqual('utf-8', encoding)
            self.assertEqual('ソフトウェアバーション', first_line)

        with self.subTest('Assert correct encoding detected for utf-16'):
            test_file_path = Path(self.get_data_path('test_encoding/txt_utf16_encoded.txt'))
            encoding = utils.determine_encoding(test_file_path)
            with test_file_path.open('r', encoding=encoding) as file_handle:
                first_line = file_handle.readline().strip('\n')
            self.assertEqual('UTF-16', encoding)
            self.assertEqual('ソフトウェアバーション', first_line)


class ProcessXlsxTests(TestDataMixin, ArangoZaeTestCase):
    def setUp(self):
        self.evidence_file = files_factories.EvidenceFileFactory()
        super().setUp()

    def test_empty_catalog(self):
        catalog = []
        with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_empty.xlsx')) as test_file:
            utils.process_xlsx(self.evidence_file, test_file, catalog)

        self.assertEqual([], catalog)

    def test_sheet_name(self):
        with self.subTest('Sheet name is present in workbook'):
            catalog = [
                {
                    'sheet_name': 'Bashir',
                    'header_rows': [0],
                },
            ]
            with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_sheetname.xlsx')) as test_file:
                utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

            self.assertEqual(Impact.SUCCESS, catalog[0]['impact'])

    def test_pre_processor(self):
        pre_processor_calls = []
        processed_data = []

        def pre_processor(section_data, evidence_file, *, sheet_name, header_rows):
            pre_processor_calls.append(
                {
                    'evidence_file': evidence_file,
                    'sheet_name': sheet_name,
                    'header_rows': header_rows,
                },
            )
            return section_data.rename(columns={'Beverly Crusher': 'Julian Bashir'})

        def processor(section_data, evidence_file):
            processed_data.append((section_data.copy(), evidence_file))

        catalog = [
            {
                'sheet_name': 'Bashir',
                'header_rows': [0],
                'mapping': {
                    'Julian Bashir': 'julian_bashir',
                },
                'pre_processor': pre_processor,
                'processor': processor,
            },
        ]
        with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_mapping.xlsx')) as test_file:
            utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

        self.assertEqual(Impact.SUCCESS, catalog[0]['impact'])
        self.assertEqual(
            [
                {
                    'evidence_file': self.evidence_file,
                    'sheet_name': 'Bashir',
                    'header_rows': [0],
                },
            ],
            pre_processor_calls,
        )
        self.assertEqual(1, len(processed_data))
        self.assertEqual(['julian_bashir'], processed_data[0][0].columns.tolist())
        self.assertIs(self.evidence_file, processed_data[0][1])

        with self.subTest('Sheet name is not present in workbook'):
            catalog = [
                {
                    'sheet_name': 'Not Bashir',
                    'header_rows': [0],
                },
            ]
            with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_sheetname.xlsx')) as test_file:
                utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

            self.assertEqual(Impact.ERROR, catalog[0]['impact'])
            self.assertEqual('No match found for the sheet name', catalog[0]['message'])

        with self.subTest('Sheet name is not present but required_sheet clause is False'):
            catalog = [
                {
                    'sheet_name': 'Not Bashir',
                    'header_rows': [0],
                    'required_sheet': False,
                },
            ]
            with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_sheetname.xlsx')) as test_file:
                utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

            self.assertEqual(Impact.WARNING, catalog[0]['impact'])
            self.assertEqual('No match found for the sheet name', catalog[0]['message'])

        with self.subTest('Sheet name is present but no data is mapped'):
            catalog = [
                {
                    'sheet_name': 'Bashir',
                    'header_rows': [0],
                    'mapping': {
                        'Julian Bashir': 'julian_bashir',
                    },
                },
            ]
            with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_mapping.xlsx')) as test_file:
                utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

            self.assertEqual(Impact.ERROR, catalog[0]['impact'])
            self.assertEqual('No mapped columns found in the data.', catalog[0]['message'])

        with self.subTest('Sheet name is present but no data is mapped'):
            catalog = [
                {
                    'sheet_name': 'Bashir',
                    'header_rows': [0],
                    'mapping': {
                        'Beverly Crusher': 'beverly_crusher',
                    },
                },
            ]
            with xlsx_utils.ExcelFileReader(self.get_data_path('xlsx_mapping.xlsx')) as test_file:
                utils.process_xlsx(self.evidence_file, test_file, catalog, skip_empty_data_check=True)

            self.assertEqual(Impact.SUCCESS, catalog[0]['impact'])
