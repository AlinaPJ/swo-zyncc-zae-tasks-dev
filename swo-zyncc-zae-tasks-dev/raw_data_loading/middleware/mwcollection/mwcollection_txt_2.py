# %% [markdown]
# # Process mwCollection TXT
#
# This task processes mwCollection txt files from each
# evidence set using the mwcollection catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['middleware_mwcollection_txt_2_metadata']


# %%
def run(*args):
    results = process_evidence_files('middleware', 'mwcollection', slice(2, None, 4))
    return {'middleware_mwcollection_txt_2_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
