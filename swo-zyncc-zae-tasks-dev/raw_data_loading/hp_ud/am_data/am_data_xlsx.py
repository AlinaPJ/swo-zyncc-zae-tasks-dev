# %% [markdown]
# # Process AM Data XLSX
#
# This task processes am_data xlsx files from each
# evidence set using the am_data catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['hp_ud_am_data_metadata']


# %%
def run(*args):
    results = process_evidence_files('hp_ud', 'am_data')
    return {'hp_ud_am_data_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
