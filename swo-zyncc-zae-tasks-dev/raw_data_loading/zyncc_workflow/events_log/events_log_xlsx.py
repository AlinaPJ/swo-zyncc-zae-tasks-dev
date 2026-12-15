# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['zyncc_workflow_events_log_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('zyncc_workflow', 'events_log')
    return {'zyncc_workflow_events_log_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
