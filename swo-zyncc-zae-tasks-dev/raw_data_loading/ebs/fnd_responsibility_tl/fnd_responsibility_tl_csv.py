# %% [markdown]
# # EBS FndResponsibility table
#
# This task processes ebs/fnd_responsibility_tl.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_fnd_responsibility_tl_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'fnd_responsibility_tl')
    return {'ebs_fnd_responsibility_tl_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
