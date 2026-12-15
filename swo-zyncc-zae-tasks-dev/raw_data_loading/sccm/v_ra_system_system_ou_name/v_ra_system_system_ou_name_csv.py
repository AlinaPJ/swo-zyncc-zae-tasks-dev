# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['sccm_v_ra_system_system_ou_name_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('sccm', 'v_ra_system_system_ou_name')
    return {'sccm_v_ra_system_system_ou_name_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
