# %%
import ipaddress
import logging
import math
import time
import traceback

from collections import Counter
from copy import deepcopy

import regex as re

from zae_data_models import xml_files

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.task_utils.utils import registered_lru_cache
from taskrunner.util import report_result

from inventory.bibliography import Bib
from raw_data_loading import xml_utils
from transformations import exceptions

logger = logging.getLogger('zae')


class Sentinel:
    """Named object used for checking/matching keys or values in lookup tables."""

    def __init__(self, name):
        """Create a named Sentinel.

        Args:
            name (str): case-sensitive name of the Sentinel

        """
        if not isinstance(name, str):
            raise ValueError('Provided name must be a string')
        self._sentinel_name = name

    def __or__(self, other):
        """This allows placing references to the right of an instance of Sentinel without changing its value.

        Example:
            VALID | [Bib.APACHE_HTTP_SERVER, Bib.BROADCOM_ADOPTS_OPENJDK_8u212]
            # Sentinel(name='VALID')
            VALID | [Bib.APACHE_HTTP_SERVER] == VALID
            # True

        """
        if not isinstance(other, list):
            raise TypeError('References must be a list of Bibs')

        elif any(not isinstance(item, Bib) for item in other):
            raise TypeError('All items in references must be Bibs')

        return self

    def __eq__(self, other):
        """Sentinels are equal if their name is the same."""
        return getattr(other, '_sentinel_name', False) == self._sentinel_name

    def __hash__(self):
        """Sentinels can be used in dictionaries, hash based on the name."""
        return hash(self._sentinel_name)

    def __repr__(self):
        return f'{self.__class__.__name__}(name={self._sentinel_name!r})'


#: This can match 'any value' in lookup tables, only to be used as one or more of the elements in a tuple key
ANY_VALUE = Sentinel('ANY_VALUE')
#: Use as value in a lookup table to indicate that a key can be expected but should not be transformed
IGNORED = Sentinel('IGNORED')
#: Use as value in a lookup table to indicate a key is fine and further processing of the raw data can continue,
#: but there is no relevant transformed/normalized data for this key
VALID = Sentinel('VALID')


def escape_keys(table):
    """Convert a lookup table to one fit for use as partial lookup table.

    Escape all keys in the lookup tables, i.e. `.` is escaped to match the literal `.` instead
    of any character.
    Also sort entries by the length of the keys, longest keys first to give them priority in
    being checked for a match first.

    """
    return {re.escape(found_version): table[found_version] for found_version in sorted(table, key=len, reverse=True)}


def find_valid_ip_reconstructions(value: str) -> list[str]:
    """Find all valid IPv4 addresses that can be reconstructed from a dot-stripped string.

    Uses backtracking to split the string into exactly 4 octets where each octet is
    between 0 and 255 with no leading zeros.

    Returns a list of 'A.B.C.D' strings. An empty list means no valid reconstruction exists.
    Multiple results indicate ambiguity.

    """
    try:
        results: list[str] = []

        def backtrack(start: int, parts: list[str]) -> None:
            remaining_parts = 4 - len(parts)
            remaining_chars = len(value) - start

            if remaining_parts == 0:
                if remaining_chars == 0:
                    results.append('.'.join(parts))
                return

            if remaining_chars < remaining_parts or remaining_chars > remaining_parts * 3:
                return

            for length in range(1, min(4, remaining_chars - remaining_parts + 2)):
                segment = value[start : start + length]
                if len(segment) > 1 and segment[0] == '0':
                    continue
                if int(segment) > 255:
                    continue
                parts.append(segment)
                backtrack(start + length, parts)
                parts.pop()

        backtrack(0, [])
    except Exception:
        return []
    else:
        return results


