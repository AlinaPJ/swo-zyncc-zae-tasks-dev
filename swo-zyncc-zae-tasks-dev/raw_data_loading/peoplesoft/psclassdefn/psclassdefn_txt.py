# %% [markdown]
# # Peoplesoft ClassDefn table
#
# This task processes peoplesoft/psclassdefn.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['peoplesoft_psclassdefn_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('peoplesoft', 'psclassdefn')
    return {'peoplesoft_psclassdefn_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
