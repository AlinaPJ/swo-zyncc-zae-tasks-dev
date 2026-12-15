# %% [markdown]
# # EBS WfUserRoleAssignments table
#
# This task processes ebs/wf_user_role_assignments.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_wf_user_role_assignments_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'wf_user_role_assignments')
    return {'ebs_wf_user_role_assignments_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
