# %% [markdown]
# # EBS UsernameMapping table
#
# This task processes ebs/username_mapping.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_username_mapping_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'username_mapping')
    return {'ebs_username_mapping_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
