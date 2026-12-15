# %%
import copy
import logging
import time
import traceback

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

import regex as re

from charset_normalizer import detect
from pandas import DataFrame, Index
from zae_data_models import files, generic, unix, windows, xml_files

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import db
from taskrunner.task_utils.decision_state import decision_state
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.reporting import ReportField, ReportGroup, rename_unnamed_or_nonstring_columns
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.util import report_result

from discovery.catalog import EVIDENCE_SETS_CATALOG
from inventory.utils import extract_machine_name_from_evidence_set
from raw_data_loading import csv_utils, validators, xlsx_utils, xml_utils
from raw_data_loading.base_processors import noop, save_raw_model
from raw_data_loading.exceptions import (
    DuplicateColumnsInDataError,
    DuplicateColumnsInMappedDataError,
    InvalidInputDataError,
    InvalidSyntaxError,
    MandatoryColumnsMissingError,
    MappingKeyNotFoundError,
    OptionalSectionNotFoundError,
    ProcessingError,
    SectionNotFoundError,
    SubsectionsValidationError,
)
from shared import raw_paths
from transformations import base_transformers

logger = logging.getLogger('zae')

PASSTHROUGH = r'(?P<content>[\w\W]+)'
NOT_MATCHED_STATUSES = (SectionNotFoundError.code, 'not_reached')
# Statuses that don't rule out this being an unrecognized variant: a plain non-match, a nested
# new-variant detection, or a header that is close but missing mandatory columns.
VARIANT_LIKE_STATUSES = (*NOT_MATCHED_STATUSES, 'new_variant_detected', MandatoryColumnsMissingError.code)


@contextmanager
def handle_section_error_and_runtime(evidence_file, section):
    """Determine the runtime of a section and capture unhandled errors.

    Args:
        evidence_file: The EvidenceFile which is being processed.
        section: section for which the runtime should be tracked.

    """
    section['impact'] = Impact.SUCCESS
    start = time.perf_counter()
    try:
        yield
    except Exception as error:
        exception_message = '. '.join(line.removesuffix('\n') for line in traceback.format_exception_only(error))

        section['status'] = 'unhandled_error'
        section['impact'] = Impact.ERROR
        section['message'] = f'Unhandled error: {exception_message}'
        report_result(
            status=section['impact'],
            message=f"Unhandled error during section: '{section['name']}', while processing file: '{evidence_file.path}'.",
            error=error,
        )
    finally:
        section['runtime'] = round(time.perf_counter() - start, 4)


@registered_lru_cache
def determine_encoding(path):
    """Determine file encoding based on file contents.

    If encoding can not be detected or file not found fallback to 'utf-8'.

    Args:
        path: path to file for which to determine encoding

    Returns:
        string: determined file encoding with 'utf-8' as fallback

    """
    fallback_encoding = 'utf-8'

    try:
        with path.open('rb') as file_bytes:
            sample = file_bytes.read(64 * 1024)
    except FileNotFoundError as error:
        # This should not happen but in case we end up using this function somewhere else it might
        # be a nice to have
        logger.warning(f'Error while trying to open file: {error}')
        return fallback_encoding

    encoding = detect(sample.strip())['encoding']
    if encoding and encoding.lower() != 'ascii':
        return encoding

    logger.debug(f'Unable to detect encoding for file: {path}. Using fallback {fallback_encoding}')

    return fallback_encoding


def determine_matched_line_numbers(content, match, line_offset=0):
    """Find first and last (inclusive) line in content which are included in the match.

    If the content being searched on has an offset in the original file
    content, provide it as the `line_offset`.
    By default the first line is counted as line number 0.

    """
    return (
        line_offset + get_line_number(content, match.start() + 1),
        line_offset + get_line_number(content, match.end()),
    )


def get_line_number(content, character_position):
    """Get line number of the character in the content.

    The first line is counted as line number 0.
    The position of the character is 1 indexed, so the second character has position 2.

    """
    return max(0, len(content[:character_position].splitlines()) - 1)


def check_for_mandatory_headers(mandatory_header, found_header):
    """Check if all mandatory columns are present in the found header.

    Args:
        mandatory_header: List of mandatory column names after applying the mapping.
        found_header: List of found column names after applying the mapping.

    Raises:
        MandatoryColumnsMissingError: If any mandatory column is not found.

    """
    # found headers might contain unmapped tuple headers which shouldn't be mandatory so ignore them
    lowercase_found_header = {
        column_name.lower() for column_name in found_header if column_name and not isinstance(column_name, tuple)
    }
    lowercase_mandatory_header = {column_name.lower() for column_name in mandatory_header}
    missing_mandatory_columns = lowercase_mandatory_header.difference(lowercase_found_header)

    if missing_mandatory_columns:
        raise MandatoryColumnsMissingError(
            f'Missing the following mandatory columns: {", ".join(missing_mandatory_columns)}',
        )


