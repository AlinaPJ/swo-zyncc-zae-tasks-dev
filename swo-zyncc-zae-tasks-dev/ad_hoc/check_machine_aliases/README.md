# Check Machine Aliases

This script identifies machine aliases by comparing listen-address values (IP addresses or hostnames) from WebLogic config.xml files with machine information from info.txt files.

## Problem

WebLogic config.xml files may reference machines by alias names (e.g., "machine01", "localmachine") instead of actual hostnames (e.g., "server01-app-prod.corp.example.com"). This creates duplicate entries in reports where both the alias and actual hostname appear as separate machines.

## Solution

This script:
1. Scans all info.txt files in the input directory to extract machine names and their IP addresses (performance optimized to stop at mwcollection/collection directories)
2. Takes a list of suspected aliases as input
3. Queries XpathMatched objects in the database for those aliases and extracts their listen-address values from `<machine>` elements in config.xml
4. Performs matching based on the listen-address type:
   - **IP-based matching**: Compares listen-address IPs with IPs extracted from info.txt files
   - **Hostname-based matching**: Compares listen-address hostnames with machine names from info.txt files (supports both FQDN and short hostname matching)
5. Filters out invalid data (localhost addresses, masked values, invalid IPs)
6. Reports which aliases correspond to which actual machines

## Usage

### As a Jupyter Notebook Cell

```python
# List of suspected aliases to check
aliases_to_check = ['machine01', 'machine02', 'appserver01', 'appserver02', 'localmachine']

# Run the check (uses settings.input_path automatically)
results = check_machine_aliases(settings.input_path, aliases_to_check)

# Results are printed during execution and returned as a list
```

### As a Standalone Script

Edit the `aliases_to_check` list in the `main()` function, then run:

```bash
python check_aliases.py
```

The script will automatically use `settings.input_path` for the input directory.

## Output Format

For each alias checked, the script returns one of:

**IP-based match:**
- `"Alias 'machine01' (IP: 10.72.96.60) matches 'server01-app-prod.corp.example.com' - This machine can be ignored"`

**Hostname-based match:**
- `"Alias 'localmachine' (hostname: appserver01.corp.example.com) matches info.txt for 'appserver01.corp.example.com' - This machine can be ignored"`
- `"Alias 'localmachine' (hostname: appserver01) matches info.txt for 'appserver01.corp.example.com' - This machine can be ignored"` (short hostname match)

**No match found:**
- `"No match found for alias 'machine01' with listen-address(es): 10.72.96.60 (IP), server123 (hostname) - Please cross check other data or reach out to customer for clarification.."`

**No data available:**
- `"Alias 'machine01' has no listen-address data. Please reach out to customer for clarification."`

## Requirements

- info.txt files must be located in `mwcollection-*/` or `collection-*/` directories within the input path
- info.txt files should contain `System IP Address N=` entries for IP-based matching
- Machine names are extracted from info.txt filenames (e.g., `machine-name-info.txt`)
- XpathMatched objects must exist in the database with `code='weblogic_machine'`
- Listen-address values are extracted from `<machine><node-manager><listen-address>` elements in config.xml

## Key Features

- **Performance optimized**: Stops directory recursion at mwcollection/collection directories to avoid scanning deep tmp/ subdirectories
- **Dual matching strategies**: Handles both IP addresses and hostnames for flexibility
- **FQDN tolerance**: Matches short hostnames against FQDNs (e.g., "server123" matches "server123.domain.com")
- **Data validation**: Filters out localhost addresses (127.0.0.1, ::1), masked values ("Ip Address or port masked"), and invalid IP formats
- **Detailed reporting**: Shows all listen-address values found and match results for each alias
