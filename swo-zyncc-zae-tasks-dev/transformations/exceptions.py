# %%
from taskrunner.task_utils.impacts import Impact


class TransformationError(Exception):
    code = 'transformation'
    impact = Impact.ERROR


class RawDataNotFoundError(TransformationError):
    code = 'raw_data_not_found'
    impact = Impact.SUCCESS


class ValidationError(TransformationError):
    code = 'validation'


class TransformerError(TransformationError):
    code = 'transformer'


class IgnoranceError(TransformationError):
    code = 'ignorance'


class LoaderError(TransformationError):
    code = 'loader'
