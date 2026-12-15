# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['generic_dl_ad_info_assets_csv_metadata']


# %%
def run(*args):
    results = process_evidence_files('generic', 'dl_ad_info_assets')
    return {'generic_dl_ad_info_assets_csv_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
