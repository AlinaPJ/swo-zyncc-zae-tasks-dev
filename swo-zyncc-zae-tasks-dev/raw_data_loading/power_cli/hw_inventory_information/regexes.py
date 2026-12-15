# %%
# General

POWERCLI_GLAS_PASSTHROUGH = r'(?P<content>(.*\n)+^=+(.*\n?)+)'

POWERCLI_PASSTHROUGH = r'(?P<content>(.*\n)+^-+=+-+\n(.*\n?)+)'

FLEXERA_SECTION = r'(?P<content>\A(?![\w\W]*?^=+)(?![\w\W]*?^-+)[\w\W]*\Z)'

# PowerCLI
HW_GLAS_SECTION = r'(?P<content>(.*\n)+)=+,*\n *### TimeStamp:'

HW_SECTION = r'(?P<content>(.*\n)+)^-+=+-+\n\[Date & Time\]'

TIMESTAMP_GLAS = r'### TimeStamp: (?P<body>\d{1,2}[/.-]\d{1,2}[/.-]\d{4} \d{1,2}:\d{2}:\d{2}( PM| AM)?)'

TIMESTAMP = r'\[Date & Time\] \(yyyy-MM-dd-HHmmss\): (?P<body>\d+-\d+-\d+-\d+)'

VMWARE_POWER_CLI_VERSION_GLAS = r'=+,*\n### (?P<content>.*?VM[Ww]are.*)'

VMWARE_POWER_CLI_VERSION = r'\[Power CLI Version\]: (@{Name=(?P<name>.*); Version=(?P<version>[\d\.]+)})?'

POWER_CLI_VERSION = r'=+\n### (?P<content>\d{1,2}\.\d{1}\.\d{1}\.\d+)'

BLANK_VERSION_LINE = r'=+\n### \n'

DASH_SEPARATED_CHARACTERS = r'=+\n(?P<content>^(.{2}-)+.{2})'

ALPHANUMERIC_CHARACTERS = r'=+\n(?P<content>[\d\w]+)'
