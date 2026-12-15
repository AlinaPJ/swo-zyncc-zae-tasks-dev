# %%
from taskrunner.task_utils.impacts import Impact


class ConsolidationError(Exception):
    code = 'consolidation'
    impact = Impact.ERROR


class SubsectionsError(ConsolidationError):
    code = 'subsections'
