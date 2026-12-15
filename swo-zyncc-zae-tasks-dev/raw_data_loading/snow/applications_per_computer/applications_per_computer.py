# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['snow_applications_per_computer_metadata']


# %%
def run(*args):
    results = process_evidence_files('snow', 'applications_per_computer')
    results |= process_evidence_files('snow', 'applications_per_computer_xlsx')
    return {'snow_applications_per_computer_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
