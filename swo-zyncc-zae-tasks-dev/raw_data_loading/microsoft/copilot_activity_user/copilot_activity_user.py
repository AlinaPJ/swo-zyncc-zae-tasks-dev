# %% [markdown]
# # Microsoft Copilot Activity User report
#
# This task processes microsoft/copilot_activity_user report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_copilot_activity_user_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'copilot_activity_user')
    return {'microsoft_copilot_activity_user_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
