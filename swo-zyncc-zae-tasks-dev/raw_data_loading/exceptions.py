# %%
from taskrunner.task_utils.impacts import Impact


class ProcessingError(Exception):
    code = 'processing_error'
    impact = Impact.ERROR


class ColumnNumberMismatchError(ProcessingError):
    code = 'column_number_mismatch'


class DuplicateColumnsInMappedDataError(ProcessingError):
    code = 'duplicate_columns_in_mapped_data'


class DuplicateColumnsInDataError(ProcessingError):
    code = 'duplicate_columns_in_data'


class InvalidSyntaxError(ProcessingError):
    code = 'invalid_syntax'


class MappingKeyNotFoundError(ProcessingError):
    code = 'mapping_key_not_found'


class MandatoryColumnsMissingError(ProcessingError):
    code = 'mandatory_columns_missing'


class SectionNotFoundError(ProcessingError):
    code = 'section_not_found'


class OptionalSectionNotFoundError(SectionNotFoundError):
    impact = Impact.WARNING


class SubsectionsValidationError(ProcessingError):
    code = 'subsections_invalid'


class UnknownOutputError(ProcessingError):
    code = 'unknown_output'


class VersionConflictError(ProcessingError):
    code = 'version_conflict'


class InvalidInputDataError(ProcessingError):
    code = 'invalid_input_data'
