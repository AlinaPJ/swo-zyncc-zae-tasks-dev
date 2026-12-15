# %%

ERROR = r'ORA-00942: table or view does not exist'

ROW_COUNT_EMPTY_FILE = r'no rows? selected'

QUOTE_CHAR = r'#?(\^~\*~\^|<-\*->)'

CONTENT_LINES_PLAIN_HEADER = r'\A(?P<header>[ ?\w,]+\n)\n?(?P<body>(?:.*\n)*)\n(?:(?P<count>\d+) rows? selected\.)'

CONTENT_LINES_SEPARATED_HEADER = r'\A(?P<header>\n.+\n-+\n)(?P<body>(?:.*\n)*)\n(?:(?P<count>\d+) rows? selected\.)'
