# %%
# Provision Report

METADATA = (
    r'TYPE OF REPORT,(?P<report_type>\w+ \w+),*\n'
    r'REPORT GENERATED DATE,(?P<datetime>\d+\.\d+\.\d+.\d+:\d+:\d+),*\n,*\n'
)

PROVISION_REPORT_SECTION = r'(.*\n){3}(?P<content>[\w\W]*)'

PROVISION_REPORT_SECTION_LANGUAGE = r'(?P<header>{header},?)\n,+\n(?P<body>[\w\W]+\n)'
