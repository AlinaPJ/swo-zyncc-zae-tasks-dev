# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['azure_exports_sql_paas_metadata']


# %%
def run(*args):
    results = process_evidence_files('azure_exports', 'sql_paas')
    return {'azure_exports_sql_paas_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
