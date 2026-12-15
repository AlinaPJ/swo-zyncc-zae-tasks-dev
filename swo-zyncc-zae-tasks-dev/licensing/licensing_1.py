# %%
import copy

from licensing.metrics import METRICS
from licensing.utils import process_machine_metrics, report_failure

# %%
INPUT = ['licensing_cleared']
OUTPUT = ['licensing_1']


# %%
def run(*args):
    results = process_machine_metrics(copy.deepcopy(METRICS), slice(1, None, 4))
    report_failure(results)

    return {'licensing_1': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
