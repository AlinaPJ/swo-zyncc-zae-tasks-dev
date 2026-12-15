# %% [markdown]
# # Deduplicate raw models data subset
#
# Remove duplicate raw data entries for duplicate data from same evidence set.
# Objects are considered duplicates if they are subset of a single
# other object which was extracted from the same evidence set.

# %%
import math
import time

from zae_data_models import raw_data_loading_model_list

from taskrunner.graphdb import model_graph

from raw_data_loading.deduplication.transformers import perform_deduplication_subset

# %%
INPUT = ['deduplicate_relations_metadata']
OUTPUT = ['deduplication_subset_metadata']


# %%
def run(*args):
    results = {}
    for model in raw_data_loading_model_list:
        if model.__deduplicate__:
            start = time.perf_counter()
            counts = perform_deduplication_subset(model, model_graph)
            results[model.__table__] = {
                'counts': counts,
                'runtime': math.ceil(time.perf_counter() - start),
            }

    return {'deduplication_subset_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
