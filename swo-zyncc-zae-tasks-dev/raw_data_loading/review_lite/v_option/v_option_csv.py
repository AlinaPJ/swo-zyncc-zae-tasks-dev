# %% [markdown]
# # Process v_option CSV
#
# This task processes v_option csv files from each
# evidence set using the v_option catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['review_lite_v_option_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('review_lite', 'v_option')
    return {'review_lite_v_option_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
