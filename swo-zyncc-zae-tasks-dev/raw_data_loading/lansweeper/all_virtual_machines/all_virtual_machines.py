# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['lansweeper_all_virtual_machines_metadata']


# %%
def run(*args):
    results = process_evidence_files('lansweeper', 'all_virtual_machines')
    return {'lansweeper_all_virtual_machines_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
