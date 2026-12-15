# %% [markdown]
# # Process SWO's Java Installations CSV files
#
# This task processes java-installation files from each
# evidence set using the java-installation catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['softwareone_scripts_java_installations_metadata']


# %%
def run(*args):
    results = process_evidence_files('softwareone_scripts', 'java_installations')
    return {'softwareone_scripts_java_installations_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
