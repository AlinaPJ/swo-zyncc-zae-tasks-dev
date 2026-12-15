# %% [markdown]
# # Transform RAW data to SAP infrastructure
#
# This task transforms data from RAW data models into
# SAP infrastructure using extraction, validation, transformation, and loading.

# %%
import copy

from transformations.sap.catalog import TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['sap_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'sap_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
