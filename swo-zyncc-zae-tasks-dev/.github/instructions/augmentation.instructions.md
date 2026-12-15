---
description: "Use when changing augmentation in augmentation/ — manual and automatic augmentation, saved augmentations.json, augmentable models, repeating a run without losing analyst input."
applyTo: "augmentation/**"
---
# Augmentation — analyst and automatic changes to consolidated data

Analysts (Tools augmentation interface) and `augmentation/automatic_augmentation.py` change consolidated
objects before licensing. Overview: `augmentation/README.md`.

## Rules

- Keep analyst input repeatable. A rerun in the current delivery, from any stage, must give the same or
  better results and keep every analyst change; identical output to an old branch is not required. A run
  can restart from an earlier stage and `augmentation/clear.py` resets augmented records to their
  `_original` values, so anything the analyst entered must live in a file under `settings.decision_path`
  and be re-applied; never rely on the database alone.
- Manual augmentations are saved by `augmentation/augmentation.py` as the difference between each object and
  its `_original` copy, plus the `___original` data of related objects along its `PATHS`, in
  `augmentations.json` under `settings.decision_path`. `augmentation/prepare_augmentation.py` re-applies them
  with `apply_augmentations` (`augmentation/transformers.py`), which finds the object by exactly that original
  data.
- Treat a change to what an augmentation is matched on as a breaking change to saved files: the values upstream
  stages store on an augmentable model, the `PATHS` related objects, `zae_data_models.augmentable_model_list`.
  Say in the pull request how existing `augmentations.json` files keep applying.
- Report what cannot be applied: `original_not_found` and `original_multiple_found` become an
  `Impact.ERROR` ("augmentation(s) not applied"). Never skip them silently.
- Automatic augmentation looks values up in tables and must surface unknown lookup values to the analyst, as
  `augment_machine` does with `unknown_lookup_values`, not skip or guess.

## Gotchas

- Known gap: an augmentation that failed to apply on a re-run is not in the database afterwards, so the next
  `augmentation.py` run writes `augmentations.json` without it. `augmentations_previous.json` keeps one
  generation and is replaced by the following save.
- `revert_augmentation` in `augmentation/clear.py` must call `db.bulk_update` once per model class
  (`tests/test_augmentation/test_revert_augmentation.py`).

## Validate

- `make unittests tests=tests.test_augmentation.test_transformers` (needs ArangoDB).
- `make unittests tests=tests.test_augmentation.test_revert_augmentation`.
- `make unittests tests=tests.test_augmentation.test_automatic_augmentation`.
