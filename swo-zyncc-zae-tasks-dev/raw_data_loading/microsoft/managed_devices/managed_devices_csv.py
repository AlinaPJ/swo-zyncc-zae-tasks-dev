# %% [markdown]
# # Microsoft Managed Devices report
#
# This task processes microsoft/managed_devices report from each
# evidence set.
#
# from raw_data_loading.utils import process_evidence_files

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_managed_devices_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'managed_devices')
    return {'microsoft_managed_devices_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
