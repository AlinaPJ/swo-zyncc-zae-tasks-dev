# %%
USAGE_BASED_QUERY_LMS = r'================Usage Based Query =====================================\n(?P<content>[\w\W]+)'

USAGE_BASED_QUERY_SWO = r'==============\n+(?P<content>[\w\W]+)==============\n?'

USAGE_BASED_QUERY_NO_SEPARATORS = r'\n+(?P<content>[\w\W]+)\n?'

SECTION_LMS = r'=+\n\*\*\*{section}\n+(?P<body>[\w\W]*?)\n?(?P<elapsed>Elapsed: \d\d:\d\d:\d\d\.\d\d)?\n*=+\n'

SECTION_SWO = r'=+\n\*\*\*{section}(?P<body>[\w\W]*?)\n?(?P<elapsed>Elapsed: \d\d:\d\d:\d\d\.\d\d)?\n*=+\n'

SECTION_NO_SEPARATORS = r'\*\*\*{section}\n*(?!Elapsed)(?P<body>[\w\W]+?)?\n*(?=Elapsed|\*\*\*|\n\Z)'

ORACLE8_VINSTANCE_LINE = r'(?P<instance_name>\S+)?[ \t]+(?P<host_name>\S+)?'

EBS_APPLICATION_SERVER_LINE = (
    r'NODE_NAME:(?P<node_name>[\S]*)\|HOST:(?P<host>[\S]*)\|DOMAIN:(?P<domain>[\S]*)\|WEBHOST:(?P<webhost>[\S]*)'
)

DATETRACK_PROFILE_OPTION_CHECK = (
    r'(?P<profile_option_name>PER_ENABLE_DTW4|DATETRACK:ENABLED)\s+(?P<profile_option_value>Y|N)'
)

DATETRACK_LEGISLATION_INSTALLATION_CHECK = (
    r'\b(?P<application_short_name>\w{3})\b *(?P<legislation_code>\w{2})? *(?P<status>\w)?'
)
