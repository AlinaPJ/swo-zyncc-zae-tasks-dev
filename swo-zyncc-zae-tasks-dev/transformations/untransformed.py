# %% [markdown]
# # Report number of untransformed raw data objects per table
#
# Count number of raw data models which prove nothing.

# %%
from zae_data_models import raw_data_loading_model_list

from taskrunner.graphdb import db
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from shared import raw_paths

# %%
INPUT = ['transformation_metadata']
OUTPUT = ['untransformed_counts']

# %%
path_to_transformed = raw_paths.RawDataModel.to_transformed


# %%
def get_untransformed_counts():
    untransformed_counts = {
        raw_data_model.__table__: len(
            db.filter_iter(
                raw_data_model,
                **{path_to_transformed: False},
            ),
        )
        for raw_data_model in raw_data_loading_model_list
    }

    # Return only tables with at least some untransformed objects
    return {table: counts for table, counts in untransformed_counts.items() if counts}


# %%
def run(*args):
    untransformed_counts = get_untransformed_counts()
    total_untransformed = sum(untransformed_counts.values())

    if total_untransformed:
        report_result(
            count=total_untransformed,
            status=Impact.WARNING,
            message=f'{total_untransformed} raw data object(s) are not transformed',
        )

    return {'untransformed_counts': untransformed_counts}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
