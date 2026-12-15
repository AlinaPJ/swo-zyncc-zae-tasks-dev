# %%
VIRSH_READONLY_LIST = r'.+virsh\s+--readonly list ?\n(?P<body>[\w\W]*?)^$\n(?P<ending>)'

VIRSH_LIST_TABLE = r'(?P<header> +Id +Name +State)\n-+\n(?P<body>(.*\n)+)'

VIRSH_VIRTUAL_SECTIONS = r'(?P<body>.+vm_listinfo.sh ?\n[\w\W]*?\n\n(?!(VCPU|-+)))'

VIRSH_VIRTUAL_HOST = r'\[.+@(?P<host>.+) .+\].+vm_listinfo\.sh'

VIRSH_VIRTUAL_SECTION_EACH = (
    r'(?P<virsh_virtual_each>-+\s+(?P<virtual_name>.+)\s+-+ ?\n(?P<cpu_sections>[\w\W]*?\n\n(?!VCPU)))'
)

VIRSH_CONNECTION_ERROR = r'(?P<content>^lost connection[\W\w]+^SSH failure for)'

VIRSH_PASSWORD_PROMPT_ERROR = r'(?P<content>Failed to get password prompt)'
