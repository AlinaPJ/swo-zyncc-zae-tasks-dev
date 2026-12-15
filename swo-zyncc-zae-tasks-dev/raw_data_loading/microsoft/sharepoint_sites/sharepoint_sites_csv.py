# %% [markdown]
# # Microsoft SharePoint Sites report
#
# This task processes microsoft/sharepoint_sites report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_sharepoint_sites_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'sharepoint_sites')
    return {'microsoft_sharepoint_sites_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
