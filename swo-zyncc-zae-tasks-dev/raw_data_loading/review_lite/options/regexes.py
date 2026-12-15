# %%
# Find everything until the first occurrence of 'END OF READABLE SECTION'.
VISIBLE_SECTION = r'(?P<content>[\w\W]*?^END OF READABLE SECTION$)'

# Find a section starting with '*** {section}' followed by body until a line starts with '***' or the end of the readable section
SECTION = r'^\*\*\* {section}\n=+\*?\n(?P<content>[\w\W]*?)(?=^(\*\*\*|END OF READABLE SECTION))'

SUBSECTION = r'^{subsection}\n-+(?P<content>[\w\W]*)(?=^[\w\W]+\n-+\n)'

# Find a fixed format table with the header '{header}', then a
# format defined by hyphens, followed by body until the line containing the row count.
TABLE = r'^(?P<header> *{header} *)\n(?P<format>-[- ]*)\n(?P<body>[\w\W]*?)\n+\d+ rows? selected'
TABLE_NO_COUNT = r'^(?P<header> *{header} *)\n(?P<format>-[- ]*)\n(?P<body>[\w\W]*?)\n(Elapsed: |\n)'

# Find a fixed format table with the header '{header}' consisting of both actual headers and format defined by hyphens,
# each wrapped into pairs of two lines, followed by body wrapped in lines until the line containing the row count.
# If the number of output lines is over 5k the header may be repeated in the body.
WRAPPED_TABLE = r'^(?P<header> *{header})\n(?P<body>[\w\W]*?)\n+\d+ rows? selected'
WRAPPED_TABLE_NO_COUNT = r'^(?P<header> *(?=\S*\n){header})\n(?P<body>[\w\W]*?)\n\nIf only one row'

# Find a parameter value pair
PARAMETER = r'^ORACLE (?P<parameter>{parameter}) INSTALLED: (?P<value>\w+)'

# Find whether a certain database user exists or not
USERNAME = r'^Database Vault [Ss]chema (?P<username>{username}) (?P<exists_or_not>does not exist|exists)$'

# Find everything from the first occurrence of 'GREPME' until the end of the file.
GREPME_SECTION = r'^(?P<content>\n\nGREPME[\w\W]*)'

# Match at least one or more consecutive lines containing '{section}', preceded by a blank line
GREPME_SUBSECTION = r'(?P<content>\n\n(?P<body>.*,{section},[^0-].*(?:\n.*,{section},.*)*))$'

# Match at least one or more consecutive lines containing '{section}'
GREPME_SUB_SUBSECTION = r'(?P<content>^(?P<body>.*,{section},[^0-].*(?:\n.*,{section},.*)*))$'

OWB_REPOSITORY = r'Schema (?P<schema>[^\s]+) contains a version (?P<version>[^\s]+) repository'

ADVANCED_COMPRESSION = r'(?P<table_name>{table_name}(?P<body>.*),\n)'

COUNT = r',{section},(?P<count>-?\d+),'

NO_ROWS = r',{section},0,count,'

DBA_FUS = r'(?P<DBA_FEATURE_HEADER>GREPME>>,.*,DBA_FEATURE_USAGE_STATISTICS~HEADER,(10g|11g|12c)~HEADER,.*\n)(Elapsed: .*\n)?\n(?P<DBA_FEATURE_BODY>(^GREPME>>,.*\n)+)((Elapsed: .*)?\n+)+(?P<FEATURE_INFO_HEADER>GREPME>>,.*,DBA_FEATURE_USAGE_STATISTICS~HEADER,FEATURE_INFO~HEADER,.*\n)(Elapsed: .*\n)?\n(?P<FEATURE_INFO_BODY>(^GREPME>>,.*\n)+)'

DB_INSTANCES = r'(?P<content>INSTANCE_NAME[\w\W]+If only one row)'

# Determine if a table is formatted either wrapped or unwrapped
WRAPPED = r'^=*\n\n?(?P<content>.*\n[-\s]+\n.*\n[-\s]+\n(.*\n)+.*\n\n+)\n*'

NONWRAPPED = r'^=*\n\n?(?P<content>.*\n[-\s]+\n((?!-)^.*\n)+\n)[^-]+'
