# %%

SECTION = r'(?P<content>USERS CREATED\n-+\n(?P<header>.+)\n?\n(.*\n)+)'

SUBSECTION = r'(?P<content>USERS CREATED\n-+\n(?P<header>.+)\n\n?(?P<body>(?:.*,.*\n)+))'

ERROR11 = r'(?P<content>USERS CREATED\n-+\n(?P<header>.+)\n.*\n.*\n.*\nORA-01219: database not open: queries allowed on fixed tables/views only)'

ERROR12 = r'(?P<content>USERS CREATED\n-+\n(?P<header>.+)\n.*\n.*\n.*\nORA-01219: database or pluggable database not open: queries allowed on fixed tables or views only)'
