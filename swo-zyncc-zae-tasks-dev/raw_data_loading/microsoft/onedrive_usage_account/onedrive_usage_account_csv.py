# %% [markdown]
# # Microsoft Onedrive Usage Account report
#
# This task processes microsoft/onedrive_usage_account report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_onedrive_usage_account_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'onedrive_usage_account')
    return {'microsoft_onedrive_usage_account_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
