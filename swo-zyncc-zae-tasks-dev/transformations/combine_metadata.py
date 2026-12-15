# %% [markdown]
# # Merge transformation processing results
#
# Combine all the transformation related metadata results into a single object.

# %%
from itertools import chain

# %%
INPUT = [
    'azure_exports_metadata',
    'ebs_metadata',
    'entitlements_metadata',
    'fnms_metadata',
    'fnms_osw_metadata',
    'generic_metadata',
    'hp_ud_metadata',
    'hyperion_metadata',
    'lansweeper_metadata',
    'microsoft_metadata',
    'oracle_db_features_metadata',
    'oracle_db_metadata',
    'provided_hardware_infrastructure_metadata',
    'provided_tdv_metadata',
    'rv_tools_metadata',
    'sap_metadata',
    'sccm_metadata',
    'softwareone_script_metadata',
    'snow_metadata',
    'unix_metadata',
    'unix_processes_metadata',
    'vmw_pcli_metadata',
    'windows_metadata',
    'windows_processes_metadata',
    'xml_files_metadata',
]
OUTPUT = ['transformation_metadata']


# %%
def run(*metadata):
    transformation_metadata = list(chain(*metadata))
    return {'transformation_metadata': transformation_metadata}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
