# %%
# General Regex
PASSTHROUGH = r'(?P<content>[\w\W]+)'

PARAMETER_VALUE = r'^{parameter}=(?P<value>.+)$'

SERVER_STARTUP_PROPERTIES = r'#Server startup properties *\n#(?P<date>.+)'