def check_for_unmapped_and_duplicated_columns(found_columns, column_mapping, ignored_columns=None):
    """Check that the found_columns contains only a subset of the columns from the mapping or `ignored_columns`.

    Raises:
        SectionNotFoundError: If no column in the data is mapped.
        DuplicateColumnsInDataError: When data has two identically named columns that would be mapped.
        DuplicateColumnsInMappedDataError: When data has two columns that would be mapped to same destination column.
        MappingKeyNotFoundError: If any found (and not ignored) columns are not mapped.

    """
    # Check for unmapped columns
    found_columns_unique = set(found_columns)
    known_columns_unique = set(column_mapping)
    if not found_columns_unique.intersection(known_columns_unique):
        raise SectionNotFoundError('No mapped columns found in the data.')

    # Check for duplicate mapped columns
    mappable_headers = [found_column for found_column in found_columns if found_column in column_mapping]
    if len(mappable_headers) != len(set(mappable_headers)):
        duplicate_columns = {column for column in mappable_headers if mappable_headers.count(column) > 1}
        raise DuplicateColumnsInDataError(
            'The following columns were found more than once in the data before applying the mapping:'
            f' {duplicate_columns}. Please check the source data.',
        )

    mapped_headers = [
        model_field for column_header, model_field in column_mapping.items() if column_header in found_columns
    ]
    if len(mapped_headers) != len(set(mapped_headers)):
        duplicate_columns = {column for column in mapped_headers if mapped_headers.count(column) > 1}
        raise DuplicateColumnsInMappedDataError(
            'The following columns were found more than once in the data after applying the mapping:'
            f' {duplicate_columns}. Please check the source data or the mapping.',
        )

    # Check for unmapped columns
    unmapped_columns = found_columns_unique.difference(known_columns_unique)
    if ignored_columns:
        unmapped_columns = unmapped_columns.difference(ignored_columns)
    if unmapped_columns:
        raise MappingKeyNotFoundError(f'No match for these columns in the catalog: {unmapped_columns}.')


def apply_column_mapping_to_row(row, column_mappings):
    """Apply column mapping to a row of data, returning the same data but with mapped keys.

    Args:
        row: a row of data in the form of a dict.
        column_mappings: dictionary mapping row column headers to model fields.

    Returns:
        The data with the columns renamed according to the mapping.

    """
    return {
        model_field: row[column_header]
        for column_header, model_field in column_mappings.items()
        if column_header in row
    }


def apply_column_mapping_to_data(data, column_mappings, ignored_columns=None):
    """Take the data and apply the `column_mapping` to rename columns.

    Raises:
        DuplicateColumnsInMappedDataError: When data has two columns that would be mapped to same destination column.

    If a column in the data is contained in `ignored_columns`, exclude it from the returned data.

    """
    if isinstance(data, DataFrame):
        if ignored_columns:
            data = data.drop(columns=ignored_columns, errors='ignore')
        if data.columns.nlevels > 1:
            data.columns = Index([column_mappings[column_header] for column_header in data.columns])
            return data
        else:
            renamed_data = data.rename(columns=column_mappings, errors='ignore')
            if len(renamed_data.columns) != len(set(renamed_data.columns)):
                duplicate_columns = {
                    column for column in renamed_data.columns if list(renamed_data.columns).count(column) > 1
                }
                raise DuplicateColumnsInMappedDataError(
                    'The following columns were found more than once in the data after applying the mapping:'
                    f' {duplicate_columns}. Please check the source data or the mapping.',
                )
            # Drop unmapped columns
            available_mapped_columns = sorted(set(column_mappings.values()).intersection(renamed_data.columns))
            return renamed_data[available_mapped_columns]
    elif isinstance(data, Generator):
        return (apply_column_mapping_to_row(row, column_mappings) for row in data)

    raise TypeError(
        'Expected one of the following types for `data` argument: pandas.DataFrame or Generator.'
        f' Got object of type {type(data)}',
    )


