# %% [markdown]
# # Deduplicate relations
#
# Remove duplicates of relations i.e where the '_to' and '_from' fields point
# to the same object

# %%
import math
import time

from zae_data_models import relations

from raw_data_loading.deduplication.transformers import perform_deduplication_relation

# %%
INPUT = ['deduplicate_0_metadata', 'deduplicate_1_metadata', 'deduplicate_2_metadata', 'deduplicate_3_metadata']
OUTPUT = ['deduplicate_relations_metadata']


# %%
def run(*args):
    results = {}
    for relation_model in relations.model_list:
        start = time.perf_counter()
        counts = perform_deduplication_relation(relation_model)
        results[relation_model.__table__] = {
            'counts': counts,
            'runtime': math.ceil(time.perf_counter() - start),
        }
    return {'deduplicate_relations_metadata': results}


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
