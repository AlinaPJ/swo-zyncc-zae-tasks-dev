# %%
# General

# PowerCLI
NETWORK_SECTION = r'(?P<content>(.*\n)+)^-+=+-+\,*\n\[Date & Time\]'

TIMESTAMP = r'\[Date & Time\] \(yyyy-MM-dd-HHmmss\): (?P<body>\d+-\d+-\d+-\d+)'

VMWARE_POWER_CLI_VERSION = r'\[Power CLI Version\]: (@{Name=(?P<name>.*); Version=(?P<version>[\d\.]+)})?'
