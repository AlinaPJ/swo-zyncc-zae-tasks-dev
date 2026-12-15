# %% [markdown]
# # Microsoft Azure AD Users Last Login report
#
# This task processes microsoft/azure_ad_users_last_login report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_entra_id_users_last_login_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'entra_id_users_last_login')
    return {'microsoft_entra_id_users_last_login_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