def handle_new_variant_detection(section, subsections, evidence_file):
    """Detect new variants and show a warning log that includes the file path and section name.

    A new variant is flagged when none of the sub-matchers matched at all, or when every sub-matcher
    that did fail only did so in a way that doesn't rule out a new variant (VARIANT_LIKE_STATUSES:
    a plain non-match, a nested new-variant detection, or missing mandatory columns). The status then
    bubbles up through every ancestor, while the assembled nested message(s) are kept rather than
    replaced by the generic text. Sub-matchers that fail with any other, more specific ProcessingError
    (e.g. MappingKeyNotFoundError because of newly encountered keys) keep the parent at its
    subsections_invalid status instead, surfacing that specific reason.
    """
    if any(subsection.get('status') == 'success' for subsection in subsections):
        return

    matched_but_failed = [
        subsection for subsection in subsections if subsection.get('status', 'not_reached') not in NOT_MATCHED_STATUSES
    ]

    # this is to prevent overly verbose logging (if flag is disabled in tools tab)
    # Only unmatched sub-matchers are pruned, sub-matchers carrying a meaningful error are always kept.
    if not decision_state('verbose_matchers'):
        section['matchers'] = matched_but_failed

    looks_like_new_variant = all(
        subsection.get('status', 'not_reached') in VARIANT_LIKE_STATUSES for subsection in subsections
    )

    if matched_but_failed:
        # Surface the underlying reason(s) instead of masking them with the generic message below.
        section['message'] = (
            '; '.join(
                f'[{subsection["name"]}] {subsection.get("message", subsection.get("status", "not_reached"))}'
                for subsection in matched_but_failed
            )
            + f' File: {evidence_file.path}'
        )
        if not looks_like_new_variant:
            # Known variant with a processing or mapping problem: keep the status set by subsections_valid().
            return
    else:
        section['message'] = (
            f'[{section["name"]}] New variant detected: table matched but no sub-matcher succeeded.'
            f' File: {evidence_file.path}'
        )

    section['status'] = 'new_variant_detected'
    section['impact'] = Impact.ERROR
    logger.warning(section['message'])
    report_result(status=Impact.ERROR, message=section['message'])


def process_csv(evidence_file, csv_data, header, sections):
    """Process the content of an EvidenceFile according to a sections catalog.

    The evidence_file is the EvidenceFile object currently being processed.
    The csv_data is an iterable yielding rows as dictionaries.
    Sections is a list of matchers which check if the header matches the expected
    headers, if it matches all data rows are provided to its processor.

    Since the data is provided as an iterable, it can be used only once,
    so only a single section should match and process the data.

    """
    for section in sections:
        with handle_section_error_and_runtime(evidence_file, section):
            if 'header' in section:
                try:
                    if section['header']:
                        mapped_header = [section.get('mapping', {}).get(column, column) for column in header]
                        check_for_mandatory_headers(section['header'], mapped_header)
                    if section.get('mapping'):
                        try:
                            check_for_unmapped_and_duplicated_columns(
                                header,
                                section['mapping'],
                                section.get('ignored_columns'),
                            )
                        except MappingKeyNotFoundError as error:
                            section['status'] = error.code
                            section['impact'] = error.impact
                            section['message'] = str(error)
                            # Keep processing the data after logging this error
                        mapped_csv_data = apply_column_mapping_to_data(
                            csv_data,
                            section['mapping'],
                            section.get('ignored_columns'),
                        )
                    # Process the data
                    processor = section.get('processor', noop)
                    processor(mapped_csv_data if section.get('mapping') else csv_data, evidence_file)
                except ProcessingError as error:
                    logger.error(f'[{section["name"]}] Processing failed: {error}')
                    section['status'] = error.code
                    section['impact'] = error.impact
                    section['message'] = str(error)
                    continue

            subsections = section.get('matchers', [])
            if subsections:
                process_csv(evidence_file, csv_data, header, subsections)

                if not subsections_valid(section):
                    handle_new_variant_detection(section, subsections, evidence_file)
                    continue

            section['status'] = 'success'


