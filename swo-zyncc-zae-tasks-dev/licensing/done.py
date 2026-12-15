# %% [markdown]
# # Done
#
# Done with this stage

# %%
from datetime import UTC, datetime

from taskrunner.util import report_result

# %%
INPUT = ['consumptions']
OUTPUT = ['licensing_done']


# %%
def run(*args):
    end = datetime.now(UTC).isoformat(' ', 'seconds')

    report_result(message=end)

    return {'licensing_done': True}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
