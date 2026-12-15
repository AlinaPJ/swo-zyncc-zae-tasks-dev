# %%

SECTION = r'(?P<content>DATABASE {section}\n-+\n(?P<header>.+)\n?\n(.*\n)*)'

SUBSECTION = r'(?P<content>DATABASE {section}\n-+\n(?P<header>.+)\n\n?(?P<body>(.*,.*\n)+))'

ERROR11 = r'(?P<content>DATABASE PATCHES\n-+\n(?P<header>.+)\n.*\n.*\n.*\nORA-01219: database not open: queries allowed on fixed tables/views only)'

ERROR12 = r'(?P<content>DATABASE PATCHES\n-+\n(?P<header>.+)\n.*\n.*\n.*\nORA-01219: database or pluggable database not open: queries allowed on fixed tables or views only)'

NO_ROWS = r'(?P<content>DATABASE PATCHES\n-+\n(?P<header>.+)\s\Z)'
