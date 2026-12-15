# %% [markdown]
# # Transform RAW data to infrastructure
#
# This task transforms data from RAW data models into
# infrastructure using extraction, validation, transformation, and loading.

# %%
import copy

from taskrunner.task_utils.decision_state import decision_state
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from transformations.utils import process_raw_data, report_failure
from transformations.windows.catalog import PROCESSES_TRANSFORMATIONS

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['windows_processes_metadata']


# %%
def run(*args):
    if decision_state('transformations_processes'):
        results = process_raw_data(copy.deepcopy(PROCESSES_TRANSFORMATIONS))
        report_failure(results)
    else:
        results = []
        report_result(
            status=Impact.ERROR,
            message=(
                "Decision 'Transformations: Running processes' is not active, process transformations are disabled. "
                'Activate the decision to enable process transformations.'
            ),
        )

    return {'windows_processes_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
