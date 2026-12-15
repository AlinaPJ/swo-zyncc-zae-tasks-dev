# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['middleware_startup_properties_metadata']


# %%
def run(*args):
    results = process_evidence_files('middleware', 'startup_properties')
    return {'middleware_startup_properties_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
