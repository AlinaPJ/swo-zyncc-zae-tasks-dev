# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['lansweeper_all_physical_servers_metadata']


# %%
def run(*args):
    results = process_evidence_files('lansweeper', 'all_physical_servers')
    return {'lansweeper_all_physical_servers_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
