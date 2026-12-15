# %% [markdown]
# Process dba_users CSV files from oracle_lms

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['oracle_lms_dba_users_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('oracle_lms', 'dba_users')
    return {'oracle_lms_dba_users_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
