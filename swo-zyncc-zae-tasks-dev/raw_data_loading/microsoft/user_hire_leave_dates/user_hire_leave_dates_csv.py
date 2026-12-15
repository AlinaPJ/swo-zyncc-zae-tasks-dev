# %% [markdown]
# # Microsoft User Hire Leave Dates report
#
# This task processes microsoft/user_hire_leave_dates report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_user_hire_leave_dates_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'user_hire_leave_dates')
    return {'microsoft_user_hire_leave_dates_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
