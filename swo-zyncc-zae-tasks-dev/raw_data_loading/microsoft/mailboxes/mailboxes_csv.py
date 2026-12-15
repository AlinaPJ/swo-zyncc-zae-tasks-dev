# %% [markdown]
# # Microsoft Mailboxes report
#
# This task processes microsoft/mailboxes report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_mailboxes_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'mailboxes')
    return {'microsoft_mailboxes_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
