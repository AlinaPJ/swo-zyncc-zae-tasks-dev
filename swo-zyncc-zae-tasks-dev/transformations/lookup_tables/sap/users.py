# %%
USER_LOCK_STATUS = {
    '0': {'user_lock_status': 'User not locked'},
    '128': {'user_lock_status': 'Locked after failed logon'},
    '160': {'user_lock_status': 'Locked by CUA central administrator + Locked after failed logon'},
    '192': {'user_lock_status': 'Locked by administrator + Locked after failed logon'},
    '32': {'user_lock_status': 'Locked by CUA central administrator'},
    '64': {'user_lock_status': 'Locked by administrator'},
}

USER_TYPES = {
    'a dialog': {'type': 'Dialog'},
    'a': {'type': 'Dialog'},
    'b system': {'type': 'System'},
    'b': {'type': 'System'},
    'c communications data': {'type': 'Communication'},
    'c': {'type': 'Communication'},
    'd': {'type': 'Default'},
    'l': {'type': 'Reference'},
    'm': {'type': 'Manual'},
    's service': {'type': 'Service User'},
    's': {'type': 'Service User'},
}
