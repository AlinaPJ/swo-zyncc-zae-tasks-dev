# %% [markdown]
# # Transform RAW data to infrastructure
#
# This task transforms data from RAW data models into
# infrastructure using extraction, validation, transformation, and loading.

# %%
import copy

from transformations.provided.hardware_infrastructure.catalog import HARDWARE_TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['provided_hardware_infrastructure_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(HARDWARE_TRANSFORMATIONS))
    report_failure(results)

    return {'provided_hardware_infrastructure_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
