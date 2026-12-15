# %% [markdown]
# # Process OEM Mapping XLSX
#
# This task processes oem_mapping xlsx files from each
# evidence set using the oem_mapping catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['provided_oem_mapping_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('provided', 'oem_mapping')
    return {'provided_oem_mapping_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
