# Scrape CPUs

Handle data from official sources to generate CPU inventory.

## Dependencies

As a library to scrape and parse the sites [Beautifulsoup4](https://pypi.org/project/beautifulsoup4/) is used.

To install this (additional to the zae-taskrunner requirements) you need to run
```bash
uv pip install --system -r /tasks/ad_hoc/collect_cpu_data/requirements.txt
```

## Running the script

Either run the script via a Terminal
```bash
python /tasks/ad_hoc/collect_cpu_data/generate_cpu_inventory.py
```
or open the `generate_cpu_inventory` notebook in Jupyter and run it there.

## How it works

These scripts are intended to automatically fill the `inventory/cpus.py` file.
**Important:** This will overwrite the existing file.

Entrypoint is `generate_cpu_inventory.py` which calls the scraping scripts
`collect_amd_cpu_data.py` and `collect_intel_cpu_data.py` to retrieve the data
from AMD and Intel.

These collect scripts each return a dictionary with the CPU names as keys and the
relevant CPU data fields as the dictionary values.

In the generation of the inventory file the dictionaries are normalized, sorted
and converted into Enum members.
