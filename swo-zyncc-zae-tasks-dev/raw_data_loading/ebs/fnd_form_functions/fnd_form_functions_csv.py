# %% [markdown]
# # EBS FndFormFunctions table
#
# This task processes ebs/fnd_form_functions.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_fnd_form_functions_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'fnd_form_functions')
    return {'ebs_fnd_form_functions_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
