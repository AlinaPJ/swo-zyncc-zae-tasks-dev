# Delete Specific CPUQ Folders from Middleware Data

## What does this do

This script deletes specific `CPUQ` subfolders from a set of parent directories, according to a list provided in a text file.  
It can also be run in a "dry run" mode to only report which `CPUQ` folders would be deleted, without actually deleting them.

## Structure

This consists of a script, with a direct dependency on a provided list with the names of the parent directories whose `CPUQ` subfolders should be deleted.

## Technical details

The `delete_cpuq_directories.py` process consists of several steps:

- Set the correct path to the base folder containing the parent directories by editing the `base_folder_path` assignment in the script (it uses `settings.input_path / 'path/to/middleware/directory'`).
- Save the list of parent directory names (one per line) in a file named `directories_to_delete_from.txt` in the same directory as the script.
- Run the script. By default, the actual deletion line is commented out, so it will only report which `CPUQ` folders would be deleted and which are missing.
- After verifying the output, you can uncomment the `shutil.rmtree(cpuq_folder_path)` line in the script to actually delete the `CPUQ` folders.

## Usage

1. Edit `delete_cpuq_directories.py` to set the correct `base_folder_path` if needed.
2. Place your list of parent directories in `directories_to_delete_from.txt`.
3. Run the script:
