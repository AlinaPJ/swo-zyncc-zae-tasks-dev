# Keep or Remove Workstations

## What does this do

Keeps certain folders in the Middleware data according to a list of relevant machines. 


## Structure

This consists of a script, with a direct dependency on a provided list with the names of the relevant machines.


## Technical details

The `keep.py` process consists of several steps:

- Firstly, give the path to the folders you want the script to be executed on in the `path/to/middleware/directory` string.
- Save the list of the specific machine models you want to keep from the MW data in a file names `to_keep_device_name.txt` in `ad_hoc/keep_or_remove_machines_in_MW_data`
- Run the script
