# %%
PASSTHROUGH = r'(?P<content>[\w\W]+)'

# Find GREPEBS data lines (excluding header) - modified to handle blank lines every 5000 records
# The pattern allows for optional blank lines (\n)* between GREPEBS lines
GREPEBS_SECTION = r'(?P<content>\n\n(?P<body>^GREPEBS>>,".*(?:\n+^GREPEBS>>,".*)*))$'
