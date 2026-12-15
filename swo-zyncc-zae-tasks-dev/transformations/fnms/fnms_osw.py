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

from transformations.fnms.catalog import OSW_TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['fnms_osw_metadata']


# %%
def run(*args):
    if decision_state('transformations_fnms_osw'):
        results = process_raw_data(copy.deepcopy(OSW_TRANSFORMATIONS))
        report_failure(results)
    else:
        results = []
        report_result(
            status=Impact.ERROR,
            message=(
                "Decision 'Transformations: FNMS OSW' is not active, OSW transformations are disabled. "
                'Activate the decision to enable OSW transformations.'
            ),
        )

    return {'fnms_osw_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
