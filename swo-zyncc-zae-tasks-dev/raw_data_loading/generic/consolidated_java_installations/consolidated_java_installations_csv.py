# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['generic_consolidated_java_installations_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('generic', 'consolidated_java_installations')
    return {'generic_consolidated_java_installations_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
