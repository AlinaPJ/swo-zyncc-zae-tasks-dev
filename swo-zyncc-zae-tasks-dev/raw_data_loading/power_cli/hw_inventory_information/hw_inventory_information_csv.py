# %% [markdown]
# # Process HW Inventory Information CSV
#
# This task processes HW-Inventory-Information csv files from each
# evidence set using the hw_inventory_information catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['power_cli_hw_inventory_information_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('power_cli', 'hw_inventory_information')
    return {'power_cli_hw_inventory_information_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