def process_content(evidence_file, content, sections, line_offset=0):
    """Process the content of an EvidenceFile according to a sections catalog.

    The evidence_file is the EvidenceFile object currently being processed.
    The content is the entire, or part of, the contents of the file.
    Sections is a list of regex matchers to apply to the content.
    The line_offset indicates on which line in the file the provided
    content starts (first line is 0).

    """
    for section in sections:
        with handle_section_error_and_runtime(evidence_file, section):
            section_regex = section.get('regex', PASSTHROUGH)
            match = re.search(section_regex, content, flags=re.MULTILINE)

            if not match:
                section['status'] = SectionNotFoundError.code
                section['impact'] = SectionNotFoundError.impact
                section['message'] = str(SectionNotFoundError('No match found for the regex'))
                continue

            # Store the line numbers of regex match
            section['line_numbers'] = determine_matched_line_numbers(content, match, line_offset)

            # Process the match
            processor = section.get('processor', noop)
            try:
                processor(match.groupdict(), evidence_file)
            except ProcessingError as error:
                logger.error(f'[{section["name"]}] Processing failed: {error}')
                section['status'] = error.code
                section['impact'] = error.impact
                section['message'] = str(error)
                continue

            # Pass matched group 'content' on to subsections
            subsections = section.get('matchers', [])
            if subsections:
                subcontent = match.groupdict().get('content', '')
                match_line_offset = line_offset + get_line_number(content, match.start('content'))
                process_content(evidence_file, subcontent, subsections, match_line_offset)

                if not subsections_valid(section):
                    handle_new_variant_detection(section, subsections, evidence_file)
                    continue

            section['status'] = 'success'


def process_xml(evidence_file, root, sections):
    """Process the content of an EvidenceFile according to a sections catalog.

    The evidence_file is the EvidenceFile object currently being processed.
    The root is the root element of the xml tree.
    Sections is a list of XPath matchers to apply to the element tree.

    """
    for section in sections:
        with handle_section_error_and_runtime(evidence_file, section):
            if 'processor' in section:
                xpath = section['xpath']
            else:
                xpath = f'({section["xpath"]})[1]'
            match = xml_utils.perform_xpath(root, xpath)

            if not match:
                section['status'] = SectionNotFoundError.code
                section['impact'] = SectionNotFoundError.impact
                section['message'] = str(SectionNotFoundError('No match found for the XPath'))
                continue

            code = section.get('code')
            if code:
                xpath_matched = xml_files.XpathMatched(
                    xpath=section['xpath'],
                    code=code,
                    evidence_file_path=evidence_file.path,
                )
                save_raw_model(xpath_matched, evidence_file)

            try:
                # Process XPath match
                processor = section.get('processor', noop)
                processor(match, evidence_file)
            except ProcessingError as error:
                section['status'] = error.code
                section['impact'] = error.impact
                section['message'] = str(error)

            # Process subsections
            # Subsections use absolute XPaths, and are not relative to parent sections.
            subsections = section.get('matchers', [])
            if subsections:
                process_xml(evidence_file, root, subsections)

                if not subsections_valid(section):
                    handle_new_variant_detection(section, subsections, evidence_file)
                    continue

            section['status'] = 'success'


def process_xlsx(evidence_file, excel_file, sections, skip_empty_data_check=False):
    """Process the content of an EvidenceFile according to a sections catalog.

    The evidence_file is the EvidenceFile object currently being processed.
    The excel_file is a pandas.ExcelFile.
    Sections is a list of XPath matchers to apply to the element tree.

    """
    for section in sections:
        with handle_section_error_and_runtime(evidence_file, section):
            if 'sheet_name' in section:
                try:
                    section_data = excel_file.parse(
                        na_values=['', 'NULL'],
                        keep_default_na=False,
                        na_filter=True,
                        dtype=str,
                        sheet_name=section['sheet_name'],
                        header=section['header_rows'],
                        skiprows=section.get('skiprows', []),
                    )
                    if len(section_data) == 0 and not skip_empty_data_check:
                        section['status'] = InvalidInputDataError.code
                        section['impact'] = InvalidInputDataError.impact
                        section['message'] = 'No data found for this file.'
                        continue
                except ValueError:
                    section['status'] = SectionNotFoundError.code
                    if section.get('required_sheet', True):
                        section['impact'] = SectionNotFoundError.impact
                    else:
                        section['impact'] = OptionalSectionNotFoundError.impact
                    section['message'] = str(SectionNotFoundError('No match found for the sheet name'))
                    continue
                try:
                    pre_processor = section.get('pre_processor')
                    if pre_processor:
                        section_data = pre_processor(
                            section_data,
                            evidence_file,
                            sheet_name=section['sheet_name'],
                            header_rows=section['header_rows'],
                        )
                    if section.get('lower_case_header'):
                        section_data.columns = section_data.columns.str.lower()
                    section_data.rename(columns=rename_unnamed_or_nonstring_columns, inplace=True)
                    if section.get('header'):
                        header = [section.get('mapping', {}).get(column, column) for column in section_data.columns]
                        check_for_mandatory_headers(section['header'], header)

                    section_data.dropna(axis=1, how='all', inplace=True)

                    if section.get('mapping'):
                        try:
                            check_for_unmapped_and_duplicated_columns(
                                section_data.columns,
                                section['mapping'],
                                section.get('ignored_columns'),
                            )
                        except MappingKeyNotFoundError as error:
                            section['status'] = error.code
                            section['impact'] = error.impact
                            section['message'] = str(error)
                            # Keep processing the data after logging this error
                        section_data = apply_column_mapping_to_data(
                            section_data,
                            section['mapping'],
                            section.get('ignored_columns'),
                        )

                    # Process the match
                    processor = section.get('processor', noop)
                    processor(section_data, evidence_file)
                except ProcessingError as error:
                    section['status'] = error.code
                    section['impact'] = error.impact
                    section['message'] = str(error)
                    continue

            subsections = section.get('matchers', [])
            if subsections:
                process_xlsx(evidence_file, excel_file, subsections)

                if not subsections_valid(section):
                    handle_new_variant_detection(section, subsections, evidence_file)
                    continue

            section['status'] = 'success'


