# %% [markdown]
# # Process FNMS Reports Cloud Service Provider CSV
#
# This task processes fnms\_reports csv files from each
# evidence set using the fnms\_reports catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['fnms_reports_cloud_service_provider_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('fnms_reports', 'cloud_service_provider')
    return {'fnms_reports_cloud_service_provider_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
