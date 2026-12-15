# Instructions

This document is an instruction manual for the `5_entra_id_user_report_reduced.zip` output from ZAE. If you are reading this from the swo-zyncc-zae-tasks repository then there is nothing you need to do. Go back to the ZAE interface and download the output of the `identification/reports/entra_id_user_report_reduced.py` task.

Requirements:
- Python 3.11 or higher
- Install the required Python packages: `pip install -r requirements.txt`

Don't change, move, or rename any files from this folder. They are exactly where they need to be for the code to function correctly.

Once the requirements are installed, in a terminal/shell navigate to the unzipped folder (where this instruction manual is) then run the script using the following command:

```powershell
python make_columns_static.py
```

Here you can replace `python` with `python3.11` or with the appropriate command for your Python installation, but - as stated - this script requires a minimum version of python 3.11 to run.

## How does it work?

The `identification/reports/entra_id_user_report_reduced.py` task creates a zip file containing the 5_entra_id_user_report.xlsx, which contains a lot of formulaic columns, and some code required to take that spreadsheet and make a large portion of those columns static (copy and paste values). The script `make_columns_static.py` will modify the report in-place and then rename it to `5_entra_id_user_report_reduced.xlsx`.
