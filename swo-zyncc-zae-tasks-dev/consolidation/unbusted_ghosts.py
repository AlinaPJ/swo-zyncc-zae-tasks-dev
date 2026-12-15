# %%
from zae_data_models import consolidation_model_list

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

# %%
INPUT = ['ghostbusting_metadata']
OUTPUT = ['unbusted_ghosts']


# %%
def check_unbusted_ghosts():
    """Check for remaining ghosts after ghostbusting, and before other consolidations."""
    unbusted_ghosts = [
        ghost._id for model_class in consolidation_model_list for ghost in db.filter_iter(model_class, _reliability=0)
    ]
    return unbusted_ghosts


# %%
def run(*args):
    results = check_unbusted_ghosts()

    failure_count = len(results)
    if failure_count:
        report_result(count=failure_count, status=Impact.ERROR, message=f'{failure_count} unbusted ghosts were found')

    return {'unbusted_ghosts': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
