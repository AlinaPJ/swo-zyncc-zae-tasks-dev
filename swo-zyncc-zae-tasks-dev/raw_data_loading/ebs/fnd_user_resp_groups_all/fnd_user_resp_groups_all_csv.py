# %% [markdown]
# # EBS FndUserRespGroupsAll table
#
# This task processes ebs/fnd_user_resp_groups_all.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_fnd_user_resp_groups_all_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'fnd_user_resp_groups_all')
    return {'ebs_fnd_user_resp_groups_all_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
