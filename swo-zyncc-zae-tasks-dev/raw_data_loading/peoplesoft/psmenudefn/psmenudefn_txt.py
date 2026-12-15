# %% [markdown]
# # Peoplesoft MenuDefn table
#
# This task processes peoplesoft/psmenudefn.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['peoplesoft_psmenudefn_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('peoplesoft', 'psmenudefn')
    return {'peoplesoft_psmenudefn_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
