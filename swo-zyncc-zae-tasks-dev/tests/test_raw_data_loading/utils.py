# %%
import inspect
import types

from functools import partial
from pathlib import Path

import regex as re

from zae_data_models import files, relations

from taskrunner.test.factories import files_factories

from discovery.catalog import EVIDENCE_SETS_CATALOG
from raw_data_loading import utils, validate_evidence_files


class RegexTestMixin:
    """This mixin adds a regex testing method which also validates that the matched groups are as expected."""

    maxDiff = None

    def assert_regex_match(self, regex, content, groups):
        match = re.search(regex, content, flags=re.MULTILINE)
        self.assertIsNotNone(match, msg='Regex did not match anything in the provided content.')
        self.assertEqual(groups, match.groupdict())

    def assert_regex_does_not_match(self, regex, content):
        match = re.search(regex, content, flags=re.MULTILINE)
        self.assertIsNone(match, msg='Regex matched something in the provided content.')

    def assert_regex_multiple_matches(self, regex, content, matches_expected):
        matches_found = re.finditer(regex, content)
        self.assertEqual(
            matches_expected,
            [match.groupdict() for match in matches_found],
        )


class CatalogTestMixin:
    """This mixin adds a catalog testing method which checks the validity of a raw data loading catalog."""

    maxDiff = None

    def test_catalog(self):
        catalog = utils.get_raw_data_loading_catalog(self.evidence_set_type, self.evidence_file_type)
        evidence_set_catalog = EVIDENCE_SETS_CATALOG[self.evidence_set_type]
        self.data_format = evidence_set_catalog['evidence_files'][self.evidence_file_type]['format']
        self.assert_valid_sections(catalog)

    def assert_valid_sections(self, sections, report_upto_here_seen=False, versions_seen=None):
        valid_key_types = {
            'name': str,
            'valid_if': types.FunctionType | types.BuiltinFunctionType,
            'report_upto_here': bool,
            'matchers': list,
            'versions': list,
            'pre_processor': types.FunctionType | types.BuiltinFunctionType | partial,
            'processor': types.FunctionType | types.BuiltinFunctionType | partial,
        }

        valid_keys_per_format = {
            'csv': {
                **valid_key_types,
                'header': list,
                'mapping': dict,
                'ignored_columns': list,
                'rows_to_skip': int,
            },
            'txt': {
                **valid_key_types,
                'regex': str,
            },
            'xlsx': {
                **valid_key_types,
                'sheet_name': str | int,
                'header': list,
                'header_rows': list,
                'skiprows': list,
                'mapping': dict,
                'ignored_columns': list,
                'required_sheet': bool,
                'lower_case_header': bool,
            },
            'xml': {
                **valid_key_types,
                'xpath': str,
                'code': str,
            },
        }

        for section in sections:
            self.assertIn('name', section, msg='All sections must have a name')

            with self.subTest(name=section['name']):
                # Make sure that if a section has report_upto_here that none
                # of its subsections also define that key.
                if report_upto_here_seen:
                    self.assertNotIn('report_upto_here', section, msg='Can not use report_upto_here in same nesting')

                # Check if only valid keys are used and that their values are the correct type
                for key, value in section.items():
                    self.assertIn(
                        key,
                        valid_keys_per_format[self.data_format],
                        msg='Invalid key for raw data loading section',
                    )
                    self.assertIsInstance(value, valid_keys_per_format[self.data_format][key])

                # Sanity checks
                if 'valid_if' in section and not section.get('matchers'):
                    self.fail('Success of this section depends on subsections, but there are none')
                if (
                    'versions' in section
                    and versions_seen is not None
                    and not set(section['versions']).issubset(versions_seen)
                ):
                    self.fail('Section versions are not a subset of ancestor section versions')
                if 'pre_processor' in section:
                    try:
                        dummy_section_data, dummy_evidence_file = None, None
                        inspect.signature(section['pre_processor']).bind(
                            dummy_section_data,
                            dummy_evidence_file,
                            sheet_name=None,
                            header_rows=None,
                        )
                    except TypeError as type_error:
                        self.fail(str(type_error))

                if 'processor' in section:
                    try:
                        # Test the correctness of processor args/kwargs
                        dummy_match, dummy_evidence_file = {}, None
                        inspect.signature(section['processor']).bind(
                            dummy_match,
                            dummy_evidence_file,
                        )
                    except TypeError as type_error:
                        self.fail(str(type_error))

                match self.data_format:
                    case 'txt':
                        if 'matchers' in section and 'regex' in section and '(?P<content>' not in section['regex']:
                            self.fail('Section has subsections, but the regex does not have a content group')
                        if 'matchers' not in section and 'regex' not in section:
                            self.fail('Section has no regex, but also no subsections')
                    case 'csv':
                        if 'processor' in section and 'header' not in section:
                            self.fail('Section has no header, so will never match, but does have a processor')
                    case 'xlsx':
                        if 'processor' in section and 'sheet_name' not in section:
                            self.fail('Section has no sheet_name, so will never match, but does have a processor')
                    case 'xml':
                        if all(key not in section for key in ['code', 'matchers', 'processor']):
                            self.fail('XPath sections must have at least a code, matchers, or processor')
                        if 'code' in section and 'processor' in section:
                            self.fail('XPath section can only have either code or processor, not both')
                    case _:
                        self.fail(f'Unsupported data_format {self.data_format}')

                # Check potential subsections
                subsections = section.get('matchers', [])
                report_upto_here = section.get('report_upto_here', report_upto_here_seen)
                versions = set(section['versions']) if 'versions' in section else versions_seen
                self.assert_valid_sections(subsections, report_upto_here, versions)


class TestDataMixin:
    def get_data_path(self, filename, test_path=__file__):
        return str(Path(test_path).parent / 'testdata' / filename)


class ProcessFileTestMixin(TestDataMixin):
    """This mixin adds testing methods which can check if test data is valid for a given catalog."""

    def process_test_file(self, filename, file_format, catalog, test_path=__file__):
        path = self.get_data_path(filename, test_path)
        evidence_set = files.EvidenceSet(path=path)
        evidence_file = files.EvidenceFile(path=path, name=filename)
        self.db.save_relation(evidence_set, relations.Contains(), evidence_file)

        evidence_file_processors = {
            'csv': utils.process_csv_file,
            'txt': utils.process_txt_file,
            'xlsx': utils.process_xlsx_file,
            'xml': utils.process_xml_file,
        }

        return evidence_file_processors[file_format](evidence_file, catalog)

    def assert_valid_results(self, results, line_count=0):
        evidence_file = files_factories.EvidenceFileFactory()
        report = validate_evidence_files.validate_evidence_file(evidence_file, results, line_count)
        self.assertTrue(report['valid'], msg='\n'.join(report['reasons'] or []))

    def assert_invalid_results(self, results, line_count=0):
        evidence_file = files_factories.EvidenceFileFactory()
        report = validate_evidence_files.validate_evidence_file(evidence_file, results, line_count)
        self.assertFalse(report['valid'])

    def assert_section_status(self, results, section_name, status='success', line_count=0):
        evidence_file = files_factories.EvidenceFileFactory()
        report = validate_evidence_files.validate_evidence_file(evidence_file, results, line_count)
        self.assertIn(
            (section_name, status),
            report['sections'],
        )
