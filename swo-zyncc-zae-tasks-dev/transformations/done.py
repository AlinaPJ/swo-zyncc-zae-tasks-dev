# %% [markdown]
# # Done
#
# Done with this stage

# %%
from datetime import UTC, datetime

from taskrunner.util import report_result

# %%
INPUT = ['add_business_unit_tags']
OUTPUT = ['transformations_done']


# %%
def run(*args):
    end = datetime.now(UTC).isoformat(' ', 'seconds')

    report_result(message=end)

    return {'transformations_done': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
