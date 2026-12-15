from typing import Any

from zae_data_models import augmentable_model_list, get_model, infrastructure, tangible
from zae_data_models.base_models import AugmentedMixin

from taskrunner.exceptions import MultipleObjectsReturned, ObjectDoesNotExist
from taskrunner.graphdb import IgnoredMode, aql, db


def make_augmentable(model_class: type[AugmentedMixin]) -> None:
    """For all objects of the given type add a copy of their current state to a private attribute."""
    query = aql.make_augmentable(model_class)
    db.run_aql(query)


def prepare_augmentation() -> None:
    """Prepare objects for augmentation.

    Adds `_original` attribute with original data from objects for all object for all augmentable models.

    """
    for model_class in augmentable_model_list:
        make_augmentable(model_class)


def get_augmented(
    model_class: type[AugmentedMixin],
    related_paths: list[str],
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
    keep_private_attributes: bool = False,
) -> list[dict[str, Any]]:
    """Find all objects for the given model class which have been augmented."""
    query = aql.get_augmented(model_class, related_paths, ignored_mode, keep_private_attributes)
    augmented_objects = db.run_aql(query)

    augmented_diff_objects = []

    for augmented in augmented_objects:
        related = {}
        for path, related_objects in augmented.pop('_related').items():
            if len(related_objects) > 1 and model_class not in [
                infrastructure.ConsolidatedVirtualConfiguration,
                tangible.ConsolidatedCpu,
                tangible.ConsolidatedPhysicalMachine,
            ]:
                raise RuntimeError(f'Multiple related objects found along path {path}')
            elif related_objects:
                related[f'{path}___original'] = related_objects[0]['_original']

        augmented_diff = {
            key: value
            for key, value in augmented.items()
            if key == '_original' or value != augmented['_original'].get(key)
        }
        augmented_diff['_related'] = related
        augmented_diff_objects.append(augmented_diff)

    return augmented_diff_objects


def get_all_augmented(
    related_paths: dict[type[AugmentedMixin], list[str]],
    ignored_mode: IgnoredMode = IgnoredMode.EXCLUDE_IGNORED,
) -> dict[str, list[dict[str, Any]]]:
    """Get all augmented objects with original and augmented data for all objects for augmentable models."""
    return {
        model_class.__table__: get_augmented(model_class, related_paths.get(model_class, []), ignored_mode)
        for model_class in augmentable_model_list
    }


def apply_augmentations(
    augmented_data: dict[str, list[dict[str, Any]]],
) -> dict[str, dict[str, dict[str, int]]]:
    """Attempt to apply augmentation data."""
    results = {
        'counts': {
            table_name: {
                'augmented': 0,
                'original_multiple_found': 0,
                'original_not_found': 0,
            }
            for table_name in augmented_data
        },
    }

    for table_name, augmentations in augmented_data.items():
        try:
            model = get_model(table_name)
        except KeyError:
            raise RuntimeError('Model table referenced in augmentation JSON file does not exist')

        for augmentation in augmentations:
            try:
                original = db.get(
                    model,
                    **augmentation['_original'],
                    **augmentation.pop('_related'),
                )
            except MultipleObjectsReturned:
                results['counts'][table_name]['original_multiple_found'] += 1
            except ObjectDoesNotExist:
                results['counts'][table_name]['original_not_found'] += 1
            else:
                db.update(original._id, augmentation)
                results['counts'][table_name]['augmented'] += 1

    return results
