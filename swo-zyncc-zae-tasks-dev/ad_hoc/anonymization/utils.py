# %%
"""Anonymization utils.

Contains various methods to aid with the processing and subsequent
anonymization of the evidence files in the data/input folder.

"""

import hashlib
import ipaddress
import shutil
import uuid

from contextlib import suppress
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas
import regex as re

from faker import Faker
from zae_data_models import files

from taskrunner.consts import settings
from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import base16_decode, base36_encode

from ad_hoc.anonymization import ignored_values, manual_value_inputs
from ad_hoc.anonymization.catalog import ANONYMIZATION_CATALOG
from shared import raw_paths as paths

_EXCEL_SUFFIXES = frozenset({'.xlsx', '.xlsm', '.xlsb', '.xltx', '.xltm'})


@dataclass
class AnonymizationReportItem:
    """This dataclass stores information to be shown in the output report.

    Currently only shows the errors.

    """

    impact: str = Impact.SUCCESS
    status: str = 'Success'
    message: str = 'Success'

    dict = asdict


class Anonymizer:
    """Contains the mapping of the various input values to their corresponding anonymized versions.

    Contains various methods to anonymize the input values while maintaining the structure of
    certain inputs (IPv4/IPv6).

    """

    def __init__(self, seed=42, salt='Eddington 0 6 5 Alpha Enable'):
        """Initialize a new instance with the specified Faker seed."""
        self.faker_instance = Faker()
        self.faker_instance.seed_instance(seed)
        self.salt = salt
        self.value_mapping = {}
        self._no_anonymize: set[str] = set()
        self.target_dir = settings.output_path / 'anonymization'

    def generate_output_folder(self):
        self.target_dir.mkdir(exist_ok=True)

    def anonymize_uuid(self, value_to_anonymize):
        """Check if value to anonymize can be parsed as a UUID.

        If so generate a new random uuid.

        Args:
            value_to_anonymize: the UUID to generate a mapping for.

        Returns:
            string: random uuid as a string

        """
        uuid.UUID(value_to_anonymize)

        new_uuid = self.faker_instance.uuid4()
        self.value_mapping[value_to_anonymize] = new_uuid

        return new_uuid

    def anonymize_addresses(self, value_to_anonymize):
        """Generates and returns a corresponding unique fake IP address to be mapped to the given address.

        Newly-generated addresses are stored in the value_mapping value.
        If the input is not a valid IP address, a ValueError is raised.

        Args:
            value_to_anonymize: the IP address to generate a mapping for.

        Returns:
            string: the fake IP address as a string

        """
        # Utilize separate address generators depending on the type of IPAddress of the input
        match type(ipaddress.ip_address(value_to_anonymize)):
            case ipaddress.IPv4Address:
                address_generator = self.faker_instance.ipv4
            case ipaddress.IPv6Address:
                address_generator = self.faker_instance.ipv6
            case _:
                raise NotImplementedError

        # Generate a new unique address via Faker and store new address in the mapping.
        new_address = address_generator()
        while new_address in set(self.value_mapping.values()):
            new_address = address_generator()

        self.value_mapping[value_to_anonymize] = new_address

        return new_address

    def anonymize_multiple_values(self, value_to_anonymize):
        """Attempt to anonymize a value which may be multiple values separated by common delimiters.

        Args:
            value_to_anonymize: the value to be anonymized

        Returns:
            string: an anonymized version of the given value.

        """
        # Symbols to keep in the anonymized value
        delimiters = ',; '

        has_delimiters = any(delimiter for delimiter in delimiters if delimiter in value_to_anonymize)
        if not has_delimiters:
            raise ValueError('No delimiters in value')

        anonymized_value = ''.join(
            part if part in delimiters else self.anonymize_value(part)
            for part in re.split(rf'([{delimiters}])', value_to_anonymize)
        )

        self.value_mapping[value_to_anonymize] = anonymized_value

        return anonymized_value

    def anonymize_structure_aware(self, value_to_anonymize):
        """Attempt to anonymize the given value whilst maintaining structure.

        Args:
            value_to_anonymize: the value to be anonymized

        Returns:
            string: an anonymized version of the given value.

        """
        # Symbols to keep in the anonymized value
        keep_symbols = '!:"#$%&\'()*+-./=?@\\^_'

        has_symbols = any(symbol for symbol in keep_symbols if symbol in value_to_anonymize)
        if not has_symbols:
            raise ValueError('No symbols to keep in value')

        anonymized_value = ''.join(
            # Escape backslashes since they can have special meaning in replace values for regexes
            part.replace('\\', '\\\\') if part in keep_symbols else self.anonymize_value(part)
            for part in re.split(rf'([{re.escape(keep_symbols)}])', value_to_anonymize)
        )

        self.value_mapping[value_to_anonymize] = anonymized_value

        return anonymized_value

    def anonymize_with_hash(self, value_to_anonymize):
        """Anonymize the given value using an sha512 hash.

        Perform base conversion to increase variations for shorter strings.
        Truncate the result to be no longer than the original value.

        Args:
            value_to_anonymize: the value to be anonymized

        Returns:
            string: an anonymized version of the given value.

        """
        hex_hash = hashlib.sha512(f'{self.salt}{value_to_anonymize.lower()}'.encode()).hexdigest().upper()

        if value_to_anonymize.isdigit():
            anonymized_value = base16_decode(hex_hash)[: len(value_to_anonymize)]
        else:
            anonymized_value = base36_encode(base16_decode(hex_hash))[: len(value_to_anonymize)]

        if value_to_anonymize.isupper():
            anonymized_value = anonymized_value.upper()

        self.value_mapping[value_to_anonymize] = anonymized_value
        return anonymized_value

    def anonymize_value(self, value_to_anonymize):
        """Attempt to anonymize the given value, maintaining structure and length where applicable.

        IPv4/IPv6 addresses and hostnames are faked using Faker.
        All other strings are obfuscated via sha512 and truncation.

        Args:
            value_to_anonymize: the value to be anonymized

        Returns:
            string: Anonymized version of the given value.

        """
        if not isinstance(value_to_anonymize, str):
            return None

        if value_to_anonymize in self.value_mapping:
            # Ensure no duplicates are generated, return already mapped value
            return self.value_mapping[value_to_anonymize]

        if value_to_anonymize in self._no_anonymize:
            return value_to_anonymize

        if value_to_anonymize.lower() in ignored_values.IGNORED_VALUES:
            # Ignored values are not stored in value_mapping to keep mappings.json clean
            self._no_anonymize.add(value_to_anonymize)
            return value_to_anonymize

        if len(value_to_anonymize) < 3:
            # Short values are not anonymized; not stored in mapping to keep mappings.json clean
            self._no_anonymize.add(value_to_anonymize)
            return value_to_anonymize

        with suppress(ValueError):
            # Attempt to anonymize a valid UUID
            return self.anonymize_uuid(value_to_anonymize)

        with suppress(ValueError):
            # Attempt to anonymize a valid IPv4 or IPv6 address
            return self.anonymize_addresses(value_to_anonymize)

        with suppress(ValueError):
            return self.anonymize_multiple_values(value_to_anonymize)

        with suppress(ValueError):
            return self.anonymize_structure_aware(value_to_anonymize)

        with suppress(ValueError):
            return self.anonymize_with_hash(value_to_anonymize)

        raise NotImplementedError('Value was not anonymized')

    def anonymize_path(self, relative_path):
        """Determine anonymized path for the given original path.

        Original path should be relative to the configured input path, to prevent anonymizing
        parts of the path higher up.

        Args:
            relative_path: the relative path to check for values to obfuscate

        """
        new_path = str(relative_path)
        # Replace all values in paths based on value mapping items.
        # Use alphanumeric-only boundaries instead of \b so that values adjacent to
        # underscores (e.g. _ynap.xlsx or hostname_INSTANCE) are correctly matched.
        for original_value, anonymized_value in self.value_mapping.items():
            if original_value == anonymized_value:
                continue
            # Use alphanumeric-only lookbehind/lookahead so that _ acts as a separator
            # on both sides, matching values like _ynap.xlsx and hostname_INSTANCE.
            # IGNORECASE so that e.g. 'jmmv' also replaces 'JMMV' in filenames.
            new_path = re.sub(
                rf'(?<![a-zA-Z0-9]){re.escape(original_value)}(?![a-zA-Z0-9])',
                anonymized_value,
                new_path,
                flags=re.IGNORECASE,
            )

        return new_path

    def get_target_path(self, evidence_file):
        """Determine anonymized output path for a given evidence file.

        Args:
            evidence_file: EvidenceFile object for which to determine target path

        Returns:
            Path: The new anonymized path

        """
        return self.target_dir / self.anonymize_path(Path(evidence_file.path).relative_to(settings.input_path))

    def output_anonymized_excel(self, original_path, adjusted_path):
        """Create anonymized Excel file."""
        replacement_map = {
            rf'(?<![a-zA-Z0-9]){re.escape(original_value)}(?![a-zA-Z0-9])': anonymized_value
            for original_value, anonymized_value in self.value_mapping.items()
            if original_value != anonymized_value
        }
        parse_kwargs = {'na_values': [''], 'keep_default_na': False, 'na_filter': True, 'dtype': str}
        with (
            pandas.ExcelFile(original_path, engine='calamine') as excel_file,
            pandas.ExcelWriter(adjusted_path) as excel_writer,
        ):
            for sheet_name in excel_file.sheet_names:
                # Peek at the raw rows first.  If row 0 is entirely blank/empty the file
                # has title rows above the real header (e.g. OEM mapping files) and we
                # must preserve the full row structure by reading with header=None and
                # writing without a pandas-generated header row.  For normal files we
                # use header=0 so that the column labels stay structural and are never
                # subject to value anonymization.
                df_peek = excel_file.parse(**parse_kwargs, sheet_name=sheet_name, header=None)
                first_row_blank = (
                    df_peek.empty
                    or df_peek.iloc[0]
                    .apply(
                        lambda x: pandas.isna(x) or str(x).strip() == '',
                    )
                    .all()
                )
                if first_row_blank:
                    df = df_peek
                    write_header = False
                else:
                    df = excel_file.parse(**parse_kwargs, sheet_name=sheet_name, header=0)
                    write_header = True

                df.infer_objects(copy=False).replace(
                    replacement_map,
                    inplace=False,
                    regex=True,
                ).to_excel(
                    excel_writer,
                    sheet_name=sheet_name,
                    index=False,
                    header=write_header,
                )

    def output_anonymized_csv(self, original_path, adjusted_path):
        """Create anonymized csv file."""
        replacement_map = {
            rf'(?<![a-zA-Z0-9]){re.escape(original_value)}(?![a-zA-Z0-9])': anonymized_value
            for original_value, anonymized_value in self.value_mapping.items()
            if original_value != anonymized_value
        }
        # Peek at the raw rows to detect blank leading rows (e.g. title rows above the
        # real header).  Use header=None + header=False only in that case; otherwise
        # keep header=0 so that column names remain structural and are not anonymized.
        df_peek = pandas.read_csv(original_path, dtype=str, header=None)
        first_row_blank = (
            df_peek.empty
            or df_peek.iloc[0]
            .apply(
                lambda x: pandas.isna(x) or str(x).strip() == '',
            )
            .all()
        )
        if first_row_blank:
            df = df_peek
            write_header = False
        else:
            df = pandas.read_csv(original_path, dtype=str, header=0)
            write_header = True

        df.infer_objects(copy=False).replace(
            replacement_map,
            inplace=False,
            regex=True,
        ).to_csv(
            adjusted_path,
            index=False,
            header=write_header,
        )

    def output_anonymized_plain_text(self, original_path, adjusted_path):
        """Create anonymized plain text file."""
        content = original_path.read_text(errors='replace')
        for original_value, anonymized_value in self.value_mapping.items():
            if original_value == anonymized_value:
                continue
            content = re.sub(
                rf'(?<![a-zA-Z0-9]){re.escape(original_value)}(?![a-zA-Z0-9])',
                anonymized_value,
                content,
            )
        adjusted_path.write_text(content)

    def output_anonymized_docx(self, original_path, adjusted_path):
        """Create anonymized docx file by processing XML content within the ZIP archive.

        A docx is a ZIP archive of XML files. Text replacement is applied only to the
        XML/rels entries so that binary assets (images, fonts) are preserved intact.

        """
        import zipfile

        replacement_map = {
            original_value: anonymized_value
            for original_value, anonymized_value in self.value_mapping.items()
            if original_value != anonymized_value
        }

        with (
            zipfile.ZipFile(original_path, 'r') as zin,
            zipfile.ZipFile(adjusted_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout,
        ):
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.endswith(('.xml', '.rels')):
                    content = data.decode('utf-8', errors='replace')
                    for original_value, anonymized_value in replacement_map.items():
                        content = re.sub(
                            rf'(?<![a-zA-Z0-9]){re.escape(original_value)}(?![a-zA-Z0-9])',
                            anonymized_value,
                            content,
                        )
                    data = content.encode('utf-8')
                zout.writestr(item, data)

    def output_to_anonymized_file(self, original_path, adjusted_path):
        """Copy a file from the original folder to the target folder and applying the mapping.

        Args:
            original_path: the original path to copy the lines from
            adjusted_path: the path of the file to copy the lines to

        """
        adjusted_path.parent.mkdir(parents=True, exist_ok=True)

        suffix = original_path.suffix.lower()
        if suffix in _EXCEL_SUFFIXES:
            self.output_anonymized_excel(original_path, adjusted_path)
        elif suffix == '.csv':
            try:
                self.output_anonymized_csv(original_path, adjusted_path)
            except Exception:
                self.output_anonymized_plain_text(original_path, adjusted_path)
        elif suffix == '.docx':
            self.output_anonymized_docx(original_path, adjusted_path)
        else:
            self.output_anonymized_plain_text(original_path, adjusted_path)

    def remove_files(self):
        """Remove all files in the anonymization output folder."""
        shutil.rmtree(self.target_dir, ignore_errors=True)

    def collect_data_to_anonymize(self, evidence_set_type, evidence_file_type):
        """Go through all evidence files of a specific types to anonymize them.

        Data that should be anonymized is collected based on the anonymization catalog.

        Args:
            evidence_set_type: type of the evidence set for anonymization.
            evidence_file_type: type of the evidence file for anonymization.

        Returns:
            dict: key is the evidence file type and the value a dictionary with for each
                evidence file the anaonymizaion results.

        """
        results = {}

        try:
            section = ANONYMIZATION_CATALOG[evidence_set_type][evidence_file_type]
        except KeyError:
            if get_evidence_files_of_type(evidence_set_type, evidence_file_type):
                raise NotImplementedError(f'Missing configuration for {evidence_set_type} - {evidence_file_type}')

        evidence_files = get_evidence_files_of_type(evidence_set_type, evidence_file_type)

        for evidence_file in evidence_files:
            results[evidence_file] = AnonymizationReportItem()

            # Find how to anonymize in catalog
            if 'regexes' in section:
                file_content = Path(evidence_file.path).read_text(errors='replace')
                self.process_data(file_content, section)

            if 'csv_column_names' in section:
                self.process_csv_file(evidence_file, section)

            if 'xlsx_column_names' in section:
                self.process_excel_file(evidence_file, section)

            if 'models' in section:
                self.process_models(evidence_file, section)

            results[evidence_file] = results[evidence_file].dict()

        # Remove any incorrectly mapped empty strings
        self.value_mapping.pop('', None)

        # TODO: set up proper results and reporting for anonymization process
        return {evidence_file_type: results}

    def perform_anonymization(self, evidence_set_type, evidence_file_type):
        """Perform the anonymization over all files.

        Utilize the processed anonymized value mappings to replace all relevant strings.

        Args:
            evidence_set_type: the type of the evidence set for anonymization.
            evidence_file_type: the type of the evidence file for anonymization.

        Returns:
            dict: key is the evidence file type and the value a dictionary with for each
                evidence file the anaonymizaion results.

        """
        results = {}
        evidence_files = get_evidence_files_of_type(evidence_set_type, evidence_file_type)

        for evidence_file in evidence_files:
            # Create report item to store outputs
            results[evidence_file] = AnonymizationReportItem()
            # Generate copy of input file if it does not already exist
            self.output_to_anonymized_file(Path(evidence_file.path), self.get_target_path(evidence_file))
            results[evidence_file] = results[evidence_file].dict()
        # TODO: set up proper results and reporting for anonymization process
        return {evidence_file_type: results}

    def process_data(self, content, section):
        """Process the file as a txt file, using regex patterns stored in the section to find values to anonymize.

        Args:
            content: the content to search through to anonymize.
            section: the anoynmization catalog for the given evidence set/file type.

        """
        regexes = section['regexes']
        for regex in regexes:
            for match_to_anonymize in re.finditer(regex, content, flags=re.IGNORECASE | re.MULTILINE):
                value_to_anonymize = match_to_anonymize.group('anonymize')
                self.anonymize_value(value_to_anonymize)

    def process_csv_file(self, evidence_file, section):
        """Process the file as a csv file, using columns names from section to find values to anonymize.

        Args:
            evidence_file: EvidenceFile pointing to the CSV file to anonymize.
            section: the anoynmization catalog for the given evidence set/file type.

        """
        data = pandas.read_csv(
            evidence_file.path,
            na_values=[''],
            keep_default_na=False,
            na_filter=True,
            dtype=str,
        )
        for column_name, column in data.items():
            if column_name not in section['csv_column_names']:
                continue
            for value_to_anonymize in column.dropna().unique():
                self.anonymize_value(value_to_anonymize)

    def process_excel_file(self, evidence_file, section):
        """Process the file as an xlsx file, using columns names from section to find values to anonymize.

        Args:
            evidence_file: EvidenceFile pointing to the Excel file to anonymize.
            section: the anoynmization catalog for the given evidence set/file type.

        """
        with pandas.ExcelFile(evidence_file.path, engine='calamine') as excel_file:
            for sheet_name in excel_file.sheet_names:
                sheet_data = excel_file.parse(
                    na_values=[''],
                    keep_default_na=False,
                    na_filter=True,
                    dtype=str,
                    sheet_name=sheet_name,
                )
                for column_name, column in sheet_data.items():
                    if column_name not in section['xlsx_column_names']:
                        continue
                    for value_to_anonymize in column.dropna().unique():
                        self.anonymize_value(value_to_anonymize)

    def process_models(self, evidence_file, section):
        """Store the mapping fields on the anonymizer using the raw data model.

        Args:
            evidence_file: EvidenceFile which which to process related raw data.
            section: the anoynmization catalog for the given evidence set/file type.

        """
        # Process the match
        for model, fields in section['models'].items():
            # db get related field per model
            # store original + anonymized value in anonymizer instance
            path_to_model = paths.found_in_from(model)
            record_list = db.get_related_iter(evidence_file, path_to_model)
            values_to_anonymize = [
                getattr(record, field_to_anonymize) for record in record_list for field_to_anonymize in fields
            ]
            for value_to_anonymize in values_to_anonymize:
                self.anonymize_value(value_to_anonymize)

    def process_manual_input(self):
        """Store the mapping values on the anonymizer using the manual input catalog."""
        for value_to_anonymize in manual_value_inputs.MANUAL_VALUES:
            self.anonymize_value(value_to_anonymize)


def get_evidence_files_of_type(evidence_set_type, evidence_file_type):
    """Return evidence files of a given evidence file and evidence set type.

    Args:
        evidence_set_type: the type of the evidence set to return
        evidence_file_type: the type of the evidence file to return

    Returns:
        list: a list of all instances of the corresponding loaded evidence files

    """
    return db.filter(
        files.EvidenceFile,
        identified_evidence_set_type=evidence_set_type,
        identified_type=evidence_file_type,
        _loaded=True,
    )
