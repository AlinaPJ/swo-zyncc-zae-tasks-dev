# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['generic_last_logon_computer_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('generic', 'last_logon_computer')
    return {'generic_last_logon_computer_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
