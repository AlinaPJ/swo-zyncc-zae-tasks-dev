# %% [markdown]
# # Process dba_feature CSV
#
# This task processes dba_feature csv files from
# each evidence set using the dba_feature_usage_statistics catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['review_lite_dba_feature_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('review_lite', 'dba_feature')
    return {'review_lite_dba_feature_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
