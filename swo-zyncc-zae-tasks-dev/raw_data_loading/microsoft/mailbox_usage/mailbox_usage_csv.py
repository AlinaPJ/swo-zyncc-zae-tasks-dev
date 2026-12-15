# %% [markdown]
# # Microsoft Mailbox Usage report
#
# This task processes microsoft/mailbox_usage report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_mailbox_usage_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'mailbox_usage')
    return {'microsoft_mailbox_usage_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
