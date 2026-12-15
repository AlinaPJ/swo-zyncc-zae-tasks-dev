# Filter v_GS_Software_File

## What does this do

Takes as input a V_GS_SOFTWARE_FILE report and splits it into two new ones, based on a list of interest values.
The entries containing any of the values in the INTEREST_VALUES list will be added to the file called 'correct.csv', and the other ones, to 'erroneous.csv'.

By default this is set to filter the Java installations, but it can be customized for other products as well.

## Structure

- `filter_java_v_gs_software_file.py`: reads a `V_GS_SOFTWARE_FILE` export and writes filtered CSV outputs.
## Notebook/editor usage (recommended)

This script is designed to run like other ad_hoc scripts from notebook/editor by changing variables near the top of the file.

In [ad_hoc/filter_java_v_gs_software_file/filter_java_v_gs_software_file.py](filter_java_v_gs_software_file.py), adjust the following:

- write the path to your input file: "path_relative_to_input = ''"
- if preferred, change the names of the output files (output_correct_name and output_erroneous_name variables)
- set the write_erroneous variable to TRUE or FALSE, in case you want, or not, the erroneous output file to be created.

Then run the file/cell.

## Optional bash usage

After configuring the variables in the script, run from the `zae-tasks` root:

```bash
python ad_hoc/filter_java_v_gs_software_file/filter_java_v_gs_software_file.py
```

The script reads the input file from `settings.input_path / path_relative_to_input` and writes the output files to `settings.output_path`.
