# %% [markdown]
# # Process Summary CSV
#
# This task processes summary csv files from each
# evidence set using the summary catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['review_lite_summary_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('review_lite', 'summary')
    return {'review_lite_summary_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
