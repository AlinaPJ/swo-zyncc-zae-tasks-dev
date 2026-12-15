# %%
from taskrunner.task_utils.impacts import Impact


class LicensingError(Exception):
    code = 'licensing'
    impact = Impact.WARNING


class CardinalityError(LicensingError):
    code = 'cardinality_not_enforced'
    impact = Impact.ERROR

    def __init__(self, object_id, path_to_object=None, filters=None):
        self.object_id = object_id
        self.path_to_object = path_to_object
        self.filters = filters
        message = f'{object_id} with {path_to_object} returned multiple objects. Cardinality rule is not enforced.'
        if filters:
            message += f' with filters {self.filters}'
        super().__init__(message)

    def __reduce__(self):
        return (self.__class__, (self.object_id, self.path_to_object, self.filters))


class MissingDataError(LicensingError):
    code = 'missing_data'

    def __init__(self, object_id, field_name=None, default_value=None, conflict=False, raised=False, floating=False):
        self.object_id = object_id
        self.field_name = field_name
        self.default_value = default_value
        self.conflict = conflict
        self.raised = raised
        self.floating = floating

        if not floating:
            message = f'{field_name} field is missing in {object_id}.'
        else:
            message = f'{object_id} is floating machine, therefore {field_name} field for relevant model is missing.'

        if conflict:
            message += ' The field is missing due to unresolved conflict.'

        if raised or default_value is None:
            message += ' Metric is not calculated'
        else:
            message += f" Default value is '{default_value}'"
        super().__init__(message)

    def __reduce__(self):
        return (
            self.__class__,
            (self.object_id, self.field_name, self.default_value, self.conflict, self.raised, self.floating),
        )


class MissingLookupValueError(LicensingError):
    code = 'missing_lookup_value'

    def __init__(
        self,
        object_id,
        default_value=None,
        lookup_key=None,
        lookup_table=None,
        floating=False,
    ):
        self.object_id = object_id
        self.default_value = default_value
        self.lookup_key = lookup_key
        self.lookup_table = lookup_table
        self.floating = floating

        if not floating:
            message = f"For {object_id}, using {lookup_key} lookup key in {lookup_table} lookup table did not return any value. Default value is '{default_value}'"
        else:
            message = f"{object_id} is floating machine, therefore oracle core factor for relevant model is missing. Default value is '{default_value}'"
        super().__init__(message)

    def __reduce__(self):
        return (
            self.__class__,
            (
                self.object_id,
                self.default_value,
                self.lookup_key,
                self.lookup_table,
                self.floating,
            ),
        )


class MissingRelationError(LicensingError):
    code = 'missing_relation'

    def __init__(self, object_id, path_to_object, filters=None):
        self.object_id = object_id
        self.path_to_object = path_to_object
        self.filters = filters

        message = f'{object_id} is missing {path_to_object}'
        if self.filters:
            message += f' with filters {self.filters}'
        super().__init__(message)

    def __reduce__(self):
        return (self.__class__, (self.object_id, self.path_to_object, self.filters))


class PotentialError(LicensingError):
    code = 'potential'

    def __init__(self, object_id, message):
        self.object_id = object_id
        self.message = message

        message = f'Warning! {message}'
        super().__init__(message)

    def __reduce__(self):
        return (self.__class__, (self.object_id, self.message))


class InapplicableError(LicensingError):
    code = 'inapplicable'
    impact = Impact.SUCCESS

    def __init__(self, object_id, field_name=None, expected_value=None):
        self.object_id = object_id
        self.field_name = field_name
        self.expected_value = expected_value

        message = 'Metric inapplicable.'
        if expected_value:
            message += f' For {object_id} {field_name} must be {expected_value}'
        elif field_name and not expected_value:
            message += f' For {object_id} {field_name} is not populated'
        super().__init__(message)

    def __reduce__(self):
        return (self.__class__, (self.object_id, self.field_name, self.expected_value))


class SizeCalculationError(LicensingError):
    code = 'size_cannot_be_calculated'
