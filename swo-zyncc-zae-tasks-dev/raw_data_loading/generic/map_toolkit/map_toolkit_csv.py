# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['generic_map_toolkit_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('generic', 'map_toolkit')
    return {'generic_map_toolkit_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
