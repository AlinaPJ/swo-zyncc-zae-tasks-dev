# %%
# Process T Systems XLSX evidence files

# This tasks is specifically used for one client; Shell.
# The T Systems report is specifically to load the VMware
# infrastructure report from Shells outsourcer.
# The information contained is stored under the PowerCLI models,
# as it's unknown what the actual raw data sources are.

# Transformations and consolidations should not be modified to
# support this data if it might interfere with actual PowerCLI data.

# %%
from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['t_systems_report_t_systems_metadata']


# %%
def run(*args):
    results = process_evidence_files('t_systems_report', 't_systems')
    return {'t_systems_report_t_systems_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
