# %% [markdown]
# # Microsoft PowerBI Audit report
#
# This task processes microsoft/powerbi_audit report from each
# evidence set.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['microsoft_audit_file_metadata']


# %%
def run(*args):
    results = process_evidence_files('microsoft', 'audit_file')
    return {'microsoft_audit_file_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
