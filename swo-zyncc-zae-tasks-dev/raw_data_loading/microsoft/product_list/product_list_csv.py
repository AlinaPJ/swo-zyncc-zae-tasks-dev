# %% [markdown]
# # Microsoft Product List report
#
# This task processes microsoft/product_list report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_product_list_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'product_list')
    return {'microsoft_product_list_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
