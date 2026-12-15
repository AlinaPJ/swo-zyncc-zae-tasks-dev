# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['zyncc_workflow_zyncc_metadata_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('zyncc_workflow', 'zyncc_metadata')
    return {'zyncc_workflow_zyncc_metadata_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
