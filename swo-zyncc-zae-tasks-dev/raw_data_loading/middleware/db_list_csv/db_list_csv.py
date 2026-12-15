# %% [markdown]
# Process db_list CSV files from middleware

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['middleware_db_list_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('middleware', 'db_list_csv')
    return {'middleware_db_list_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
