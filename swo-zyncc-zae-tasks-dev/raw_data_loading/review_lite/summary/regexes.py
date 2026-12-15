# %%

# Find a fixed string followed by a user name
USER = r'\n(USER|User) is "(?P<user>[^"]+)"\n'

# Find a fixed string preceded by the script name and followed by the run date
SCRIPT = r'(?P<script>.*) output file created at (?P<date>.*)'

DB_INSTANCE = r'(?P<host_parameter>HOST_NAME.*): (?P<host_name>.+)\n(?P<instance_parameter>INSTANCE_NAME.*): (?P<instance_name>.*?)(~(?P<contained_database_name>.+))?\n'

CPU_COUNT = r'(?P<parameter>{parameter}.*): (?P<value>\d+) .*\n'

ROW_COUNT = r'(?P<value>\d+) rows? selected'

SECTION = r'^{section}\n=+\n\n?(?P<content>[\w\W]*?\n\n\n)'

# In case all variations include a rows selected part in the actual section:
SECTION_ROWS_SELECTED = r'^{section}\n(?P<content>=+\n[\w\W]*?)(\n+Elapsed:|\n\n+{next_header})'

CONFIGURATION = r'^{section}\n=+\n\n(?P<content>[\w\W]*?\n\n\n\n)'

# Determine if a table is formatted either wrapped or unwrapped
WRAPPED = r'^=+\n\n?(?P<content>.*\n[-\s]+\n.*\n[-\s]+\n(.*\n)+.*\n\n+)\n*'

NONWRAPPED = r'^=+\n\n?(?P<content>.*\n[-\s\|]+\n((?!-)^.*\n)+\n)[^-]+'

NONWRAPPED_ROWS_SELECTED = r'^=+\n\n?(?P<content>.*\n[-\s]+\n((?!-)^.*\n)+\n(\d rows? selected)?)[^-]+'

# Find a fixed format table with the header '{header}', then a
# format defined by hyphens, followed by body until multiple newlines in a row are seen.
TABLE = r'^(?P<header> *{header} *)\n(?P<format>-[- ]*)\n(?P<body>[\w\W]*?)\n\n'

TABLE_ROWS_SELECTED = r'^(?P<header> *{header} *)\n(?P<format>-[- ]*)\n(?P<body>[\W\w]*?)\n\n\d+ rows? selected'

PIPED_TABLE = r'^(?P<header> *{header} *)\n(?P<format>-[-|]*)\n(?P<body>[\w\W]*?)\n+\d+ rows? selected'

TABLE_NO_COUNT = r'^(?P<header> *{header} *)\n(?P<format>-[- ]*)\n(?P<body>[\w\W]*?)\n(\n|Elapsed:|select.*)'

PIPED_TABLE_NO_COUNT = r'^(?P<header> *{header} *)\n(?P<format>-[-|]*)\n(?P<body>[\w\W]*?)\n\n'

ERROR = r'ORA-00942: table or view does not exist'

UNSUPPORTED_NETWORK_ERROR = r'ORA-03115: unsupported network datatype or representation'

EMPTY_TABLE = r'^=+\n\nno rows selected'

# Find a fixed format table with the header '{header}' consisting of both actual headers and format defined by hyphens,
# each wrapped into pairs of two lines, followed by body wrapped in lines until the line containing the row count.
# If the number of output lines is over 5k the header may be repeated in the body.
WRAPPED_TABLE = r'^(?P<header> *{header})\n(?P<body>.*?\n(?!-)[\w\W]*?(?:(?:\n[\w\W]*?)+)?)\n+'
