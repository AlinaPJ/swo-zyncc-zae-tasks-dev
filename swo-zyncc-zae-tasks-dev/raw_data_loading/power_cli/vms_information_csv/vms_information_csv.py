# %% [markdown]
# # Process VMs Information CSV
#
# This task processes VMs-Information csv files from each
# evidence set using the vms_information_csv catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['power_cli_vms_information_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('power_cli', 'vms_information_csv')
    return {'power_cli_vms_information_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
