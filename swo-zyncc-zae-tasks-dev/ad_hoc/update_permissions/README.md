# Update permissions of files in input

## What does this do

Ensure all files are directories in the input directory have permissive permissions.

Set directory permissions to 777, i.e. read, write, and execute for owner, group, and others. 
Set file permissions to 666, i.e. read and write for owner, group, and others. 


## Structure

This consists of a single script which expects the runset to be prepared in the input directory.
If working with a received archive the `prepare_runset` stage of needs to be performed first.


## Technical details

The `update_permissions.py` process simply traverses all files and directories in the
input directory and ensures the permissions are correctly set.
