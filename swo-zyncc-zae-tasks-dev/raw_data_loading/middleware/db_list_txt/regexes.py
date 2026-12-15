# %%
UNIX_DB_LIST_ROW = r'^([\w-]+),(\w+),(/.+),([\-drwx\+@lst]{10,11}) (\d+) (\w+) (\w+) (\d+) (.+) (/.+)$'

WINDOWS_DB_LIST_ROW = r'^([\w-]+),(\w+),([A-Za-z]:\\.+),(.+\w) {2,}(.+) (.+)$'

UNIX_DB_LIST = rf'(?P<body>({UNIX_DB_LIST_ROW}\n)+)'

WINDOWS_DB_LIST = rf'(?P<body>({WINDOWS_DB_LIST_ROW}\n)+)'