def process_raw_data(transformations):
    """Process RAW data according to a transformations catalog.

    The raw_data_model is one of the extracted raw data objects currently being transformed.

    If section has XPath 'code' instead of 'model_class' and 'filters' then raw_data_model will be
    XPathMatched object. In this case the data is then extracted from the evidence file using the
    XPath from the raw data model, then validated, transformed, and loaded into infrastructure.

    """
    # Ensure this variable exists to show its value in case of unhandled errors
    raw_data_model = None

    for section in transformations:
        start = time.perf_counter()

        section['impact'] = Impact.SUCCESS
        section['messages'] = set()

        try:
            logger.debug(f'[{section["name"]}] Processing starting')
            if 'model_class' in section:
                raw_data_models = db.filter_iter(section['model_class'], **section.get('filters', {}))
                is_xml = False
            elif 'code' in section:
                raw_data_models = db.filter_iter(xml_files.XpathMatched, code=section['code'])
                is_xml = True
            else:
                raise RuntimeError('Incorrectly configured transformation section')

            section['counts'] = {
                'total_extracted_objects': len(raw_data_models),
                'validation_error': 0,
                'ignorance_error': 0,
                'transformer_error': 0,
                'loader_error': 0,
                'transformed': 0,
            }

            if raw_data_models:
                with db.create_batch() as batch_db:
                    for raw_data_model in raw_data_models:
                        if is_xml:
                            root = xml_utils.get_root(raw_data_model.evidence_file_path)
                            matched_elements = xml_utils.perform_xpath(root, raw_data_model.xpath)
                        else:
                            # Fake an object to get an iteration of the loop for the raw_data_model
                            matched_elements = [None]

                        for matched_element in matched_elements:
                            # Validate fields on the matched row
                            validators = section.get('validators', {})
                            all_messages = set()
                            validation_errors = {}
                            try:
                                for field_name, validator in validators.items():
                                    try:
                                        # Run the validator for this field
                                        if is_xml:
                                            value = xml_utils.perform_xpath(matched_element, field_name)[0]
                                        else:
                                            value = getattr(raw_data_model, field_name)

                                        messages = validator(value, raw_data_model)
                                        # Collect messages from validator to add to section unless ignored
                                        if messages:
                                            all_messages.update(messages)
                                    except exceptions.ValidationError as validation_error:
                                        validation_errors[field_name] = validation_error
                                    except Exception as error:
                                        error.add_note(f"While validating field: '{field_name}'")
                                        raise error
                            except exceptions.IgnoranceError:
                                # This raw_data_model/matched_element can be ignored
                                section['counts']['ignorance_error'] += 1
                                continue

                            if all_messages:
                                section['messages'].update(all_messages)
                                section['impact'] = max(section['impact'], Impact.WARNING)

                            if validation_errors:
                                section['counts']['validation_error'] += 1
                                for field_name, validation_error in validation_errors.items():
                                    section['status'] = validation_error.code
                                    section['impact'] = max(section['impact'], validation_error.impact)
                                    section['messages'].add(
                                        f"Validation failed for field '{field_name}' with: {validation_error}",
                                    )
                                continue

                            # Transform the data
                            # Transformed data from a field is stored in data_by_field under the field name
                            # and also merged into the merged_data dictionary.
                            data_by_field = {}
                            merged_data = {}
                            transformers = section.get('transformers', {})
                            transformer_errors = {}
                            try:
                                for field_name, transformer in transformers.items():
                                    try:
                                        if is_xml:
                                            value = xml_utils.perform_xpath(matched_element, field_name)[0]
                                        else:
                                            value = getattr(raw_data_model, field_name)

                                        transformed_data = transformer(value, raw_data_model)
                                        if transformed_data == VALID:
                                            data_by_field[field_name] = VALID
                                        else:
                                            data_by_field[field_name] = deepcopy(transformed_data)
                                            if transformed_data.get('_reliability_per_field'):
                                                if not merged_data.get('_reliability_per_field'):
                                                    merged_data['_reliability_per_field'] = {}
                                                merged_data['_reliability_per_field'].update(
                                                    transformed_data.pop('_reliability_per_field'),
                                                )
                                            merged_data.update(transformed_data)
                                    except exceptions.TransformerError as transformer_error:
                                        transformer_errors[field_name] = transformer_error
                                    except Exception as error:
                                        error.add_note(f"While transforming field: '{field_name}'")
                                        raise error
                            except exceptions.IgnoranceError:
                                # This raw_data_model can be ignored
                                section['counts']['ignorance_error'] += 1
                                continue

                            if transformer_errors:
                                section['counts']['transformer_error'] += 1
                                for field_name, transformer_error in transformer_errors.items():
                                    section['status'] = transformer_error.code
                                    section['impact'] = max(section['impact'], transformer_error.impact)
                                    section['messages'].add(
                                        f"Transformation failed for field '{field_name}' with: {transformer_error}",
                                    )
                                continue

                            # Store the transformed data
                            # In case of a simple loader where all transformed values are used to
                            # populate an infrastructure model merged_data can be used to simply populate it.
                            # In cases where multiple infrastructure objects are created it may make more sense
                            # to get specific transformed fields from the data_by_field dictionary.
                            loader = section['loader']
                            try:
                                loader(merged_data, data_by_field, raw_data_model, db_handler=batch_db)

                            except exceptions.IgnoranceError:
                                # This raw_data_model can be ignored
                                section['counts']['ignorance_error'] += 1
                                continue
                            except exceptions.TransformationError as transformation_error:
                                section['counts']['loader_error'] += 1
                                section['status'] = transformation_error.code
                                section['impact'] = max(section['impact'], transformation_error.impact)
                                section['messages'].add(str(transformation_error))
                                continue

                            section['counts']['transformed'] += 1

                    # Unset this variable because its value is not relevant for unhandled errors after this
                    raw_data_model = None

                section['messages'] = sorted(section['messages'])
                section['runtime'] = math.ceil(time.perf_counter() - start)

                if 'status' not in section:
                    section['status'] = 'success'

            else:
                logger.debug(f'[{section["name"]}] No matches found.')
                section['status'] = exceptions.RawDataNotFoundError.code
                section['impact'] = max(section['impact'], exceptions.RawDataNotFoundError.impact)
                section['runtime'] = math.ceil(time.perf_counter() - start)
                section['messages'] = ['No data found for this section']

        except Exception as error:
            # Add some context to unhandled exceptions
            if raw_data_model:
                error.add_note(f"While processing raw data: '{raw_data_model._id}'")

            exception_message = '. '.join(line.removesuffix('\n') for line in traceback.format_exception_only(error))

            section['status'] = 'unhandled_error'
            section['impact'] = max(section['impact'], Impact.ERROR)
            section['runtime'] = math.ceil(time.perf_counter() - start)
            section['messages'] = [f'Unhandled error: {exception_message}']
            report_result(
                status=section['impact'],
                message=f"Unhandled error during section: '{section['name']}'",
                error=error,
            )

    scrub_transformations(transformations)

    return transformations


