# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['snow_applications_per_user_metadata']


# %%
def run(*args):
    results = process_evidence_files('snow', 'applications_per_user')
    return {'snow_applications_per_user_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
