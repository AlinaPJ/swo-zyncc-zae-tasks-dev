# Generate info.txt for GLAS Data

This ad hoc script automatically generates `info.txt` files for GLAS FMW Results Collection directories that are missing them.

## Purpose

When processing Oracle GLAS Middleware evidence, each `Collection-*` directory should contain an `info.txt` file with script information. This script:
- Automatically locates all `GLAS_FMW_Results` directories in the input folder
- Identifies Collection directories missing `info.txt` files
- Creates the missing files with standard content
- Shows progress and provides detailed reporting

## Features

- **Automatic Discovery**: Finds all `GLAS_FMW_Results` directories without manual path specification
- **Progress Tracking**: Shows progress as each collection is reviewed
- **Test Mode**: Preview what would be created without actually creating files
- **Smart Placement**: Places `info.txt` files in `logs/` subdirectory if it exists, otherwise in the collection root
- **Error Handling**: Reports any errors encountered during file creation

## Usage

### Test Mode (Default)

Preview what files would be created without actually creating them:

```python
from ad_hoc.generate_info_txt_for_glas_data.generate_info_txt import run

# Run in test mode (default)
run(test_mode=True)
```

### Live Mode

Actually create the missing `info.txt` files:

```python
from ad_hoc.generate_info_txt_for_glas_data.generate_info_txt import run

# Run in live mode to create files
run(test_mode=False)
```

### From Jupyter/IPython

```python
%run ad_hoc/generate_info_txt_for_glas_data/generate_info_txt.py
```

Or to run directly in live mode:

```python
from ad_hoc.generate_info_txt_for_glas_data.generate_info_txt import run

run(test_mode=False)
```

## Output

The script provides:
- Count of GLAS_FMW_Results directories found
- Progress indicator for each collection being processed
- Path where each info.txt file would be created (test mode) or was created (live mode)
- Summary statistics at the end

### Example Output (Test Mode)

```
================================================================================
Generate info.txt files for GLAS FMW Results Collections
================================================================================

⚠ TEST MODE: No files will be created, only showing what would be done

Found 1 GLAS_FMW_Results directory(ies)

Processing: customer-odp-11111-20251010-120616/.../GLAS_FMW_Results
--------------------------------------------------------------------------------
  Found 4 collection(s) without info.txt files

[1/4] Processing: Collection-machinea_FMW
  → Would create: .../Collection-machinea_FMW/machinea-info.txt
[2/4] Processing: Collection-machineb_FMW
  → Would create: .../Collection-machineb_FMW/machineb-info.txt
[3/4] Processing: Collection-machinec_FMW
  → Would create: .../Collection-machinec_FMW/logs/machinec-info.txt
[4/4] Processing: Collection-machined_FMW
  → Would create: .../Collection-machined_FMW/logs/machined-info.txt

================================================================================
Summary
================================================================================
Total collections processed: 4
Files that would be created: 4

To actually create the files, run: run(test_mode=False)
```

## File Content

The generated `info.txt` files contain:

```
[BEGIN SCRIPT INFO]
Script Name=unknown.sh
[END SCRIPT INFO]
```

## Naming Convention

The script determines the machine name by:
1. Removing the `Collection-` prefix from the directory name
2. Removing any `_FMW` or `_FMW_FMW` suffixes
3. Using the result as the filename: `{machine_name}-info.txt`

Examples:
- `Collection-machinea_FMW` → `machinea-info.txt`
- `Collection-server123_FMW_FMW` → `server123-info.txt`

## Notes

- The script recursively searches for existing `*-info.txt` files in each Collection directory
- Collections that already have an info.txt file are automatically skipped
- The script handles multiple `GLAS_FMW_Results` directories if present in the input folder
- Always run in test mode first to verify the expected behavior
