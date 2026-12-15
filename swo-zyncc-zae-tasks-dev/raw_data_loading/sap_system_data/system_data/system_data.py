# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['sap_system_data_system_data_metadata']


# %%
def run(*args):
    results = process_evidence_files('sap_system_data', 'system_data')
    return {'sap_system_data_system_data_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
