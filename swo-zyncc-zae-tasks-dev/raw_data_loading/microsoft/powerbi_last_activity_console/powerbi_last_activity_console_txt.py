# %% [markdown]
# # Microsoft PowerBI Last Activity Console report
#
# This task processes microsoft/powerbi_last_activity_console report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_powerbi_last_activity_console_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'powerbi_last_activity_console')
    return {'microsoft_powerbi_last_activity_console_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
