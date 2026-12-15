# %%
import copy

from licensing.metrics import METRICS_INDIVIDUALS
from licensing.utils import process_individual_metrics, report_failure

# %%
INPUT = ['licensing_cleared']
OUTPUT = ['licensing_individuals']


# %%
def run(*args):
    results = process_individual_metrics(copy.deepcopy(METRICS_INDIVIDUALS))
    report_failure(results)

    return {'licensing_individuals': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
