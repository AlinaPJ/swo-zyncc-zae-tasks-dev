# %%
from taskrunner.task_utils.utils import LazyRegex

LPARSTAT_TYPES = {
    'dedicated',
    'dedicated-smt',
    'dedicated-smt-4',
    'dedicated-smt-8',
    'shared',
    'shared-smt',
    'shared-smt-2',
    'shared-smt-4',
    'shared-smt-8',
}

LPARSTAT_MODES = {
    'capped',
    'donating',
    'uncapped',
}

PSR_INFO_THREAD_COUNTS = {
    'ultrasparc': {
        LazyRegex(r'ultrasparc-iiii'): 1,
        LazyRegex(r'ultrasparc-t1'): 4,
    },
    'xeon': {
        LazyRegex('xeon'): 2,
    },
}
