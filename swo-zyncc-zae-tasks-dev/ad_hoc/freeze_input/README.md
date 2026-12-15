# Freeze input

## What does this do

Takes a snapshot of the input directory and saves a copy of it as a timestamped zip file in `data/input_snapshots/`. 
You may access this directory through the Microsoft Azure Storage Explorer.

## How to use this

1. Replace `client_name = ''` with the appropriate value.
2. Run the entire notebook.
    - If there are already files in `data/input_snapshots/`, an error will be raised.
      This is to make sure that we do not create unnecessary copies of the input.
      If you are sure you want to proceed nonetheless, you can set `ignore_existing = True` and run the notebook again.
