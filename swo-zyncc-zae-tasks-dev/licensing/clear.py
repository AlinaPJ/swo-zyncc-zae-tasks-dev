# %% [markdown]
# # Clear
#
# Clear all database tables that have not been modified at this point

# %%
import zae_data_models as models

from taskrunner.graphdb import db

# %%
INPUT = ['augmentation_done']
OUTPUT = ['licensing_cleared']


# %%
def run(*args):
    models_to_skip = [
        *models.discovery_model_list,
        *models.raw_data_loading_model_list,
        *models.transformations_model_list,
        *models.consolidation_model_list,
        *models.identification_model_list,
        *models.augmentation_model_list,
    ]
    model_list = [model for model in models.model_list if model not in models_to_skip]
    db.clear_all(model_list)
    db.clear_abandoned_relations()

    counts = db.table_counts(models_to_skip + models.relations.model_list)

    return {
        'licensing_cleared': counts,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
