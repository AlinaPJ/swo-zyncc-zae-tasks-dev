# Quick Regex Check

Runs a list of installation paths (or validation error messages) through the two-tier
hint/regex lookup in `partial_installation_paths.py` and reports what each one matches.

## Why

When adding a new regex to `partial_installation_paths.py`, it's useful to quickly
verify that it covers the paths you expect before running the full pipeline. This script
lets you paste in a handful of paths or copy-paste error messages from the pipeline
output and immediately see the match result.

## How to run

Open `quick_regex_check.py` in ZAE and run all cells via the Python Interactive window.

Populate the `PATHS` list in the last cell with one or more entries, then run the cell.

## Input formats

Both formats are accepted in the same list:

- **Raw path**: the path string directly
  ```python
  PATHS = [
      '/opt/domains/myapp/weblogic.jar',
  ]
  ```

- **Validation error message**: paste the full message from the pipeline — the path is
  extracted automatically
  ```python
  PATHS = [
      "Value '/opt/domains/myapp/weblogic.jar' is not found in the 'INSTALLATION_PATHS' "
      "lookup table and 'PARTIAL_INSTALLATION_PATHS' regex lookup table",
  ]
  ```

## Output

For each entry the script prints:

- **Matched**: the hint that pre-filtered the path, the regex that matched, and the
  component it maps to
- **Unmatched**: a clear "NO MATCH" line

A summary of total / matched / unmatched counts is printed at the top.

## Matching logic

The same two-tier lookup used by the pipeline:

1. For each hint group in `PARTIAL_INSTALLATION_PATHS`, check whether the hint string
   appears in the normalised path key.
2. Only if the hint matches, test each regex in that group against the path.
3. Return the first hit; report no match if none is found.

This script is **read-only** — it never modifies any file.