def subsections_valid(section):
    """Validate based on status of subsections."""
    subsection_statuses = [subsection['status'] == 'success' for subsection in section['matchers']]
    valid_if = section.get('valid_if', validators.valid)

    if valid_if(subsection_statuses):
        return True

    section['status'] = SubsectionsValidationError.code
    section['impact'] = max(section['impact'], SubsectionsValidationError.impact)
    section['message'] = str(SubsectionsValidationError('Subsections are not valid'))
    return False


def scrub_sections(sections):
    """Remove keys from sections which contain a function to keep it pickleable."""
    keys_to_scrub = ['processor', 'valid_if', 'pre_processor']
    for section in sections:
        for key in keys_to_scrub:
            section.pop(key, None)

        if 'versions' in section:
            section['versions'] = [version.value for version in section['versions']]

        subsections = section.get('matchers', [])
        scrub_sections(subsections)


def get_evidence_files_of_type(evidence_set_type, evidence_file_type):
    return db.filter_iter(
        files.EvidenceFile,
        identified_evidence_set_type=evidence_set_type,
        identified_type=evidence_file_type,
        _loaded=False,
    )


def get_raw_data_loading_catalog(evidence_set_type, evidence_file_type):
    """Import the raw data loading catalog for the given evidence set and file type.

    The catalog module file must be called `catalog.py` and located in the
    `raw_data_loading` package in directories with the set and file types as names.
    The catalog variable itself must be called `SECTIONS`.

    """
    import_path = f'raw_data_loading.{evidence_set_type}.{evidence_file_type}.catalog'
    return __import__(import_path, fromlist=['SECTIONS']).SECTIONS


def process_evidence_files(evidence_set_type, evidence_file_type, slicer=None):
    """Process EvidenceFiles of the specified type with the corresponding catalog and processor."""
    if slicer is None:
        slicer = slice(None)

    catalog = get_raw_data_loading_catalog(evidence_set_type, evidence_file_type)
    data_format = EVIDENCE_SETS_CATALOG[evidence_set_type]['evidence_files'][evidence_file_type]['format']
    evidence_files = get_evidence_files_of_type(evidence_set_type, evidence_file_type)[slicer]

    evidence_file_processors = {
        'csv': process_csv_file,
        'txt': process_txt_file,
        'xlsx': process_xlsx_file,
        'xml': process_xml_file,
    }

    evidence_files_results = {
        evidence_file: evidence_file_processors[data_format](evidence_file, catalog) for evidence_file in evidence_files
    }

    # Do not overwrite result if there were any unhandled errors
    if not any(has_unhandled_error(results) for results in evidence_files_results.values()):
        report_failure(evidence_files_results)

    return evidence_files_results


def report_failure(evidence_files_results):
    failure_count = sum(
        1 for results in evidence_files_results.values() if any(section['status'] != 'success' for section in results)
    )

    if failure_count:
        try:
            failure_impact = max(
                section['impact'] for results in evidence_files_results.values() for section in results
            )
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(count=failure_count, status=failure_impact, message=f'{failure_count} invalid evidence files')
    else:
        report_result(
            count=len(evidence_files_results),
            status=Impact.SUCCESS,
            message=f'{len(evidence_files_results)} evidence files loaded',
        )


