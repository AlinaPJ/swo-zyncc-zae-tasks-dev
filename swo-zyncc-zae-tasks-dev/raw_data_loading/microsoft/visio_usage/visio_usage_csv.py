# %% [markdown]
# # Microsoft Visio Usage report
#
# This task processes microsoft/visio_usage report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_visio_usage_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'visio_usage')
    return {'microsoft_visio_usage_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
