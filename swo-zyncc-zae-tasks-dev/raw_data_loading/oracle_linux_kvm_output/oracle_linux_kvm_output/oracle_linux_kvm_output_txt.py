# %% [markdown]
# # Process Oracle Linux KVM Output TXT files
#
# This task processes Oracle LInux KVM output txt files from each
# evidence set using the Oracle Linux KVM Output catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['oracle_linux_kvm_output_oracle_linux_kvm_output_metadata']


# %%
def run(*args):
    results = process_evidence_files('oracle_linux_kvm_output', 'oracle_linux_kvm_output')
    return {'oracle_linux_kvm_output_oracle_linux_kvm_output_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
