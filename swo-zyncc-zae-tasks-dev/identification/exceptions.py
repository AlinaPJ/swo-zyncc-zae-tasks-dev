# %%
from taskrunner.task_utils.impacts import Impact


class IdentificationError(Exception):
    code = 'identification'
    impact = Impact.ERROR


class ValidationError(IdentificationError):
    code = 'validation'
