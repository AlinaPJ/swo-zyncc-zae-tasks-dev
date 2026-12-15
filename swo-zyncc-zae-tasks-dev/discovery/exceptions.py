# %%
from taskrunner.task_utils.impacts import Impact


class ProcessingError(Exception):
    code = 'processing_error'
    impact = Impact.ERROR
