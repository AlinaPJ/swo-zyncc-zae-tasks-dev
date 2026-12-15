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

from transformations.oracle_db.catalog import FEATURES_TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['oracle_db_features_metadata']


# %%
def run(*args):
    if decision_state('transformations_features'):
        results = process_raw_data(copy.deepcopy(FEATURES_TRANSFORMATIONS))
        report_failure(results)
    else:
        results = []
        report_result(
            status=Impact.ERROR,
            message=(
                "Decision 'Transformations: Database features' is not active, feature transformations are disabled. "
                'Activate the decision to enable feature transformations.'
            ),
        )

    return {'oracle_db_features_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
