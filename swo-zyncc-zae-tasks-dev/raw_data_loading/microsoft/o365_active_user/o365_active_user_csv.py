# %% [markdown]
# # Microsoft O365 Active User report
#
# This task processes microsoft/o365_active_user report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_o365_active_user_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'o365_active_user')
    return {'microsoft_o365_active_user_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
