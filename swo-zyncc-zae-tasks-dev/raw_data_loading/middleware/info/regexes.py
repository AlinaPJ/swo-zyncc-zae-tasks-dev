# %%

# General


# Script Info

SCRIPT_INFO = r'\[BEGIN SCRIPT INFO\]\n(?P<content>[\w\W]*?\[END SCRIPT INFO\])'

SCRIPT_NAME = r'^Script Name=(?P<name>.*)'

SCRIPT_VERSION = r'^Script Version=(?P<version>\d+\.\d+)'

SCRIPT_COMMAND_OPTIONS = r'^Script Command options=(?P<command_options>.*)'

SCRIPT_COMMAND_SHELL = r'^Script Command shell=(?P<command_options>.*)'

SCRIPT_COMMAND_USER = r'^Script Command user=(?P<user>.*)'

OS_NAME = r'^OS Name=(?P<os_name>.*)'

AVAILABLE_DRIVES_AND_TYPES = r'Available Drives and types=\n(?P<content>[\w\W]*?\n)Script Filter File options='

FILESYSTEM_UNIX_1 = (
    r'(?P<header>Filesystem\s+Type\s+1K-blocks\s+Used\s+Available\s+Use%\s+Mounted on(?:\s+)?\n)'
    r'(?P<body>(.*\n?)+)\n'
)

FILESYSTEM_UNIX_EACH_1 = r'(?P<filesystem>[^\s+]+)\s+(?P<type>[^\s+]+)\s+(?P<k_blocks>[^\s+]+)\s+(?P<used>[^\s+]+)\s+(?P<available>[^\s+]+)\s+(?P<use_percentage>[^\s+]+)\s+(?P<mounted>[^\s+]+)'

FILESYSTEM_UNIX_2 = (
    r'(?P<header>Filesystem\s+512-blocks\s+Free\s+%Used\s+Iused\s+%Iused\s+Mounted on(?:\s+)?\n)'
    r'(?P<body>(.*\n?)+)\n'
)

FILESYSTEM_UNIX_EACH_2 = r'(?P<filesystem>[^\s+]+)\s+(?P<blocks>[^\s+]+)\s+(?P<free>[^\s+]+)\s+(?P<used_percentage>[^\s+]+)\s+(?P<iused>[^\s+]+)\s+(?P<iused_percentage>[^\s+]+)\s+(?P<mounted>[^\s+]+)'

FILESYSTEM_UNIX_3 = (
    r'(?P<header>Dateisystem\s+Typ\s+1K-Blöcke\s+Benutzt\s+Verfügbar\s+Verw%\s+Eingehängt auf(?:\s+)?\n)'
    r'(?P<body>(.*\n?)+)\n'
)

FILESYSTEM_WINDOWS = r'(?P<body>((?P<drive>.*) , DriveType: (?P<drive_type>.*)\n)+)'

FILESYSTEM_WINDOWS_EACH = r'(?P<drive>.*) , DriveType: (?P<drive_type>.*)\n'

FILTER_FILE_OPTIONS = r'Filter File options=\n(?P<body>[\w\W]*)'

SCRIPT_FILTER_FILE_OPTIONS = r'Script Filter File options= *\n(?P<options>[\w\W]+?)\[END SCRIPT INFO\]'

# Machine Info

MACHINE_INFO = r'\[BEGIN MACHINE INFO\]\n(?P<content>[\w\W]*?\[END MACHINE INFO\])'

# Oracle Process Info

ORACLE_PROCESS_INFO = r'\[BEGIN ORACLE PROCESS INFO\]\n(?P<content>[\w\W]*?)\n\[END ORACLE PROCESS INFO\]'

ORACLE_PROCESS_INFO_WINDOWS = r'(?P<process_info_windows>---+[\w\W]+)'

ORACLE_PROCESS_INFO_UNIX = r'(?P<process_info_unix>[\w\W]*?Process#[\w\W]+)'

ORACLE_PROCESS_INFO_UNIX_GROUP = r'Process# \d* *: (?P<running_process>(?:.+\n)+?)\n'

ORACLE_PROCESS_INFO_UNIX_LAST_GROUPS = r'Process# \d+ : (?P<running_process>.*)\n?'

ORACLE_PROCESS_INFO_WINDOWS_GROUPS = (
    r'Name: (?P<name>.*)\nExecutablePath: (?P<executable_path>.*)\nCommandLine: (?P<command_line>.*)'
)

# Search Info

SEARCH_INFO = r'\[BEGIN SEARCH INFO\]\n(?P<content>[\w\W]*?\[END SEARCH INFO\])'

SEARCH_START = r'^Search start=(?P<date>.+)'

SEARCH_FINISH = r'^Search finish=(?P<date>.+)'

SEARCH_NFS = r'^Search nfs=(?P<value>.*)'
