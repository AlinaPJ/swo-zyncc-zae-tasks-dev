# %% [markdown]
# # Transform RAW data to infrastructure
#
# This task transforms data from RAW data models into
# infrastructure using extraction, validation, transformation, and loading.

# %%
import copy

from transformations.utils import process_raw_data, report_failure
from transformations.vmw_pcli.catalog import TRANSFORMATIONS

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['vmw_pcli_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'vmw_pcli_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
