# %% [markdown]
# # Microsoft License Assignment Dates report
#
# This task processes microsoft/license_assignment_dates report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_license_assignment_dates_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'license_assignment_dates')
    return {'microsoft_license_assignment_dates_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
