# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['azure_exports_windows_srv_vms_metadata']


# %%
def run(*args):
    results = process_evidence_files('azure_exports', 'windows_srv_vms')
    return {'azure_exports_windows_srv_vms_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
