# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['snow_microsoft_sql_server_hardware_comparison_metadata']


# %%
def run(*args):
    results = process_evidence_files('snow', 'microsoft_sql_server_hardware_comparison')
    results |= process_evidence_files('snow', 'microsoft_sql_server_hardware_comparison_xlsx')
    return {'snow_microsoft_sql_server_hardware_comparison_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
