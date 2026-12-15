# %% [markdown]
# # Transform Azure Exports RAW data
#
# This task transforms Azure export data (SQL PaaS, SQL VMs, Windows Server VMs)
# and computes Azure Hybrid Benefit (AHB) metrics.

# %%
import copy

from transformations.azure_exports.catalog import TRANSFORMATIONS
from transformations.utils import process_raw_data, report_failure

# %%
INPUT = ['transformations_cleared']
OUTPUT = ['azure_exports_metadata']


# %%
def run(*args):
    results = process_raw_data(copy.deepcopy(TRANSFORMATIONS))
    report_failure(results)

    return {'azure_exports_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
