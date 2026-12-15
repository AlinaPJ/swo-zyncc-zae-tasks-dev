# %% [markdown]
# # Process TDV XLSX
#
# This task processes entitlement overview xlsx files from each
# evidence set using the entitlement overview catalog.

# %%
from taskrunner.exceptions import UserInputRequired

from raw_data_loading.utils import process_evidence_files

# %%
INPUT = ['discovery_done']
OUTPUT = ['transactions_software_entitlement_overview_xlsx_metadata']


# %%
def run(*args):
    results = process_evidence_files('transactions', 'software_entitlement_overview')
    if len(results) > 1:
        raise UserInputRequired(
            (
                'More than one Software Entitlement Overview report provided in the data set. '
                'Only one SEO can be used. Please remove the extra SEO report and run ZAE again.'
            ),
        )
    return {'transactions_software_entitlement_overview_xlsx_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
