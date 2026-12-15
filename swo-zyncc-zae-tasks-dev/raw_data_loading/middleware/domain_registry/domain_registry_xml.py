# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['middleware_domain_registry_xml_metadata']


# %%
def run(*args):
    results = process_evidence_files('middleware', 'domain_registry')
    return {'middleware_domain_registry_xml_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
