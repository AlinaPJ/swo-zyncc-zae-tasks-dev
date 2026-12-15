# %% [markdown]
# # EBS IcxSessions table
#
# This task processes ebs/icx_sessions.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_icx_sessions_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'icx_sessions')
    return {'ebs_icx_sessions_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
