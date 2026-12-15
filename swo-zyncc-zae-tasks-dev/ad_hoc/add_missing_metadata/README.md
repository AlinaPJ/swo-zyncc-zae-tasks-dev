# Add Missing Metadata

## What does this do

Creates missing `metadata.yml` files in manually extracted runset directories.

By default, it targets archive output folders (for example `*_zip`, `*_rar`, `*_7z`) and folders containing Zyncc CSV metadata files, which mirrors the usual `prepare_runset` metadata behavior.

## Structure

- `add_metadata.py`: scans one or more directories and writes missing `metadata.yml` files.

## Notebook/editor usage (recommended)

This script is designed to run like other ad_hoc scripts from notebook/editor by changing variables at the bottom of the file.

In [zae-tasks/ad_hoc/add_missing_metadata/add_metadata.py](zae-tasks/ad_hoc/add_missing_metadata/add_metadata.py), set:

- `USE_CLI_ARGS = False`
- `DIRECTORIES = ["/path/to/dir1", "/path/to/dir2"]` (or keep `[]` to use default input path)
- `DRY_RUN = True` for preview only, `False` to write files
- `INCLUDE_ALL_DIRS = False` (set `True` only for broad mode)

Then run the file/cell.

## Optional bash usage

Run from `zae-tasks` root:

```bash
python ad_hoc/add_missing_metadata/add_metadata.py --dry-run /path/to/dir1 /path/to/dir2
python ad_hoc/add_missing_metadata/add_metadata.py /path/to/dir1 /path/to/dir2
python ad_hoc/add_missing_metadata/add_metadata.py --include-all-dirs /path/to/dir
```

To use CLI arguments from inside the script, set `USE_CLI_ARGS = True`.
