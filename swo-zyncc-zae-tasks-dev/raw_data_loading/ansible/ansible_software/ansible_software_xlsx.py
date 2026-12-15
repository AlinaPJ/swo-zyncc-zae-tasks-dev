# %% [markdown]
# # Process Ansible Software Data XLSX
#
# This task processes ansible_software xlsx files from each
# evidence set using the ansible_software catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['ansible_ansible_software_metadata']


# %%
def run(*args):
    results = process_evidence_files('ansible', 'ansible_software')
    return {'ansible_ansible_software_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
