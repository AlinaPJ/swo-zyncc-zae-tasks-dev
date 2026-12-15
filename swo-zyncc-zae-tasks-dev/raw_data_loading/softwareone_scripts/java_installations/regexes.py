# %%
# General

PASSTHROUGH = r'(?P<content>[\w\W]+)'

# Script information

SCRIPT_VERSION = r'Java script version: v(?P<version>\d+\.\d+)'

COLLECTION_DATE_AND_TIME = r'Date and Time: (?P<date>\d+-\d+-\d+|\~0\,4\-\~4\,2\-\~6\,2)\s*(?P<time>\d+:\d+:\d+)'

MACHINE_OS_TYPE = r'Detected OS type: \[(?P<os_type>.*)\]'

MACHINE_OS_SPECS = r'Detected OS specs: \[(?P<os_specs>.*)\]'

# Table

TABLE_SECTION = r'("?Server_Name"?;"?Java_Installation_Path"?;"?Collection_Date"?;"?Collection_Type"?;"?Java_Version"?)\s?.*\n(?P<content>[\w\W]+)?'

TABLE_LINES = r'"?(?P<machine_name>[^"]*)"?;"?(?P<installation_path>[^"]*)"?;"?(?P<collection_date>[^"]*)"?;"?(?P<collection_type>disk_scan|system_path|java_exec_scan|java_full_scan|jmc_exec_scan)"?;"?(?P<version_info>.*)"?\n'
# %%
