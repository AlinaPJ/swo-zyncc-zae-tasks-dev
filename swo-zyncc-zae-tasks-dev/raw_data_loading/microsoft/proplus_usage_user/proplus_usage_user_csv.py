# %% [markdown]
# # Microsoft ProPlus Usage User report
#
# This task processes microsoft/proplus_usage_user report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_proplus_usage_user_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'proplus_usage_user')
    return {'microsoft_proplus_usage_user_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
