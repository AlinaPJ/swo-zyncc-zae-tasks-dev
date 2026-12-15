from zae_data_models.infrastructure import PowerState

POWERSTATES = {
    '5': {'powerstate': PowerState.OFF},
    'halted': {'powerstate': PowerState.OFF},
    'n/a': {'powerstate': PowerState.UNKNOWN},
    'null': {'powerstate': PowerState.UNKNOWN},
    'poweredoff': {'powerstate': PowerState.OFF},
    'poweredon': {'powerstate': PowerState.ON},
    'powerstate/deallocated azure': {'powerstate': PowerState.DEALLOCATED_AZURE},
    'powerstate/deallocated': {'powerstate': PowerState.DEALLOCATED},
    'powerstate/running azure': {'powerstate': PowerState.ON},
    'powerstate/running': {'powerstate': PowerState.ON},
    'powerstate/stopped azure': {'powerstate': PowerState.OFF_AZURE},
    'powerstate/stopped': {'powerstate': PowerState.OFF},
    'running': {'powerstate': PowerState.ON},
    'stopped': {'powerstate': PowerState.OFF},
    'suspended': {'powerstate': PowerState.ON},
    'zie nutanix collector': {'powerstate': PowerState.UNKNOWN},
}