def scrub_transformations(sections):
    """Remove keys from sections which contain a function to keep it pickleable."""
    keys_to_scrub = ['validators', 'transformers', 'loader', 'comments']
    for section in sections:
        for key in keys_to_scrub:
            section.pop(key, None)


def make_hashable_reference_key(raw_data_model):
    """Make the reference key of raw_data_model usable as an argument of a cached function."""
    if raw_data_model._reference_key:
        return tuple(raw_data_model._reference_key.items())
    return None


def get_from_same_evidence_set(raw_data_model, model_class, **filters):
    """Get all or filtered objects of type model_class from same evidence set as raw_data_model."""
    return get_from_same_evidence_set_for_evidence_set_id(
        model_class,
        raw_data_model._evidence_set_id,
        make_hashable_reference_key(raw_data_model),
        **filters,
    )


@registered_lru_cache
def get_from_same_evidence_set_for_evidence_set_id(model_class, evidence_set_id, reference_key, **filters):
    """Get all or filtered objects of type model_class with given evidence set id and reference key."""
    if reference_key:
        reference_key = dict(reference_key)

    objects = db.filter(
        model_class,
        _evidence_set_id=evidence_set_id,
        _reference_key=reference_key,
        **filters,
    )

    return objects


def get_shared_values_in_same_evidence_set(raw_data_model, field):
    """Get the values of field found on more than one record of the same evidence set as raw_data_model."""
    return get_shared_values_for_evidence_set_id(
        raw_data_model.__class__,
        raw_data_model._evidence_set_id,
        make_hashable_reference_key(raw_data_model),
        field,
    )


