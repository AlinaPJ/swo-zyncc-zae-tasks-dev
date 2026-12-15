# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['generic_sccm_data_layer_all_computers_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('generic', 'sccm_data_layer_all_computers')
    return {'generic_sccm_data_layer_all_computers_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
