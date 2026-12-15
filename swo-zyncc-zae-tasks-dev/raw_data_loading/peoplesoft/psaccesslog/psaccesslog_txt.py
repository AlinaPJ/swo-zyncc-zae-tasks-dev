# %% [markdown]
# # Peoplesoft AccessLog table
#
# This task processes peoplesoft/psaccesslog.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['peoplesoft_psaccesslog_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('peoplesoft', 'psaccesslog')
    return {'peoplesoft_psaccesslog_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
