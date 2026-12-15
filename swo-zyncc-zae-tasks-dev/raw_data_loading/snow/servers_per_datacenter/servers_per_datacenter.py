# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['snow_servers_per_datacenter_metadata']


# %%
def run(*args):
    results = process_evidence_files('snow', 'servers_per_datacenter')
    results |= process_evidence_files('snow', 'servers_per_datacenter_xlsx')
    return {'snow_servers_per_datacenter_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
