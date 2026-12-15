# Remove files with Workstations

## What does this do

Deletes files with workstations from the cpuq data.

## Structure

This consists of a script, with a direct dependency on a list of machine models that indicate that the machines are workstations.
The following script files can be executed to perform the clean up:

- `remove_workstations_files.py` - this deletes, from a given folder, all the cpuq files that include the syntagm "Model: <model>"  

## Technical details

The `remove_workstations_files` process consists of the following steps:

- Set the `path_to_folders` variable to the folder you want the script to look into.
- Ensure `workstations` is a list of the specific machine models you want to ignore from the cpuq data.
- Run the script.
