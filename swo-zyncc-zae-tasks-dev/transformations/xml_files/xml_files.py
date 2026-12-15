# %% [markdown]
# # Transform RAW data to infrastructure
#
# This task transforms data from XML files into
# infrastructure using extraction, validation, transformation, and loading.

# %%
import copy

from transformations.utils import process_raw_data, report_failure
from transformations.xml_files.catalog import TRANSFORMATIONS

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['xml_files_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'xml_files_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
