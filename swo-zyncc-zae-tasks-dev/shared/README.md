# What is "shared"

This module is intended to be a home for things that are commonly used across different stages of the analysis. The main goals are to:
- make it easy to find things that are often re-used throughout the code
- reduce code duplication (which reduces accidental typos etc.)
- improve maintainability (you only need to update something in one place, not several)

## Path registries

Reusable graph-traversal paths live in two modules:

- `shared/consolidated_paths.py` — post-consolidation (consolidation, identification, augmentation, licensing, reporting)
- `shared/raw_paths.py` — pre-consolidation (discovery, raw_data_loading, transformations)

Import as `from shared import consolidated_paths as paths` (or `raw_paths`). Do not call `path_creator` outside those two files. See `.github/instructions/shared.instructions.md` for how to add a path.
