# %%
import copy

from identification.catalog import IDENTIFICATIONS
from identification.processors import process_identifications
from identification.utils import report_failure

# %%
INPUT = ['identification_cleared']
OUTPUT = ['identification']


# %%
def run(*args):
    results = process_identifications(copy.deepcopy(IDENTIFICATIONS))
    report_failure(results)

    return {'identification': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
