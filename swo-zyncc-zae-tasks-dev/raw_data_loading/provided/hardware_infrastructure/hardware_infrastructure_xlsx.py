# %% [markdown]
# # Process Hardware Infrastructure XLSX
#
# This task processes hardware_infrastructure xlsx files from each
# evidence set using the tdv catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['provided_hardware_infrastructure_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('provided', 'hardware_infrastructure')
    return {'provided_hardware_infrastructure_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
