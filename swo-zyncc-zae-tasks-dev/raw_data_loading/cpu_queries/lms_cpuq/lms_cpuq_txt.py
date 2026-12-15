# %% [markdown]
# # Process LMS CPU Queries TXT
#
# This task processes lms\_cpuq txt files from each
# evidence set using the lms\_cpuq catalog.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['cpu_queries_lms_cpuq_txt_metadata']


# %%
def run(*args):
    results = process_evidence_files('cpu_queries', 'lms_cpuq')
    return {'cpu_queries_lms_cpuq_txt_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
