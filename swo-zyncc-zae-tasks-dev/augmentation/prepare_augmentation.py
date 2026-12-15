# %% [markdown]
# # Prepare models for augmentation by creating augmentable versions
#
# This task prepares augmentation of augmentable models by adding the
# data of each object to the `_original` field on the object

# %%
import json

from taskrunner.consts import settings
from taskrunner.task_utils.impacts import Impact
from taskrunner.util import report_result

from augmentation import transformers

# %%
INPUT = ['augmentation_cleared']
OUTPUT = ['applied_augmentations']


# %%
def run(*args):
    transformers.prepare_augmentation()

    applied_augmentations = {}

    file_path = settings.decision_path / 'augmentations.json'
    if file_path.is_file():
        with file_path.open() as file:
            applied_augmentations = transformers.apply_augmentations(json.load(file))

    failure_count = sum(
        value['original_multiple_found'] + value['original_not_found']
        for value in applied_augmentations.get('counts', {}).values()
    )
    if failure_count:
        report_result(count=failure_count, status=Impact.ERROR, message=f'{failure_count} augmentation(s) not applied')

    return {
        'applied_augmentations': applied_augmentations,
    }


# %%
if __name__ == '__main__':
    from taskrunner.util import load_state

    run(*load_state(INPUT))
