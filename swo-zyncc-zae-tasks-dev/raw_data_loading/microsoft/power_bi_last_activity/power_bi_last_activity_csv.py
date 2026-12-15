# %% [markdown]
# # Microsoft PowerBI Last Activity report
#
# This task processes microsoft/power_bi_last_activity report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_power_bi_last_activity_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'power_bi_last_activity')
    return {'microsoft_power_bi_last_activity_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
