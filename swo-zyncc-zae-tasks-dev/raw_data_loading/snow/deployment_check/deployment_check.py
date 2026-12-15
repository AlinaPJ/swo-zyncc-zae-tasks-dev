# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['snow_deployment_check_metadata']


# %%
def run(*args):
    results = process_evidence_files('snow', 'deployment_check')
    return {'snow_deployment_check_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
