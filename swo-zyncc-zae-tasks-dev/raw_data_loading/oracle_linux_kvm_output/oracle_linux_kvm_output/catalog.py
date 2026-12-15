# %%
from functools import partial

from raw_data_loading import validators
from raw_data_loading.oracle_linux_kvm_output.oracle_linux_kvm_output import processors, regexes

SECTIONS = [
    {
        'name': 'Virsh sections',
        'valid_if': validators.valid,
        'matchers': [
            {
                'name': 'LINUX: Virsh --readonly list',
                'regex': regexes.VIRSH_READONLY_LIST,
                'processor': processors.process_virsh_list,
            },
            {
                'name': 'LINUX: Virsh virtual machine list',
                'regex': regexes.VIRSH_VIRTUAL_SECTIONS,
                'processor': partial(
                    processors.process_virsh_virtual_machines,
                    mapping={
                        'CPU Affinity': 'cpu_affinity',
                        'CPU time': 'cpu_time',
                        'CPU': 'cpu',
                        'State': 'state',
                        'VCPU': 'vcpu',
                    },
                ),
            },
            {
                'name': 'connection error',
                'regex': regexes.VIRSH_CONNECTION_ERROR,
                'processor': processors.dummy,
            },
            {
                'name': 'Failed to get password prompt',
                'regex': regexes.VIRSH_PASSWORD_PROMPT_ERROR,
                'processor': processors.dummy,
            },
        ],
    },
]
