# %% [markdown]
# # EBS OeOrderHeadersAll table
#
# This task processes ebs/oe_order_headers_all.csv files from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ebs_oe_order_headers_all_metadata']


# %%
def run(*args):
    results = process_evidence_files('ebs', 'oe_order_headers_all')
    return {'ebs_oe_order_headers_all_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
