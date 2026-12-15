# %% [markdown]
# # Clear
#
# Clear all database tables that have not been modified at this point

# %%
import zae_data_models as models

from taskrunner.graphdb import db

# %%
INPUT = ['prepare_runset_done']
OUTPUT = ['discovery_cleared']


# %%
def run(*args):
    models_to_skip = []
    model_list = [model for model in models.model_list if model not in models_to_skip]

    # Reset all database collection schemas to ensure they are up to date with the current models
    db.update_collection_schemas(model_list)

    db.clear_all(model_list)
    db.clear_abandoned_relations()

    counts = db.table_counts(models_to_skip + models.relations.model_list)

    return {
        'discovery_cleared': counts,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
