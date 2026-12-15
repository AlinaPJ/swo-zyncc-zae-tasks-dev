# %% [markdown]
# # Process FNMS Reports Apps and Devices CSV
#
# This task processes fnms\_reports csv files from each
# evidence set using the fnms\_reports catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['fnms_reports_apps_devices_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('fnms_reports', 'apps_devices')
    return {'fnms_reports_apps_devices_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
