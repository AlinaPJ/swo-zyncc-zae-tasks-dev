# %% [markdown]
# # Deduplicate raw models data
#
# Remove duplicate raw data entries for duplicate data from same evidence set.
# Objects are considered duplicates if all fields are equal
# and they have a relation to the same evidence set.

# %%
import math
import time

from taskrunner.graphdb import model_graph

from raw_data_loading.deduplication.transformers import perform_deduplication

# %%
INPUT = ['prepare_deduplicate_metadata']
OUTPUT = ['deduplicate_3_metadata']


# %%
def run(prepare_deduplicate_metadata):
    results = {}
    for model in prepare_deduplicate_metadata[3]:
        start = time.perf_counter()
        counts = perform_deduplication(model, model_graph)
        results[model.__table__] = {
            'counts': counts,
            'runtime': math.ceil(time.perf_counter() - start),
        }
    return {'deduplicate_3_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