@registered_lru_cache
def get_shared_values_for_evidence_set_id(model_class, evidence_set_id, reference_key, field):
    """Get the values of field found on more than one record with given evidence set id and reference key.

    Computed once per evidence set, so checking a record does not need a query per record.
    """
    objects = db.filter_iter(
        model_class,
        _evidence_set_id=evidence_set_id,
        _reference_key=dict(reference_key) if reference_key else None,
        **{f'{field}__ne': None},
    )
    value_counts = Counter(getattr(obj, field) for obj in objects)

    return frozenset(value for value, count in value_counts.items() if count > 1)


def report_failure(results):
    """Report task result based on transformation results.

    Args:
        results (list): List of transformation sections annotated with their results

    """
    section_status = [section['status'] for section in results]
    failure_count = sum(1 for section in results if section['impact'] is not Impact.SUCCESS)

    if failure_count and 'unhandled_error' not in section_status:
        try:
            failure_impact = max(section['impact'] for section in results)
        except ValueError as error:
            raise RuntimeError('Impact was not found, even though the errors exist.') from error

        if failure_impact is Impact.SUCCESS:
            raise ValueError('Impact of the error is "success", even though the errors exist.')
        report_result(
            count=failure_count,
            status=failure_impact,
            message=f'{failure_count} section(s) with errors/messages',
        )


def count_delimiters(value, delimiters):
    """Given a list or string of delimiters, return the sum of the count of each delimiter in value."""
    return sum(value.count(delimiter) for delimiter in set(delimiters))


def has_numeric_domain_suffix(value):
    """Check for names ending in a numeric dotted suffix, e.g. 'UBUNTU22.04' or 'cceadmin3.0'.

    These are not a name with a domain, the dot is part of the name. IP addresses do not match, including
    IPv6 literals in mixed notation such as '::ffff:192.0.2.1'.

    """
    if not value:
        return False

    try:
        ipaddress.ip_address(value)
    except ValueError:
        pass
    else:
        return False

    name, _, domain_name = value.partition('.')
    return any(x.isalpha() for x in name) and bool(domain_name) and not any(x.isalpha() for x in domain_name)


def split_host_name(value, numeric_suffix_as_name=False):
    """Split a host name into machine name and domain name ('' when there is none).

    With numeric_suffix_as_name, a numeric dotted suffix (e.g. 'UBUNTU22.04') stays part of the machine name.

    """
    if numeric_suffix_as_name and has_numeric_domain_suffix(value):
        return value, ''

    name, _, domain_name = value.partition('.')
    return name, domain_name


def zero(value):
    """Return zero."""
    return 0


def strip_trailing_hyphens_from_name(value):
    """Remove trailing hyphens from the machine name and from the end of the host name, e.g. 'host-.example.test-'."""
    name, dot, rest = value.rstrip('-').partition('.')
    return f'{name.rstrip("-")}{dot}{rest}'


IP_ADDRESS_SEPARATORS = re.compile(r'[,;\s]+')


def select_usable_ip_address(value):
    """Select the usable IP address from a value holding one or more addresses.

    Addresses may be separated by commas, semicolons or whitespace (e.g. IPv4 and IPv6).
    Loopback, link-local, unspecified and multicast addresses do not identify a machine and are skipped.
    The first IPv4 address is preferred; otherwise the first IPv6 address is used. Returns None if there is none.

    """
    candidates = []
    for part in IP_ADDRESS_SEPARATORS.split((value or '').strip()):
        try:
            address = ipaddress.ip_address(part.partition('%')[0])
        except ValueError:
            continue
        if not (address.is_loopback or address.is_link_local or address.is_unspecified or address.is_multicast):
            candidates.append(address)

    return next((address for address in candidates if address.version == 4), next(iter(candidates), None))


def append_domain_name(value, raw_data_model, domain_field):
    """Append the record's domain to a bare machine name; hyphenated IP addresses are left as they are."""
    domain = getattr(raw_data_model, domain_field, None)
    if domain and '.' in domain and '.' not in value and not re.fullmatch(r'\d+-\d+-\d+-\d+-*', value):
        return f'{value}.{domain}'
    return value