def process_csv_file(evidence_file, catalog):
    """Process an EvidenceFile with the provided catalog."""
    logger.debug(f'Reading: {evidence_file.path}')

    results = copy.deepcopy(catalog)
    first_section = next(iter(catalog), {})
    try:
        header = csv_utils.get_csv_header(
            evidence_file.path,
            first_section.get('rows_to_skip', 0),
            first_section.get('remove_empty', True),
        )
    except InvalidSyntaxError as error:
        for section in results:
            section['status'] = error.code
            section['impact'] = error.impact
            section['message'] = str(error)
    else:
        try:
            csv_data = csv_utils.get_csv_lines(
                evidence_file.path,
                first_section.get('rows_to_skip', 0),
            )
        except InvalidInputDataError as error:
            for section in results:
                section['status'] = error.code
                section['impact'] = error.impact
                section['message'] = str(error)
        else:
            process_csv(evidence_file, csv_data, header, results)

    scrub_sections(results)
    logger.debug(f'Finished processing: {evidence_file.path}')
    return results


def process_txt_file(evidence_file, catalog):
    """Process an EvidenceFile with the provided regex catalog."""
    logger.debug(f'Reading: {evidence_file.path}')
    results = copy.deepcopy(catalog)

    file_path = Path(evidence_file.path)
    file_encoding = determine_encoding(file_path)

    file_content = file_path.read_text(encoding=file_encoding, errors='replace')
    process_content(evidence_file, file_content, results, line_offset=0)

    scrub_sections(results)
    logger.debug(f'Finished processing: {evidence_file.path}')
    return results


def process_xml_file(evidence_file, catalog):
    """Process an EvidenceFile with the provided XPath catalog."""
    logger.debug(f'Reading: {evidence_file.path}')
    results = copy.deepcopy(catalog)
    try:
        root = xml_utils.get_root(evidence_file.path)
    except InvalidSyntaxError as error:
        for section in results:
            section['status'] = error.code
            section['impact'] = error.impact
            section['message'] = str(error)
    else:
        process_xml(evidence_file, root, results)

    scrub_sections(results)
    logger.debug(f'Finished processing: {evidence_file.path}')
    return results


def process_xlsx_file(evidence_file, catalog):
    """Process an EvidenceFile with the provided catalog."""
    logger.debug(f'Reading: {evidence_file.path}')
    results = copy.deepcopy(catalog)

    try:
        with xlsx_utils.ExcelFileReader(evidence_file.path) as excel_file:
            process_xlsx(evidence_file, excel_file, results)
    except InvalidSyntaxError as error:
        for section in results:
            section['status'] = error.code
            section['impact'] = error.impact
            section['message'] = str(error)

    scrub_sections(results)
    logger.debug(f'Finished processing: {evidence_file.path}')
    return results


def get_detail_data(evidence_set, results):
    found_files = []

    for evidence_file, file_results in results['evidence_files'].items():
        found_files.append(
            {
                'data': [
                    ReportGroup(
                        'Found evidence files',
                        ReportField('Name', evidence_file, 'name'),
                        ReportField(
                            'Required',
                            value=str(
                                EVIDENCE_SETS_CATALOG[evidence_set.type]['evidence_files'][
                                    evidence_file.identified_type
                                ].get('required', True),
                            ),
                        ),
                        ReportField('Valid', value=str(file_results['valid'])),
                        ReportField('Success rate', value=f'{file_results["found"]}/{file_results["total"]}'),
                        ReportField('File Path', evidence_file, 'path'),
                    ),
                ],
                'children': get_section_stats(file_results),
            },
        )

    return found_files


def get_section_stats(file_results):
    return [
        {
            'data': [
                ReportGroup(
                    'Found evidence files',
                    ReportField('Expected file sections', value=section_name),
                    ReportField('Success', value='Yes' if status == 'success' else 'No'),
                ),
            ],
        }
        for section_name, status in file_results['sections']
    ]


def find_fact_found_in_evidence_set(model_class, attribute, evidence_set):
    return find_facts_found_in_evidence_set(model_class, [attribute], evidence_set)[attribute]


def find_facts_found_in_evidence_set(model_class, attributes, evidence_set, return_as_set=True, **filters):
    path_to_model = raw_paths.evidence_set_to_model(model_class)
    records = db.get_related(evidence_set, path_to_model, **filters)

    if return_as_set:
        return_value_cast = set
    else:
        return_value_cast = list

    return {
        attribute: return_value_cast(
            str(getattr(record, attribute)) for record in records if hasattr(record, attribute)
        )
        for attribute in attributes
    }


def extract_and_split_machine_and_domain_name(evidence_set):
    """Attempt to extract a machine (or ip address) and domain name from evidence set name."""
    name = extract_machine_name_from_evidence_set(evidence_set)
    host = base_transformers.process_host_name(name, None)

    return (
        host.get('ip_address', host.get('name')),
        host.get('domain_name', '').partition('_')[0],
    )


