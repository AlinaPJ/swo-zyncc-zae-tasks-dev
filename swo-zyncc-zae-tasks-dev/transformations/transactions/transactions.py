# %% [markdown]
# # Transform RAW data to entitlements
#
# This task transforms data from RAW data models into
# entitlements using extraction, validation, transformation, and loading.

# %%
import copy

from transformations.transactions.catalog import TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['entitlements_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'entitlements_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
