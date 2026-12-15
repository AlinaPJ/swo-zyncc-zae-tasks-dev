# %% [markdown]
# # Prepare raw data loading models for deduplication
#
# Get count of all raw data objects per model
# To leverage parallelization, distribute models over multiple processes while
# ensuring that related models are grouped together

# %%
import itertools

from zae_data_models import raw_data_loading_model_list

from consolidation.consolidation import combine_groups_with_overlap
from raw_data_loading.deduplication import transformers

# %%
INPUT = ['raw_data_loading_metadata']
OUTPUT = ['prepare_deduplicate_metadata']


# %%
def run(*args):
    models_with_counts = transformers.get_deduplicatable_model_counts(raw_data_loading_model_list)
    models_with_relation = transformers.get_related_models(list(models_with_counts))
    grouped_models_by_relation = combine_groups_with_overlap(
        [{model, *related_models} for model, related_models in models_with_relation.items()],
    )
    grouped_models_by_relation_with_summed_counts = [
        (grouped_models, sum(models_with_counts[model] for model in grouped_models))
        for grouped_models in grouped_models_by_relation
    ]
    grouped_models = [
        list(itertools.chain.from_iterable([group[0] for group in groups]))
        for groups in transformers.distribute_weights(grouped_models_by_relation_with_summed_counts)
    ]
    return {'prepare_deduplicate_metadata': grouped_models}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
