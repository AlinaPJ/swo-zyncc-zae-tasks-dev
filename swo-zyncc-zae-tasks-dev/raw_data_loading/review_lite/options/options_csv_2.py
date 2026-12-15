# %% [markdown]
# # Process Options CSV
#
# This task processes options csv files from each
# evidence set using the options catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['review_lite_options_csv_2_metadata']


# %%
def run(*args):
    results = process_evidence_files('review_lite', 'options', slice(2, None, 4))
    return {'review_lite_options_csv_2_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
