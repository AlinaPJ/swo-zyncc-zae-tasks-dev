# %%
from taskrunner.task_utils.utils import LazyRegex

from transformations.utils import IGNORED

OVM_X86_MIGRATION_OUTPUT = {
    "command: ['xm', 'migrate', '--live',": {
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error: timed out"): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error: migration not permitted with assigned pci device."): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error: domain '[a-z0-9]+' does not exist."): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error:"): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr:  stdout:"): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error: /usr/lib64/xen/bin/xc_save (\d{1,2} )+failed"): IGNORED,
        LazyRegex(r"command: \['xm', 'migrate', '--live', ('--ssl', )?'[a-z0-9]+', '[a-z0-9._-]+'\] failed \((-)?\d+\): stderr: error: /usr/lib64/xen/bin/xc_restore (\d{1,2} )+failed \(from [a-z0-9._-]+\)"): IGNORED,
    },
}
