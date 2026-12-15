# %% [markdown]
# # Process Segments CSV
#
# This task processes segments csv files from
# each evidence set using the segments catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['review_lite_segments_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('review_lite', 'segments')
    return {'review_lite_segments_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
