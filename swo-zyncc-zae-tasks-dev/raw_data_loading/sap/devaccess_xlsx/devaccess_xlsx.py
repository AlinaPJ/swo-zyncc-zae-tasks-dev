# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['sap_devaccess_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('sap', 'devaccess_xlsx')
    return {'sap_devaccess_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
