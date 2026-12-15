# %% [markdown]
# # Clear
#
# Clear all database tables that have not been modified at this point
# and reset augmented models to their original values.

# %%
import zae_data_models as models

from taskrunner.graphdb import db

from augmentation.transformers import get_augmented

# %%
INPUT = ['identification_done']
OUTPUT = ['augmentation_cleared']


def revert_augmentation(models):
    """Revert augmentation from augmented records in database.

    Args:
        models: list of model classes to check for augmented records

    """
    for model in models:
        to_be_reverted = [
            model(
                **record['_original'],
                **{field: value for field, value in record.items() if field.startswith('_') and field != '_original'},
            )
            for record in get_augmented(model, {}, keep_private_attributes=True)
        ]
        db.bulk_update(to_be_reverted)


# %%
def run(*args):
    models_to_skip = [
        *models.discovery_model_list,
        *models.raw_data_loading_model_list,
        *models.transformations_model_list,
        *models.consolidation_model_list,
        *models.identification_model_list,
    ]
    model_list = [model for model in models.model_list if model not in models_to_skip]
    db.clear_all(model_list)
    db.clear_abandoned_relations()

    counts = db.table_counts(models_to_skip + models.relations.model_list)

    revert_augmentation(models.augmentable_model_list)

    return {
        'augmentation_cleared': counts,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
