# %%
import copy

from licensing.catalog_quantifications import QUANTIFICATIONS, QUANTIFICATIONS_INDIVIDUALS
from licensing.utils import process_quantifiers, report_failure

# %%
INPUT = ['licensing_0', 'licensing_1', 'licensing_2', 'licensing_3', 'licensing_individuals']
OUTPUT = ['quantifications']


# %%
def run(*args):
    results_all = process_quantifiers(copy.deepcopy(QUANTIFICATIONS))
    report_failure(results_all)

    results_vmware_cluster = process_quantifiers(copy.deepcopy(QUANTIFICATIONS), vmware_cluster=True)
    report_failure(results_vmware_cluster)

    results_individuals = process_quantifiers(copy.deepcopy(QUANTIFICATIONS_INDIVIDUALS), use_license_hierarchy=True)
    report_failure(results_individuals)

    return {
        'quantifications': {
            'all': results_all,
            'vmware_cluster': results_vmware_cluster,
            'individuals': results_individuals,
        },
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
