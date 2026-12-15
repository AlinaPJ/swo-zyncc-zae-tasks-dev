# %% [markdown]
# # EBS WFLocalUserRoles table
#
# This task processes ebs/wf_local_user_roles.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_wf_local_user_roles_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'wf_local_user_roles')
    return {'ebs_wf_local_user_roles_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