def has_unhandled_error(results):
    return any(
        section.get('status', 'not_reached') == 'unhandled_error' or has_unhandled_error(section.get('matchers', []))
        for section in results
    )


def get_xml_file_counts(evidence_set, results, filename, identified_type):
    expected = len(db.filter_iter(generic.File, _evidence_set_id=evidence_set._id, name=filename))
    evidence_files = [
        evidence_file for evidence_file in results['evidence_files'] if evidence_file.identified_type == identified_type
    ]
    found = len(evidence_files)
    validated = len(
        [evidence_file for evidence_file in evidence_files if results['evidence_files'][evidence_file]['found'] != 0],
    )

    return [
        ReportGroup(
            identified_type.replace('_', '-'),
            ReportField('Expected', value=expected),
            ReportField('Found', value=found),
            ReportField('Validated', value=validated),
        ),
    ]


def running_processes_length_processor(evidence_set):
    related_unix_ps = db.filter_iter(unix.Ps, _evidence_set_id=evidence_set._id)
    related_windows_win32_process = db.filter_iter(windows.Win32Process, _evidence_set_id=evidence_set._id)
    running_processes_length = str(len(related_unix_ps) + len(related_windows_win32_process))

    return running_processes_length


def presence_of_middleware_files(evidence_set, path_to_evidence_file, identified_type):
    evidence_file = None
    validity = True
    message = None

    try:
        evidence_file = db.get_one_related(evidence_set, path_to_evidence_file, identified_type=identified_type)
    except MultipleObjectsReturned:
        evidence_files = db.get_related(evidence_set, path_to_evidence_file, identified_type=identified_type)
        if len({evidence_file.sha1 for evidence_file in evidence_files}) == 1:
            evidence_file = evidence_files[0]
        else:
            validity = False
            message = f'Multiple conflicting {identified_type} files found for this evidence set.'
    except ObjectDoesNotExist:
        validity = False
        message = f'No {identified_type} file found for this evidence set.'

    return evidence_file, validity, message


def script_command_options_vs_filesystem_info(info_txt_evidence_file, path_to_generic_processed_metadata, variant):
    validity = True
    message = None

    try:
        script_command_options_metadata = db.get_one_related(
            info_txt_evidence_file,
            path_to_generic_processed_metadata,
            script_command_options__ne=None,
        )
        if variant == 'unix':
            filesystem_metadata = db.get_related(
                info_txt_evidence_file,
                path_to_generic_processed_metadata,
                filesystem__ne=None,
            )
        elif variant == 'windows':
            filesystem_metadata = db.get_related(
                info_txt_evidence_file,
                path_to_generic_processed_metadata,
                drive__ne=None,
            )
        else:
            raise NotImplementedError(f'Unsupported {variant=}.')

        # Check the mounted filesystem locations
        # TODO: check if there are drive_types to be excluded
        mounted_on = {
            filesystem.mounted if variant == 'unix' else filesystem.drive.lower() for filesystem in filesystem_metadata
        }

        if '-d' in script_command_options_metadata.script_command_options:
            script_command_options = script_command_options_metadata.script_command_options.split()
            drives_to_search = set(script_command_options[script_command_options.index('-d') + 1].lower().split(','))
            if (variant == 'unix' and '/' not in drives_to_search) or variant == 'windows':
                difference_sets = mounted_on.difference(drives_to_search)
                if difference_sets:
                    message = f"Not all drives have been scanned ('{difference_sets}') and XML files might be on the un-scanned drives."
    except (ValueError, ObjectDoesNotExist):
        validity = False
        message = 'Script command options not recognized.'

    return validity, message


