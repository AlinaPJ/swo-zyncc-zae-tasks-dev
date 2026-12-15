# %% [markdown]
# # Peoplesoft RoleDefn table
#
# This task processes peoplesoft/psroledefn.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['peoplesoft_psroledefn_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('peoplesoft', 'psroledefn')
    return {'peoplesoft_psroledefn_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
