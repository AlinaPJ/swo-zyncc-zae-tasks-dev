# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['rv_tools_v_multi_path_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('rv_tools', 'v_multi_path')
    return {'rv_tools_v_multi_path_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
