# %% [markdown]
# # Ghostbust infrastructure models
#
# This task consolidates ghosts with other infrastructure using filters and grouping rules,
# thereby combining objects which refer to the same thing.

# %%
import copy

from taskrunner.graphdb import IgnoredMode

from consolidation.ghostbusters import CONSOLIDATIONS
from consolidation.utils import process_consolidation, report_failure

# %%
INPUT = ['consolidation_prepared']
OUTPUT = ['ghostbusting_metadata']


# %%
def bust_ghosts():
    catalog = copy.deepcopy(CONSOLIDATIONS)
    results = process_consolidation(
        catalog,
        allow_conflicting_machine_types=True,
        ignored_mode=IgnoredMode.INCLUDE_ALL,
    )

    return results


# %%
def run(*args):
    results = bust_ghosts()
    report_failure(results)

    return {'ghostbusting_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
