# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['lansweeper_all_software_metadata']


# %%
def run(*args):
    results = process_evidence_files('lansweeper', 'all_software')
    return {'lansweeper_all_software_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