def validity_direct_mw_evidences(evidence_set):
    """Determine validity of a middleware evidence set.

    Validity is based on various criteria:
    - If an info evidence file exists it must be valid
    - If a mwcollection evidence file exists it must have content
    - …

    """
    validity = True
    messages = set()

    path_to_evidence_file = raw_paths.EvidenceSet.to_evidence_files
    path_to_generic_processed_metadata = raw_paths.EvidenceFile.to_processed_metadata

    collection_data = find_facts_found_in_evidence_set(
        generic.ProcessedMetadata,
        [
            'script_name',
            'script_version',
            'search_start_date',
            'search_finish_date',
            'script_command_user',
            'script_command_options',
            'nfs_available',
            'search_nfs',
            'sorted_files_count',
        ],
        evidence_set,
        **{
            raw_paths.RawDataModel.to_evidence_file_identified_type_notin: (
                'db_list_csv',
                'db_list_txt',
            ),
        },
    )

    # Check presence and validity of the info.txt
    info_txt_evidence_file, valid, message = presence_of_middleware_files(
        evidence_set,
        path_to_evidence_file,
        identified_type='info',
    )
    if message:
        messages.add(message)

    if info_txt_evidence_file and info_txt_evidence_file.valid is not True:
        validity = False
        messages.add('Not all mandatory parts are present in the info.txt file.')

    # Check presence and validity of the mwCollection
    mwcollection_evidence_file, valid, message = presence_of_middleware_files(
        evidence_set,
        path_to_evidence_file,
        identified_type='mwcollection',
    )
    if message:
        messages.add(message)

    # Validity mwCollection file based off of line counts
    if mwcollection_evidence_file and not mwcollection_evidence_file.line_count:
        validity = False
        messages.add('Output invalid due to too low line count.')

    # Validity based off of script user and whether script ran successfully
    if ', '.join(collection_data['script_name']).endswith('.sh'):
        if ', '.join(collection_data['script_command_user']) != 'root':
            messages.add(
                f"Please validate if user '{', '.join(collection_data['script_command_user'])}' has root privileges.",
            )

        # Validity mwCollection file based off of file counts
        if (
            mwcollection_evidence_file
            and collection_data['sorted_files_count']
            and any(int(file_count) > 0 for file_count in collection_data['sorted_files_count'])
            and mwcollection_evidence_file.line_count < 5
        ):
            validity = False
            messages.add('The mwcollection file does not have the expected content (listing of scanned files).')
        elif not collection_data['sorted_files_count']:
            validity = False
            messages.add('The mwcollection file does not have the sorted files count available.')

        # script has been run successfully according to the output
        if mwcollection_evidence_file and not db.get_related(
            mwcollection_evidence_file,
            path_to_generic_processed_metadata,
            successful_script_run__ne=None,
        ):
            validity = False
            messages.add('(mw)Collection-machine.txt file does not include the expected end message.')

        valid, message = script_command_options_vs_filesystem_info(
            info_txt_evidence_file,
            path_to_generic_processed_metadata,
            variant='unix',
        )
        if message:
            messages.add(message)
        validity = validity and valid
    else:
        messages.add('Please validate if the user which was used to run the script has admin privileges.')

        valid, message = script_command_options_vs_filesystem_info(
            info_txt_evidence_file,
            path_to_generic_processed_metadata,
            variant='windows',
        )
        if message:
            messages.add(message)
        validity = validity and valid

    # Check for major XML files found in the evidence sets
    major_xml_evidence_file_types = {
        'registry': False,
        'domain_registry': False,
        'config': False,
        'opmn': False,
        'comps': False,
    }

    for evidence_file_type in major_xml_evidence_file_types:
        major_xml_evidence_files = db.get_related(
            evidence_set,
            path_to_evidence_file,
            identified_type=evidence_file_type,
        )
        if major_xml_evidence_files:
            major_xml_evidence_file_types[evidence_file_type] = True

    if not any(value for value in major_xml_evidence_file_types.values()):
        # TODO: remove validity statement and message after we change XML found to XML validated
        validity = False
        messages.add('No major XML files found.')

    # TODO: indent 1 more after we change XML found to XML validated
    # NFS present and searched
    if collection_data['nfs_available'] and collection_data['search_nfs']:
        pass

    # NFS present and not searched
    elif ', '.join(collection_data['nfs_available']) and not ', '.join(collection_data['search_nfs']):
        running_processes_length = int(running_processes_length_processor(evidence_set))

        if running_processes_length >= 1:
            messages.add('Running processes are available.')
            # TODO: re-enable after we change XML found to XML validated
            # messages.add('No major XML files collected but running processes are available.')
        else:
            validity = False
            messages.add('No running processes are available and NFS is not scanned.')
            # TODO: re-enable after we change XML found to XML validated
            # messages.add('No XML files or running processes are available and NFS is not scanned.')

    # NFS not available
    else:
        running_processes_length = int(running_processes_length_processor(evidence_set))

        if running_processes_length >= 1:
            messages.add('Running processes are available.')
            # TODO: re-enable after we change XML found to XML validated
            # messages.add('No major XML files collected but running processes are available.')
        else:
            validity = False
            messages.add('No running processes are available.')
            # TODO: re-enable after we change XML found to XML validated
            # messages.add('No XML files or running processes are available.')

    return validity, ' '.join(sorted(messages)), collection_data
