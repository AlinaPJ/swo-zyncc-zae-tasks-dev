# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['lansweeper_logged_on_users_per_device_metadata']


# %%
def run(*args):
    results = process_evidence_files('lansweeper', 'logged_on_users_per_device')
    return {'lansweeper_logged_on_users_per_device_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
