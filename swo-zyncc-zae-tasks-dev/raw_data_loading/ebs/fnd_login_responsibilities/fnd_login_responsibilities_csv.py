# %% [markdown]
# # EBS FndLoginResponsibilities table
#
# This task processes ebs/fnd_login_responsibilities.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_fnd_login_responsibilities_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'fnd_login_responsibilities')
    return {'ebs_fnd_login_responsibilities_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
