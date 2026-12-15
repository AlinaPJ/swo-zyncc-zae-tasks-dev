# Update Summary with PDB Info

## What does this do

This script processes Oracle Database CSV output files to generate missing Multitenant/PDB sections in summary.csv files using data from options.csv files. It specifically targets Oracle databases that use Multitenant architecture and adds the required sections for proper database documentation.

## Structure

This consists of a single Python script that:
- Scans for paired `_options.csv` and `_summary.csv` files
- Identifies databases using Multitenant architecture
- Extracts PDB (Pluggable Database) information from options files
- Generates and inserts missing Multitenant sections into summary files

## Technical details

The `repair_summary_csv_files.py` process consists of several steps:

1. **File Discovery**: Searches the input directory for `_options.csv` and `_summary.csv` file pairs
2. **Multitenant Detection**: Analyzes options files to determine if the database uses Multitenant architecture
3. **Section Validation**: Checks if summary files are missing required Multitenant sections:
   - `V$CONTAINERS`
   - `DBA_PDBS`
   - `SYS_CONTEXT INFO ABOUT CDB AND PDB`
   - `SHOW PDBS`
4. **Data Extraction**: Parses PDB information from the MULTITENANT section of options files
5. **Section Generation**: Creates properly formatted Oracle SQL*Plus output sections
6. **File Updates**: Inserts the generated sections into summary files (before SQL*Plus SETTINGS if present)

## Usage

The script can be run in two modes:

- **Test Mode** (default): Shows what files would be updated without making changes
- **Processing Mode**: Actually updates the summary files

To run in test mode:
```python
python repair_summary_csv_files.py
```

To run actual processing, edit the script and uncomment the `main()` call at the bottom.

## Requirements

- The script uses `settings.input_path` to locate files
- Requires paired `_options.csv` and `_summary.csv` files
- Only processes databases with Multitenant architecture
- Skips files already containing the required sections
