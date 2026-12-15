# %% [markdown]
# # Microsoft Teams Direct Routing Calls report
#
# This task processes microsoft/teams_directrouting_calls report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_teams_directrouting_calls_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'teams_directrouting_calls')
    return {'microsoft_teams_directrouting_calls_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
