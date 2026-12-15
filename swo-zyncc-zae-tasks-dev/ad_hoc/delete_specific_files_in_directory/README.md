# Delete Specific Files in Data

## What does this do

This script deletes specific files from a specific directory according to a list provided in a text file.  
It can also be run in a "dry run" mode to only report which files would be deleted, without actually deleting them.

## Structure

This consists of a script, with a direct dependency on a provided list with the names of the files to delete.

## Technical details

The `delete_files.py` process consists of several steps:

- Firstly, set the correct path to the folder containing the files you want to process by editing the `folder_path` assignment in the script.
- Save the list of specific file names you want to delete in a file named `files_to_delete.txt` in the same directory as the script.
- Run the script. By default, the actual deletion line is commented out, so it will only report which files would be deleted and which are missing.
- After verifying the output, you can uncomment the `file_path.unlink()` line in the script to actually delete the files.

## Usage

1. Edit `delete_files.py` to set the correct `folder_path`.
2. Place your list of files to delete in `files_to_delete.txt`.
3. Run the script:
