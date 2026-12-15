# %% [markdown]
# # Process Info TXT
#
# This task processes info txt files from each
# evidence set using the info catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['middleware_info_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('middleware', 'info')
    return {'middleware_info_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
