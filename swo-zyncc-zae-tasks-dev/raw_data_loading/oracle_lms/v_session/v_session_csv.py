# %% [markdown]
# Process v_session CSV files from oracle_lms

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['oracle_lms_v_session_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('oracle_lms', 'v_session')
    return {'oracle_lms_v_session_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
