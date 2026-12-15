# Revise Installation Paths

Scans `installation_paths.py` against all regexes in `partial_installation_paths.py` and identifies direct-path entries that are already fully covered by an existing regex.

## Why

`installation_paths.py` contains exact path-to-component mappings. When a regex is later added to `partial_installation_paths.py` that matches one of those paths and produces the same component, the direct entry becomes redundant. Removing it keeps the lookup table lean and avoids missing future paths with a similar structure that would only be caught by the regex.

## How to run

Open `revise_installation_paths.py` in VS Code and run all cells via the Python Interactive window.

### Dry run (default)

The last cell has `DRY_RUN = True`. Running it will print all redundant entries found without modifying any file.

### Deleting entries

Set `DRY_RUN = False` in the last cell and re-run it. The script will delete all matched entries from `installation_paths.py` directly.

## Matching criteria

An entry in `installation_paths.py` is considered redundant when **both** conditions hold:

1. A regex in `partial_installation_paths.py` matches its normalised path key (same two-tier hint → regex lookup used by the pipeline).
2. The component mapping produced by that regex is **identical** to the direct mapping, including all `_` sub-components (`_references` is excluded as it is bibliography metadata only).

If the sub-components differ in any way the entry is **not** flagged, since deleting it would change pipeline behaviour.

## Recommended cadence

Run every few months after new regexes have been added to `partial_installation_paths.py`.
